-- Re-applies the segment fares from setup_db.sql.
-- In setup_db.sql these UPDATE statements run BEFORE the schedule_segments rows are inserted,
-- so on a fresh database every fare stays 0.00. manage.py init-db runs this file right after it.
UPDATE schedule_segments
SET fare = CASE
    WHEN segment_order = 1 THEN 20.00
    WHEN segment_order = 2 THEN 80.00
    WHEN segment_order = 3 THEN 30.00
    WHEN segment_order = 4 THEN 25.00
    WHEN segment_order = 5 THEN 25.00
    WHEN segment_order = 6 THEN 25.00
    WHEN segment_order = 7 THEN 25.00
    ELSE 20.00
END
WHERE schedule_id = 1;

UPDATE schedule_segments
SET fare = CASE
    WHEN segment_order = 1 THEN 20.00
    WHEN segment_order = 2 THEN 80.00
    WHEN segment_order = 3 THEN 30.00
    WHEN segment_order = 4 THEN 25.00
    WHEN segment_order = 5 THEN 25.00
    WHEN segment_order = 6 THEN 25.00
    WHEN segment_order = 7 THEN 25.00
    ELSE 20.00
END
WHERE schedule_id = 2;

UPDATE schedule_segments
SET fare = CASE
    WHEN segment_order = 1 THEN 20.00
    WHEN segment_order = 2 THEN 80.00
    WHEN segment_order = 3 THEN 30.00
    WHEN segment_order = 4 THEN 25.00
    WHEN segment_order = 5 THEN 25.00
    WHEN segment_order = 6 THEN 25.00
    WHEN segment_order = 7 THEN 25.00
    ELSE 20.00
END
WHERE schedule_id = 3;

UPDATE schedule_segments
SET fare = CASE
    WHEN segment_order = 1 THEN 20.00
    WHEN segment_order = 2 THEN 80.00
    WHEN segment_order = 3 THEN 30.00
    WHEN segment_order = 4 THEN 25.00
    WHEN segment_order = 5 THEN 25.00
    WHEN segment_order = 6 THEN 25.00
    WHEN segment_order = 7 THEN 25.00
    ELSE 20.00
END
WHERE schedule_id = 4;

UPDATE schedule_segments
SET fare = CASE
    WHEN segment_order = 1 THEN 20.00
    WHEN segment_order = 2 THEN 80.00
    WHEN segment_order = 3 THEN 30.00
    WHEN segment_order = 4 THEN 25.00
    WHEN segment_order = 5 THEN 25.00
    WHEN segment_order = 6 THEN 25.00
    WHEN segment_order = 7 THEN 25.00
    ELSE 20.00
END
WHERE schedule_id = 5;

UPDATE schedule_segments
SET fare = CASE
    WHEN segment_order = 1 THEN 20.00
    WHEN segment_order = 2 THEN 80.00
    WHEN segment_order = 3 THEN 30.00
    WHEN segment_order = 4 THEN 25.00
    WHEN segment_order = 5 THEN 25.00
    WHEN segment_order = 6 THEN 25.00
    WHEN segment_order = 7 THEN 25.00
    ELSE 20.00
END
WHERE schedule_id = 6;

UPDATE schedule_segments
SET fare = CASE
    WHEN segment_order = 1 THEN 20.00
    WHEN segment_order = 2 THEN 80.00
    WHEN segment_order = 3 THEN 30.00
    WHEN segment_order = 4 THEN 25.00
    WHEN segment_order = 5 THEN 25.00
    WHEN segment_order = 6 THEN 25.00
    WHEN segment_order = 7 THEN 25.00
    ELSE 20.00
END
WHERE schedule_id IN (7,8,9,10,11,12);
