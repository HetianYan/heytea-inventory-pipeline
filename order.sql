-- Predict Dec 1 using Nov 24 (same weekday last week).
-- Expand cups into recipe components BEFORE subtracting stock once.
WITH demand AS (
 SELECT d.store,r.ingredient,SUM(d.cups*r.ml) AS need
 FROM daily d JOIN recipe r USING(sku)
 WHERE d.day=date(:target,'-7 days') GROUP BY d.store,r.ingredient
)
INSERT INTO orders
SELECT d.store,d.ingredient,d.need,s.usable_ml,max(0,d.need-s.usable_ml)
FROM demand d JOIN stock s USING(store,ingredient);
