# HEYTEA | Retail inventory pipeline

How much fruit should a store buy after yesterday’s sales are corrected? This independent portfolio project uses **150,000 synthetic order lines** to trace an inventory recommendation back to its source transactions. Inspired by beverage retail operations. No company data or internal systems are included.

## Run locally

Python 3.11+ with SQLite. No packages, network access or credentials required. From the repository root, run the isolated tests first.

```bash
python pipeline.py 7
python pipeline.py 1
python pipeline.py 2
python pipeline.py 6
python pipeline.py 4
python pipeline.py 5
```

Step 1 generates files, 2 loads the baseline, 6 injects a failure, 4 applies corrections and 5 replays them. Use step 3 to inspect results or 8 to query the database. On Windows, START.cmd provides the same menu with Python on PATH.

## Follow one correction

| S01, product A | Baseline | Corrected | Replay |
|---|---:|---:|---:|
| Cups on November 24 | 200 | 240 | 240 |
| Fruit needed at 30 mL per cup | 6 L | 7.2 L | 7.2 L |
| Purchase after 2 L on hand | 4 L | 5.2 L | 5.2 L |
| Fact changes across all stores | 150,000 | 2 | 0 |

A canceled cup and a late order for 41 cups produce the net increase of 40. Two invalid events go to quarantine. A duplicate cancellation and stale payment have no effect.

## Design

1. [Schema](schema.sql) and [ingestion](pipeline.py) preserve the source batch and line sequence. [Validation](stage.sql) flags invalid IDs, quantities, dates, stores and SKUs.
2. [Version resolution](transform.sql) ranks events per line and accepts only newer versions across batches. Retaining VOID prevents stale sales from reappearing.
3. [Daily sales](mart.sql) sums paid cups. [Orders](order.sql) expands recipes, aggregates milliliters across products and deducts shared stock once.

Try this in step 8 after applying corrections.

```sql
SELECT * FROM orders WHERE store='S01';
```

Only the fact load is incremental. Small marts rebuild inside the same transaction. The single-day forecast uses last week’s matching weekday. Fixed store coverage, immutable batches and consistent equal-version payloads are assumptions. For larger volumes, track affected old and new keys and rebuild only those partitions.
