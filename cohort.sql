-- One row per posting we watched from its first day.
-- status(id, day, is_open) comes from the daily snapshots.
-- postings(id, posted, category, company, title) comes from the current list.
WITH bounds AS (
    SELECT min(day) AS first_day, max(day) AS last_day FROM status
),
open_days AS (
    SELECT id,
           min(day)  AS first_open,
           max(day)  AS last_open,
           count(*)  AS days_seen_open
    FROM status
    WHERE is_open = 1
    GROUP BY id
)
SELECT o.id, p.company, p.title, p.category,
       o.first_open,
       o.last_open,
       date_diff('day', o.first_open, o.last_open) + 1                  AS days_open,
       (o.last_open < b.last_day)                                       AS closed,
       date_diff('day', o.first_open, o.last_open) + 1 > o.days_seen_open AS reopened
FROM open_days o
JOIN postings p USING (id)
CROSS JOIN bounds b
WHERE o.first_open > b.first_day                                -- already open on day 1: start unknown
  AND date_diff('day', p.posted, o.first_open) BETWEEN -1 AND 2 -- listed late: start unknown
ORDER BY o.first_open, o.id
