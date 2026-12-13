CREATE TEMP TABLE stage AS
SELECT r.*, CASE
 WHEN trim(line_id)='' OR typeof(version)<>'integer' OR version<1 THEN 'bad key/version'
 WHEN typeof(qty)<>'integer' OR qty<=0 THEN 'invalid quantity'
 WHEN status NOT IN ('PAID','VOID') THEN 'unknown status'
 WHEN date(day,'+0 days') IS NOT day OR day NOT BETWEEN '2026-11-01' AND '2026-11-30' THEN 'invalid date'
 WHEN NOT EXISTS(SELECT 1 FROM recipe p WHERE p.sku=r.sku) THEN 'unknown SKU'
 WHEN NOT EXISTS(SELECT 1 FROM stock s WHERE s.store=r.store) THEN 'unknown store'
 END AS reason
FROM raw r WHERE batch=:batch;
