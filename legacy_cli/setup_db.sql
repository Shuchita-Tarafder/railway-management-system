-- ==================================================
-- RAILWAY TICKET BOOKING SYSTEM
-- COMPLETE DATABASE
-- ==================================================

DROP DATABASE IF EXISTS railway_db;

CREATE DATABASE railway_db;

USE railway_db;


-- ==================================================
-- 1. USERS TABLE
-- ==================================================

CREATE TABLE users(
    user_id INT AUTO_INCREMENT PRIMARY KEY,

    full_name VARCHAR(100) NOT NULL,

    phone VARCHAR(15) UNIQUE NOT NULL,

    email VARCHAR(100) UNIQUE NOT NULL,

    password VARCHAR(255) NOT NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
-- ==================================================
-- 2. Admin TABLE
-- ==================================================
CREATE TABLE admins (
    admin_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
INSERT INTO admins (full_name, email, password)
VALUES (
    'System Administrator',
    'admin@railway.com',
    'system123'
);
INSERT INTO admins (full_name, email, password)
VALUES (
    'Admin',
    'admin@gmail.com',
    'admin123'
);
-- ==================================================
-- 2. STATIONS TABLE
-- ==================================================

CREATE TABLE stations(
    station_id INT AUTO_INCREMENT PRIMARY KEY,

    station_name VARCHAR(100) NOT NULL,

    city VARCHAR(100) NOT NULL
);

-- ==================================================
-- 3. TRAINS TABLE
-- ==================================================

CREATE TABLE trains(
    train_id INT AUTO_INCREMENT PRIMARY KEY,
    train_name VARCHAR(100) NOT NULL,
    total_seats INT NOT NULL,
    CHECK(total_seats > 0)
);

-- ==================================================
-- 4. TRAIN ROUTES TABLE
-- ==================================================

-- Stores the physical route of each train.
-- stop_order represents the normal/forward direction.

CREATE TABLE train_routes(

    route_id INT AUTO_INCREMENT PRIMARY KEY,

    train_id INT NOT NULL,

    station_id INT NOT NULL,

    stop_order INT NOT NULL,

    FOREIGN KEY(train_id)
        REFERENCES trains(train_id)
        ON DELETE CASCADE,

    FOREIGN KEY(station_id)
        REFERENCES stations(station_id)
        ON DELETE RESTRICT,

    UNIQUE(train_id, station_id),

    UNIQUE(train_id, stop_order),

    CHECK(stop_order > 0)
);

-- ==================================================
-- 5. TRAIN SCHEDULES TABLE
-- ==================================================

-- A train can have two different schedules:
-- FORWARD: Dhaka -> Netrakona
-- RETURN:  Netrakona -> Dhaka

CREATE TABLE train_schedules(
    schedule_id INT AUTO_INCREMENT PRIMARY KEY,
    train_id INT NOT NULL,
    schedule_name VARCHAR(100) NOT NULL,
    train_number VARCHAR(20) UNIQUE NOT NULL,
    direction ENUM('FORWARD','RETURN') NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,

    FOREIGN KEY(train_id)
        REFERENCES trains(train_id)
        ON DELETE CASCADE,

    UNIQUE(train_id, schedule_name),

    INDEX idx_train_direction(train_id, direction)
);

-- ==================================================
-- 6. SCHEDULE STOPS TABLE
-- ==================================================

-- Stores station-wise arrival and departure times.
--
-- FORWARD schedule:
-- Dhaka -> Biman Bandar -> Netrakona
--
-- RETURN schedule:
-- Netrakona -> Biman Bandar -> Dhaka
--
-- stop_order is relative to the selected schedule.

CREATE TABLE schedule_stops(

    schedule_stop_id INT AUTO_INCREMENT PRIMARY KEY,

    schedule_id INT NOT NULL,

    route_id INT NOT NULL,

    stop_order INT NOT NULL,

    arrival_time TIME NULL,

    departure_time TIME NULL,

    FOREIGN KEY(schedule_id)
        REFERENCES train_schedules(schedule_id)
        ON DELETE CASCADE,

    FOREIGN KEY(route_id)
        REFERENCES train_routes(route_id)
        ON DELETE RESTRICT,

    UNIQUE(schedule_id, route_id),

    UNIQUE(schedule_id, stop_order),

    UNIQUE(schedule_id, schedule_stop_id),

    CHECK(stop_order > 0),

    INDEX idx_schedule_order(schedule_id, stop_order)
);

-- ==================================================
-- 7. SCHEDULE SEGMENTS TABLE
-- ==================================================

-- Each segment represents travel between two
-- consecutive stations in a particular schedule.
--
-- Example:
-- Dhaka -> Biman Bandar = Segment 1
-- Biman Bandar -> Joydebpur = Segment 2
-- Joydebpur -> Netrakona = Segment 3

CREATE TABLE schedule_segments(

    segment_id INT AUTO_INCREMENT PRIMARY KEY,

    schedule_id INT NOT NULL,

    from_stop_id INT NOT NULL,

    to_stop_id INT NOT NULL,

    segment_order INT NOT NULL,

    FOREIGN KEY(schedule_id)
        REFERENCES train_schedules(schedule_id)
        ON DELETE CASCADE,

    FOREIGN KEY(schedule_id, from_stop_id)
        REFERENCES schedule_stops(schedule_id, schedule_stop_id)
        ON DELETE CASCADE,

    FOREIGN KEY(schedule_id, to_stop_id)
        REFERENCES schedule_stops(schedule_id, schedule_stop_id)
        ON DELETE CASCADE,

    UNIQUE(schedule_id, segment_order),

    UNIQUE(schedule_id, from_stop_id, to_stop_id),

    CHECK(from_stop_id <> to_stop_id),

    CHECK(segment_order > 0)
);

ALTER TABLE schedule_segments
ADD COLUMN fare DECIMAL(10,2) NOT NULL DEFAULT 0.00;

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

-- Check segment fares with train/schedule/station names
SELECT
    ts.schedule_id,
    t.train_name,
    ts.train_number,
    ts.direction,
    ss.segment_order,
    st1.station_name AS from_station,
    st2.station_name AS to_station,
    ss.fare
FROM schedule_segments ss
JOIN train_schedules ts ON ss.schedule_id = ts.schedule_id
JOIN trains t ON ts.train_id = t.train_id
JOIN schedule_stops stop1 ON ss.from_stop_id = stop1.schedule_stop_id
JOIN schedule_stops stop2 ON ss.to_stop_id = stop2.schedule_stop_id
JOIN train_routes tr1 ON stop1.route_id = tr1.route_id
JOIN train_routes tr2 ON stop2.route_id = tr2.route_id
JOIN stations st1 ON tr1.station_id = st1.station_id
JOIN stations st2 ON tr2.station_id = st2.station_id
ORDER BY ts.schedule_id, ss.segment_order;

-- ==================================================
-- 8. COACHES TABLE
-- ==================================================

-- Stores compartments of each train.

CREATE TABLE coaches(

    coach_id INT AUTO_INCREMENT PRIMARY KEY,

    train_id INT NOT NULL,

    coach_name VARCHAR(20) NOT NULL,

    total_seats INT NOT NULL,

    FOREIGN KEY(train_id)
        REFERENCES trains(train_id)
        ON DELETE CASCADE,

    UNIQUE(train_id, coach_name),

    CHECK(total_seats > 0)
);


-- ==================================================
-- 9. SEATS TABLE
-- ==================================================

-- Stores individual seats inside each compartment.

CREATE TABLE seats(

    seat_id INT AUTO_INCREMENT PRIMARY KEY,

    coach_id INT NOT NULL,

    seat_number INT NOT NULL,

    FOREIGN KEY(coach_id)
        REFERENCES coaches(coach_id)
        ON DELETE CASCADE,

    UNIQUE(coach_id, seat_number),

    CHECK(seat_number > 0)
);


-- ==================================================
-- 10. BOOKINGS TABLE
-- ==================================================

-- Each booking belongs to a particular schedule.
-- Source and destination must belong to that schedule.

CREATE TABLE bookings(

    booking_id INT AUTO_INCREMENT PRIMARY KEY,

    user_id INT NOT NULL,

    schedule_id INT NOT NULL,

    source_stop_id INT NOT NULL,

    destination_stop_id INT NOT NULL,

    booking_date DATE NOT NULL DEFAULT (CURRENT_DATE),

    journey_date DATE NOT NULL,

    seat_count INT NOT NULL,

    booking_status ENUM(
        'CONFIRMED',
        'CANCELLED'
    ) DEFAULT 'CONFIRMED',

    FOREIGN KEY(user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,

    FOREIGN KEY(schedule_id)
        REFERENCES train_schedules(schedule_id)
        ON DELETE RESTRICT,

    FOREIGN KEY(schedule_id, source_stop_id)
        REFERENCES schedule_stops(schedule_id, schedule_stop_id)
        ON DELETE RESTRICT,

    FOREIGN KEY(schedule_id, destination_stop_id)
        REFERENCES schedule_stops(schedule_id, schedule_stop_id)
        ON DELETE RESTRICT,

    CHECK(seat_count > 0),

    CHECK(source_stop_id <> destination_stop_id),

    INDEX idx_schedule_journey(schedule_id, journey_date),

    INDEX idx_booking_user(user_id)
);


ALTER TABLE bookings
ADD COLUMN total_fare DECIMAL(10,2) NOT NULL DEFAULT 0.00,
ADD COLUMN payment_method VARCHAR(20) DEFAULT NULL;

-- ==================================================
-- 11. BOOKING SEATS TABLE
-- ==================================================

-- Connects individual seats with bookings.

CREATE TABLE booking_seats(

    booking_seat_id INT AUTO_INCREMENT PRIMARY KEY,

    booking_id INT NOT NULL,

    seat_id INT NOT NULL,

    FOREIGN KEY(booking_id)
        REFERENCES bookings(booking_id)
        ON DELETE CASCADE,

    FOREIGN KEY(seat_id)
        REFERENCES seats(seat_id)
        ON DELETE RESTRICT,

    UNIQUE(booking_id, seat_id)
);


-- ==================================================
-- 12. BOOKING SEAT SEGMENTS TABLE
-- ==================================================

-- This table is responsible for segment-based
-- seat availability.
--
-- The same seat can be booked on different
-- non-overlapping segments on the same journey date.
--
-- But the same seat cannot be booked twice
-- on the same segment and journey date.

CREATE TABLE booking_seat_segments(

    occupancy_id INT AUTO_INCREMENT PRIMARY KEY,

    booking_seat_id INT NOT NULL,

    seat_id INT NOT NULL,

    segment_id INT NOT NULL,

    journey_date DATE NOT NULL,

    FOREIGN KEY(booking_seat_id)
        REFERENCES booking_seats(booking_seat_id)
        ON DELETE CASCADE,

    FOREIGN KEY(seat_id)
        REFERENCES seats(seat_id)
        ON DELETE RESTRICT,

    FOREIGN KEY(segment_id)
        REFERENCES schedule_segments(segment_id)
        ON DELETE RESTRICT,

    UNIQUE(seat_id, journey_date, segment_id),

    INDEX idx_segment_date(segment_id, journey_date)
);


-- ==================================================
-- DATABASE CREATION COMPLETED
-- ==================================================

SELECT 'Railway Database Created Successfully!'
AS Message;

USE railway_db;

-- =========================================
-- 1. STATIONS
-- =========================================

INSERT INTO stations (station_id, station_name, city) VALUES
(1, 'Dhaka', 'Dhaka'),
(2, 'Biman Bandar', 'Dhaka'),
(3, 'Gafargaon', 'Mymensingh'),
(4, 'Mymensingh', 'Mymensingh'),
(5, 'Gouripur Myn', 'Mymensingh'),
(6, 'Shyamgonj', 'Netrokona'),
(7, 'Netrokona', 'Netrokona'),
(8, 'Thakrokona', 'Netrokona'),
(9, 'Barhatta', 'Netrokona'),
(10, 'Mohanganj', 'Netrokona'),
(11, 'Bhairab Bazar', 'Bhairab'),
(12, 'Brahmanbaria', 'Brahmanbaria'),
(13, 'Azampur', 'Habiganj'),
(14, 'Nayapara', 'Habiganj'),
(15, 'Shaistaganj', 'Habiganj'),
(16, 'Sreemangal', 'Moulvibazar'),
(17, 'Bhanugach', 'Moulvibazar'),
(18, 'Kulaura', 'Moulvibazar'),
(19, 'Maijgaon', 'Sylhet'),
(20, 'Sylhet', 'Sylhet'),
(21, 'Ashuganj', 'Brahmanbaria'),
(22, 'Mukundapur', 'Habiganj'),
(23, 'Harashpur', 'Habiganj'),
(24, 'Montola', 'Habiganj'),
(25, 'Shahaji Bazar', 'Habiganj'),
(26, 'Joydebpur', 'Gazipur'),
(27, 'Tangail', 'Tangail'),
(28, 'Ibrahimabad', 'Tangail'),
(29, 'SH M Monsur Ali', 'Sirajganj'),
(30, 'Jamtail', 'Sirajganj'),
(31, 'Ullapara', 'Sirajganj'),
(32, 'Boral Bridge', 'Pabna'),
(33, 'Chatmohar', 'Pabna'),
(34, 'Ishwardi Bypass', 'Pabna'),
(35, 'Abdulpur', 'Natore'),
(36, 'Arani', 'Rajshahi'),
(37, 'Rajshahi', 'Rajshahi'),
(38, 'Chapainawabganj', 'Chapainawabganj'),
(39, 'Mirzapur', 'Tangail');

-- =========================================
-- 2. TRAINS
-- =========================================

INSERT INTO trains (train_id, train_name, total_seats) VALUES
(1, 'Mohonganj Express', 240),
(2, 'Parabat Express', 240),
(3, 'Jayantika Express', 240),
(4, 'Dhumketu Express', 240),
(5, 'Banalata Express', 240),
(6, 'Silkcity Express', 240);

-- =========================================
-- 3. TRAIN ROUTES
-- =========================================

INSERT INTO train_routes
(route_id, train_id, station_id, stop_order)
VALUES

-- Mohonganj Express
(1, 1, 1, 1),
(2, 1, 2, 2),
(3, 1, 3, 3),
(4, 1, 4, 4),
(5, 1, 5, 5),
(6, 1, 6, 6),
(7, 1, 7, 7),
(8, 1, 8, 8),
(9, 1, 9, 9),
(10, 1, 10, 10),

-- Parabat Express
(11, 2, 1, 1),
(12, 2, 2, 2),
(13, 2, 11, 3),
(14, 2, 12, 4),
(15, 2, 13, 5),
(16, 2, 14, 6),
(17, 2, 15, 7),
(18, 2, 16, 8),
(19, 2, 17, 9),
(20, 2, 18, 10),
(21, 2, 19, 11),
(22, 2, 20, 12),

-- Jayantika Express
(23, 3, 1, 1),
(24, 3, 2, 2),
(25, 3, 21, 3),
(26, 3, 12, 4),
(27, 3, 13, 5),
(28, 3, 22, 6),
(29, 3, 23, 7),
(30, 3, 24, 8),
(31, 3, 14, 9),
(32, 3, 25, 10),
(33, 3, 15, 11),
(34, 3, 16, 12),
(35, 3, 17, 13),
(36, 3, 18, 14),
(37, 3, 19, 15),
(38, 3, 20, 16),

-- Dhumketu Express
(39, 4, 1, 1),
(40, 4, 2, 2),
(41, 4, 26, 3),
(42, 4, 27, 4),
(43, 4, 28, 5),
(44, 4, 29, 6),
(45, 4, 30, 7),
(46, 4, 31, 8),
(47, 4, 32, 9),
(48, 4, 33, 10),
(49, 4, 34, 11),
(50, 4, 35, 12),
(51, 4, 36, 13),
(52, 4, 37, 14),

-- Banalata Express
(53, 5, 1, 1),
(54, 5, 2, 2),
(55, 5, 37, 3),
(56, 5, 38, 4),

-- Silkcity Express
(57, 6, 1, 1),
(58, 6, 2, 2),
(59, 6, 26, 3),
(60, 6, 39, 4),
(61, 6, 27, 5),
(62, 6, 28, 6),
(63, 6, 29, 7),
(64, 6, 30, 8),
(65, 6, 31, 9),
(66, 6, 32, 10),
(67, 6, 33, 11),
(68, 6, 34, 12),
(69, 6, 35, 13),
(70, 6, 37, 14);

-- =========================================
-- 4. TRAIN SCHEDULES
-- =========================================

INSERT INTO train_schedules
(schedule_id, train_id, schedule_name, direction, train_number)
VALUES
(1, 1, 'Dhaka to Mohanganj', 'FORWARD', '789'),
(2, 1, 'Mohanganj to Dhaka', 'RETURN', '790'),

(3, 2, 'Dhaka to Sylhet', 'FORWARD', '709'),
(4, 2, 'Sylhet to Dhaka', 'RETURN', '710'),

(5, 3, 'Dhaka to Sylhet', 'FORWARD', '717'),
(6, 3, 'Sylhet to Dhaka', 'RETURN', '718'),

(7, 4, 'Dhaka to Rajshahi', 'FORWARD', '769'),
(8, 4, 'Rajshahi to Dhaka', 'RETURN', '770'),

(9, 5, 'Dhaka to Chapainawabganj', 'FORWARD', '791'),
(10, 5, 'Chapainawabganj to Dhaka', 'RETURN', '792'),

(11, 6, 'Dhaka to Rajshahi', 'FORWARD', '753'),
(12, 6, 'Rajshahi to Dhaka', 'RETURN', '754');

-- =========================================
-- 5. SCHEDULE STOPS
-- =========================================

INSERT INTO schedule_stops
(schedule_id, route_id, stop_order, arrival_time, departure_time)
VALUES

-- Mohonganj Express: Dhaka to Mohanganj
(1, 1, 1, NULL, '13:15'),
(1, 2, 2, '13:37', '13:42'),
(1, 3, 3, '15:21', '15:24'),
(1, 4, 4, '16:10', '16:30'),
(1, 5, 5, '16:54', '16:57'),
(1, 6, 6, '17:11', '17:14'),
(1, 7, 7, '17:33', '17:36'),
(1, 8, 8, '17:50', NULL),
(1, 9, 9, '18:01', '18:04'),
(1, 10, 10, '18:40', NULL),

-- Mohonganj Express: Mohanganj to Dhaka
(2, 10, 1, NULL, '23:00'),
(2, 9, 2, '23:16', '23:19'),
(2, 8, 3, '23:29', '23:32'),
(2, 7, 4, '23:50', '23:53'),
(2, 6, 5, '00:15', '00:18'),
(2, 5, 6, '00:32', '00:35'),
(2, 4, 7, '01:10', '01:30'),
(2, 3, 8, '02:18', '02:21'),
(2, 1, 9, '04:55', NULL),

-- Parabat Express: Dhaka to Sylhet
(3, 11, 1, NULL, '06:30'),
(3, 12, 2, '06:53', '06:58'),
(3, 13, 3, '08:03', '08:06'),
(3, 14, 4, '08:26', '08:29'),
(3, 15, 5, '08:50', '08:52'),
(3, 16, 6, '09:30', '09:32'),
(3, 17, 7, '09:52', '09:55'),
(3, 18, 8, '10:32', '10:35'),
(3, 19, 9, '10:54', '10:56'),
(3, 20, 10, '11:25', '11:28'),
(3, 21, 11, '11:55', '11:57'),
(3, 22, 12, '13:00', NULL),

-- Parabat Express: Sylhet to Dhaka
(4, 22, 1, NULL, '16:00'),
(4, 21, 2, '16:39', '16:41'),
(4, 20, 3, '17:06', '17:09'),
(4, 19, 4, '17:39', '17:41'),
(4, 18, 5, '17:59', '18:02'),
(4, 17, 6, '18:46', '18:49'),
(4, 16, 7, '19:10', '19:12'),
(4, 15, 8, '20:05', '20:07'),
(4, 14, 9, '20:30', '20:34'),
(4, 13, 10, '20:55', '20:58'),
(4, 12, 11, '22:12', NULL),
(4, 11, 12, '22:40', NULL),

-- Jayantika Express: Dhaka to Sylhet
(5, 23, 1, NULL, '11:15'),
(5, 24, 2, '11:38', '11:43'),
(5, 25, 3, '12:55', '12:57'),
(5, 26, 4, '13:11', '13:15'),
(5, 27, 5, '13:37', '13:39'),
(5, 28, 6, '13:52', '13:54'),
(5, 29, 7, '14:04', '14:06'),
(5, 30, 8, '14:30', '14:33'),
(5, 31, 9, '14:47', '14:49'),
(5, 32, 10, '15:00', '15:02'),
(5, 33, 11, '15:21', '15:24'),
(5, 34, 12, '16:01', '16:04'),
(5, 35, 13, '16:23', '16:25'),
(5, 36, 14, '17:05', '17:09'),
(5, 37, 15, '17:33', '17:35'),
(5, 38, 16, '19:00', NULL),

-- Jayantika Express: Sylhet to Dhaka
(6, 38, 1, NULL, '12:00'),
(6, 37, 2, '12:48', '12:50'),
(6, 36, 3, '13:17', '13:20'),
(6, 35, 4, '14:19', '14:21'),
(6, 34, 5, '14:40', '14:45'),
(6, 33, 6, '15:22', '15:25'),
(6, 32, 7, '15:37', '15:39'),
(6, 31, 8, '15:50', '15:52'),
(6, 30, 9, '16:07', '16:09'),
(6, 29, 10, '16:18', '16:20'),
(6, 28, 11, '16:30', '16:32'),
(6, 27, 12, '16:46', '16:48'),
(6, 26, 13, '17:09', '17:13'),
(6, 25, 14, '17:28', '17:30'),
(6, 24, 15, '18:40', NULL),
(6, 23, 16, '19:15', NULL),

-- Dhumketu Express: Dhaka to Rajshahi
(7, 39, 1, NULL, '06:00'),
(7, 40, 2, '06:23', '06:28'),
(7, 41, 3, '06:51', '06:53'),
(7, 42, 4, '07:47', '07:49'),
(7, 43, 5, '08:09', '08:11'),
(7, 44, 6, '08:27', '08:30'),
(7, 45, 7, '08:38', '08:44'),
(7, 46, 8, '08:56', '08:59'),
(7, 47, 9, '09:28', '09:31'),
(7, 48, 10, '09:44', '09:47'),
(7, 49, 11, '10:12', '10:15'),
(7, 50, 12, '10:33', '10:36'),
(7, 51, 13, '10:47', '10:49'),
(7, 52, 14, '11:40', NULL),

-- Dhumketu Express: Rajshahi to Dhaka
(8, 52, 1, NULL, '23:20'),
(8, 51, 2, '23:51', NULL),
(8, 50, 3, '00:05', '00:07'),
(8, 49, 4, '00:22', '00:25'),
(8, 48, 5, '00:45', '00:48'),
(8, 47, 6, '01:05', '01:08'),
(8, 44, 7, '01:57', '01:59'),
(8, 43, 8, '02:16', '02:18'),
(8, 41, 9, '03:32', '03:35'),
(8, 39, 10, '04:40', NULL),

-- Banalata Express: Dhaka to Chapainawabganj
(9, 53, 1, NULL, '13:30'),
(9, 54, 2, '13:53', '13:58'),
(9, 55, 3, '17:45', '18:05'),
(9, 56, 4, '19:15', NULL),

-- Banalata Express: Chapainawabganj to Dhaka
(10, 56, 1, NULL, '06:00'),
(10, 55, 2, '06:50', '07:00'),
(10, 53, 3, '11:35', NULL),

-- Silkcity Express: Dhaka to Rajshahi
(11, 57, 1, NULL, '14:30'),
(11, 58, 2, '14:53', '14:58'),
(11, 59, 3, '15:21', '15:24'),
(11, 60, 4, '15:57', '15:59'),
(11, 61, 5, '16:26', '16:28'),
(11, 62, 6, '16:48', '16:50'),
(11, 63, 7, '17:06', '17:09'),
(11, 64, 8, '17:17', '17:19'),
(11, 65, 9, '17:31', '17:34'),
(11, 66, 10, '18:06', '18:09'),
(11, 67, 11, '18:23', '18:28'),
(11, 68, 12, '18:48', '18:51'),
(11, 69, 13, '19:06', '19:09'),
(11, 70, 14, '20:20', NULL),

-- Silkcity Express: Rajshahi to Dhaka
(12, 70, 1, NULL, '07:40'),
(12, 69, 2, '08:20', '08:22'),
(12, 68, 3, '08:37', '08:39'),
(12, 67, 4, '08:58', '09:01'),
(12, 66, 5, '09:14', '09:17'),
(12, 65, 6, '09:36', '09:39'),
(12, 64, 7, '09:51', '09:53'),
(12, 63, 8, '10:01', '10:04'),
(12, 62, 9, '10:20', '10:22'),
(12, 61, 10, '10:42', '10:44'),
(12, 60, 11, '11:08', '11:10'),
(12, 59, 12, '12:05', '12:08'),
(12, 57, 13, '13:10', NULL);

-- =========================================
-- 6. SCHEDULE SEGMENTS
-- =========================================

INSERT INTO schedule_segments
(schedule_id, from_stop_id, to_stop_id, segment_order)

SELECT
    current_stop.schedule_id,
    current_stop.schedule_stop_id,
    next_stop.schedule_stop_id,
    current_stop.stop_order

FROM schedule_stops AS current_stop

JOIN schedule_stops AS next_stop
    ON current_stop.schedule_id = next_stop.schedule_id
    AND next_stop.stop_order = current_stop.stop_order + 1

ORDER BY current_stop.schedule_id, current_stop.stop_order;

-- =========================================
-- 7. COACHES
-- =========================================

-- =========================================
-- 7. COACHES
-- Representative layout: 6 coaches per train
-- 40 seats per coach
-- =========================================

INSERT INTO coaches
(train_id, coach_name, total_seats)
VALUES

-- Mohonganj Express
(1, 'KA', 40),
(1, 'KHA', 40),
(1, 'GA', 40),
(1, 'GHA', 40),
(1, 'UMO', 40),
(1, 'CHA', 40),

-- Parabat Express
(2, 'KA', 40),
(2, 'KHA', 40),
(2, 'GA', 40),
(2, 'GHA', 40),
(2, 'UMO', 40),
(2, 'CHA', 40),

-- Jayantika Express
(3, 'KA', 40),
(3, 'KHA', 40),
(3, 'GA', 40),
(3, 'GHA', 40),
(3, 'UMO', 40),
(3, 'CHA', 40),

-- Dhumketu Express
(4, 'KA', 40),
(4, 'KHA', 40),
(4, 'GA', 40),
(4, 'GHA', 40),
(4, 'UMO', 40),
(4, 'CHA', 40),

-- Banalata Express
(5, 'KA', 40),
(5, 'KHA', 40),
(5, 'GA', 40),
(5, 'GHA', 40),
(5, 'UMO', 40),
(5, 'CHA', 40),

-- Silkcity Express
(6, 'KA', 40),
(6, 'KHA', 40),
(6, 'GA', 40),
(6, 'GHA', 40),
(6, 'UMO', 40),
(6, 'CHA', 40);

-- =========================================
-- 8. SEATS
-- =========================================

INSERT INTO seats (coach_id, seat_number)

WITH RECURSIVE seat_numbers AS (

    SELECT 1 AS seat_number

    UNION ALL

    SELECT seat_number + 1
    FROM seat_numbers
    WHERE seat_number < 40
)

SELECT
    coaches.coach_id,
    seat_numbers.seat_number

FROM coaches

CROSS JOIN seat_numbers

ORDER BY coaches.coach_id, seat_numbers.seat_number;



-- Check stations
SELECT * FROM stations;

-- Check trains
SELECT * FROM trains;

-- Check routes
SELECT * FROM train_routes;

-- Check schedules
SELECT * FROM train_schedules;

-- Check schedule stops with station names
SELECT
    t.train_name,
    ts.train_number,
    ts.direction,
    s.station_name,
    ss.stop_order,
    ss.arrival_time,
    ss.departure_time

FROM schedule_stops ss

JOIN train_schedules ts
    ON ss.schedule_id = ts.schedule_id

JOIN trains t
    ON ts.train_id = t.train_id

JOIN train_routes tr
    ON ss.route_id = tr.route_id

JOIN stations s
    ON tr.station_id = s.station_id

ORDER BY ts.schedule_id, ss.stop_order;

-- Check number of segments
SELECT COUNT(*) AS total_segments
FROM schedule_segments;

-- Check coaches
SELECT * FROM coaches;

-- Check seats per train
SELECT
    t.train_name,
    COUNT(se.seat_id) AS total_seats

FROM trains t

JOIN coaches c
    ON t.train_id = c.train_id

JOIN seats se
    ON c.coach_id = se.coach_id

GROUP BY t.train_id, t.train_name;

