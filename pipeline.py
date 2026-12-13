"""Offline batch warehouse. Python 3.9+ and SQLite 3.25+."""
import csv
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HEADER = 'line_id version day store sku qty status'.split()
TARGET = '2026-12-01'


def sql(name):
    return (ROOT / (name + '.sql')).read_text(encoding='utf8')


def check(ok, message):
    if not ok:
        raise ValueError(message)


def generate(folder):
    folder.mkdir(exist_ok=True)
    with (folder/'base.csv').open('w', newline='') as file:
        w = csv.writer(file)
        w.writerow(HEADER)
        for day in range(1, 31):
            for store in range(1, 11):
                count = 200 if day == 24 else 160 + (day*7 + store*3) % 81
                for i in range(500):
                    w.writerow([f'{day}-{store}-{i}', 1, f'2026-11-{day:02}',
                                f'S{store:02}', 'A' if i < count else 'B', 1, 'PAID'])
    with (folder/'delta.csv').open('w', newline='') as file:
        w = csv.writer(file)
        w.writerow(HEADER)
        for key, ver, sku, qty, status in [
            ('24-1-0', 2, 'A', 1, 'VOID'), ('24-1-0', 2, 'A', 1, 'VOID'),
            ('24-1-0', 1, 'A', 1, 'PAID'), ('late', 1, 'A', 41, 'PAID'),
            ('bad1', 1, 'X', 1, 'PAID'), ('bad2', 1, 'B', -1, 'PAID')]:
            w.writerow([key, ver, '2026-11-24', 'S01', sku, qty, status])
    print('Generated 150,000 base lines and 6 delta events in', folder)


def scalar(db, query):
    return db.execute(query).fetchone()[0]


def load(db, folder, batch, fail=False):
    start = time.perf_counter()
    path = folder / (batch+'.csv')
    with db, path.open(newline='') as file:
        reader = csv.reader(file)
        check(next(reader) == HEADER, 'Unexpected CSV schema')
        db.execute('BEGIN IMMEDIATE')
        # Each file is a complete, immutable batch. Replay replaces its landing partition.
        db.execute('DELETE FROM raw WHERE batch=?', (batch,))
        db.executemany('INSERT INTO raw VALUES(?,?,?,?,?,?,?,?,?)',
                       ((batch, i, *row) for i, row in enumerate(reader, 1)))
        db.execute('DROP TABLE IF EXISTS temp.stage')
        db.execute(sql('stage'), {'batch': batch})
        total = scalar(db, 'SELECT count(*) FROM stage')
        check(total > 0, 'Empty batch')
        db.execute('DELETE FROM rejected WHERE batch=?', (batch,))
        db.execute('INSERT INTO rejected SELECT batch,seq,reason FROM stage WHERE reason IS NOT NULL')
        bad = scalar(db, 'SELECT changes()')
        check(bad < total, 'No valid events')
        db.execute(sql('transform'))
        changed = scalar(db, 'SELECT changes()')
        db.execute('DELETE FROM daily')
        db.execute(sql('mart'))
        if fail:
            raise RuntimeError('Injected failure after rebuilding daily')
        db.execute('DELETE FROM orders')
        db.execute(sql('order'), {'target': TARGET})
        cups = scalar(db, 'SELECT sum(cups) FROM daily')
        check(cups == scalar(db, "SELECT sum(qty) FROM fact WHERE status='PAID'"), 'Cup mismatch')
        check(scalar(db, 'SELECT count(*) FROM orders') == 20, 'Missing store or ingredient')
        ms = round((time.perf_counter()-start)*1000)
        db.execute('INSERT INTO runs VALUES(NULL,?,?,?,?,?,?)', (batch,total,bad,changed,cups,ms))
    print(f'{batch}: read={total} rejected={bad} fact_changes={changed} cups={cups} ms={ms}')


def show(db, query):
    result = db.execute(query)
    print(' | '.join(c[0] for c in result.description))
    for row in result.fetchmany(25):
        print(' | '.join(map(str, row)))


def inspect(db):
    show(db, 'SELECT * FROM runs ORDER BY run_id DESC LIMIT 5')
    show(db, "SELECT * FROM daily WHERE store='S01' AND day='2026-11-24'")
    show(db, "SELECT ingredient,need_ml/1000.0 AS need_L,usable_ml/1000.0 AS stock_L,order_ml/1000.0 AS order_L FROM orders WHERE store='S01'")
    show(db, 'SELECT * FROM rejected')


def snapshot(db):
    return [db.execute(q).fetchall() for q in [
        'SELECT count(*),sum(version),sum(qty) FROM fact',
        'SELECT * FROM daily ORDER BY 1,2,3', 'SELECT * FROM orders ORDER BY 1,2',
        'SELECT * FROM rejected ORDER BY 1,2','SELECT batch,count(*) FROM raw GROUP BY batch']]


def verify(db, folder, failure):
    before = snapshot(db)
    runs = scalar(db, 'SELECT count(*) FROM runs')
    if failure:
        try:
            load(db, folder, 'delta', True)
        except RuntimeError as error:
            print(error)
        else:
            raise AssertionError('Expected failure')
        check(scalar(db, 'SELECT count(*) FROM runs') == runs, 'Audit drift')
    else:
        check(scalar(db, "SELECT count(*) FROM runs WHERE batch='delta'"), 'Run step 4 first')
        load(db, folder, 'delta')
        check(scalar(db, 'SELECT changed FROM runs ORDER BY run_id DESC LIMIT 1') == 0, 'Replay changed facts')
    check(snapshot(db) == before, 'Data drift')
    print('PASS:', 'rollback' if failure else 'idempotent replay')


def run(step, folder):
    if step == '1':
        return generate(folder)
    if step == '7':
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            run('1', Path(tmp))
            run('test', Path(tmp))
        return
    db = sqlite3.connect(folder/'tea.db')
    try:
        db.executescript(sql('schema'))
        with db:
            db.executemany('INSERT OR IGNORE INTO stock VALUES(?,?,?)',
                           [(f'S{i:02}', k, v) for i in range(1,11) for k,v in [('fruit',2000),('milk',10000)]])
        fruit = "SELECT order_ml FROM orders WHERE store='S01' AND ingredient='fruit'"
        if step in ('2','test'):
            load(db, folder, 'base')
            if step == '2':
                return inspect(db)
            check(scalar(db, fruit)==4000 and scalar(db,'SELECT sum(cups) FROM daily')==150000, 'Base failed')
            verify(db, folder, True)
        check(scalar(db, 'SELECT count(*) FROM runs'), 'Run step 2 first')
        if step in ('4','test'):
            load(db, folder, 'delta')
            inspect(db)
            if step == 'test':
                check(scalar(db, fruit)==5200 and scalar(db,'SELECT sum(cups) FROM daily')==150040, 'Delta failed')
                check(scalar(db,'SELECT count(*) FROM rejected')==2, 'Reject count')
                check(scalar(db,"SELECT order_ml FROM orders WHERE store='S01' AND ingredient='milk'")==26000, 'Shared ingredient')
                verify(db, folder, False)
                print('ALL TESTS PASSED')
        elif step == '3':
            inspect(db)
        elif step in ('5','6'):
            verify(db, folder, step=='6')
        elif step == '8':
            db.execute('PRAGMA query_only=ON')
            while True:
                q = input('One SQL query per line, Enter to quit > ').strip()
                if not q:
                    break
                try:
                    check(q.lower().startswith(('select ', 'with ', 'explain ')), 'Use SELECT, WITH or EXPLAIN')
                    show(db, q)
                except (sqlite3.Error, ValueError) as e:
                    print(e)
    finally:
        db.close()


if __name__ == '__main__':
    run(sys.argv[1] if len(sys.argv)>1 else '7', ROOT/'data')
