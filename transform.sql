-- One winner per order line. A newer VOID must supersede an older sale.
WITH ranked AS (
 SELECT *,ROW_NUMBER() OVER(PARTITION BY line_id ORDER BY version DESC,seq DESC) AS rn
 FROM stage WHERE reason IS NULL
)
INSERT INTO fact
SELECT line_id,version,day,store,sku,qty,status FROM ranked WHERE rn=1
ON CONFLICT(line_id) DO UPDATE SET
 version=excluded.version,day=excluded.day,store=excluded.store,
 sku=excluded.sku,qty=excluded.qty,status=excluded.status
WHERE excluded.version>fact.version;
