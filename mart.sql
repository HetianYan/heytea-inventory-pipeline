-- Recompute the small daily mart so a correction can move across keys.
INSERT INTO daily
SELECT day,store,sku,SUM(qty)
FROM fact WHERE status='PAID' GROUP BY day,store,sku;
