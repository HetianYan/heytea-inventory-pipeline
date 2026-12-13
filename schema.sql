CREATE TABLE IF NOT EXISTS raw(
 batch TEXT, seq INTEGER, line_id TEXT, version INTEGER, day TEXT,
 store TEXT, sku TEXT, qty INTEGER, status TEXT, PRIMARY KEY(batch,seq)
);
CREATE TABLE IF NOT EXISTS recipe(
 sku TEXT, ingredient TEXT, ml INTEGER CHECK(ml>0), PRIMARY KEY(sku,ingredient)
);
INSERT OR IGNORE INTO recipe VALUES
 ('A','fruit',30),('A','milk',50),('B','milk',80);
CREATE TABLE IF NOT EXISTS stock(
 store TEXT, ingredient TEXT, usable_ml INTEGER CHECK(usable_ml>=0),
 PRIMARY KEY(store,ingredient)
);
CREATE TABLE IF NOT EXISTS fact(
 line_id TEXT PRIMARY KEY, version INTEGER, day TEXT, store TEXT,
 sku TEXT, qty INTEGER CHECK(qty>0), status TEXT
);
CREATE TABLE IF NOT EXISTS rejected(batch TEXT,seq INTEGER,reason TEXT,PRIMARY KEY(batch,seq));
CREATE TABLE IF NOT EXISTS daily(day TEXT,store TEXT,sku TEXT,cups INTEGER,PRIMARY KEY(day,store,sku));
CREATE TABLE IF NOT EXISTS orders(store TEXT,ingredient TEXT,need_ml INTEGER,
 usable_ml INTEGER,order_ml INTEGER,PRIMARY KEY(store,ingredient));
CREATE TABLE IF NOT EXISTS runs(run_id INTEGER PRIMARY KEY,batch TEXT,rows_read INTEGER,
 bad INTEGER,changed INTEGER,cups INTEGER,elapsed_ms INTEGER);
