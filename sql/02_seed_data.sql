USE ticketgo;

SET FOREIGN_KEY_CHECKS = 0;
TRUNCATE TABLE audit_logs;
TRUNCATE TABLE payments;
TRUNCATE TABLE order_items;
TRUNCATE TABLE seats;
TRUNCATE TABLE orders;
TRUNCATE TABLE seat_zones;
TRUNCATE TABLE event_sessions;
TRUNCATE TABLE events;
TRUNCATE TABLE seat_templates;
TRUNCATE TABLE venues;
TRUNCATE TABLE organizers;
TRUNCATE TABLE users;
SET FOREIGN_KEY_CHECKS = 1;

INSERT INTO users (
    uid_code, username, password_hash, email, phone, real_name, id_card, balance, status
) VALUES
('7301849265', 'alice', 'pbkdf2:sha256:demo_hash_alice', 'alice@example.com', '13800000001', '张晓雨', '310101200001010011', 500.00, 'active'),
('5184293076', 'bob', 'pbkdf2:sha256:demo_hash_bob', 'bob@example.com', '13800000002', '李明', '310101200002020022', 300.00, 'active'),
('9462051837', 'cathy', 'pbkdf2:sha256:demo_hash_cathy', 'cathy@example.com', '13800000003', '王佳怡', '310101200003030033', 800.00, 'active'),
('2847615039', 'david', 'pbkdf2:sha256:demo_hash_david', 'david@example.com', '13800000004', '陈浩', '310101200004040044', 150.00, 'active');

INSERT INTO organizers (
    username, password_hash, company_name, contact_person, contact_phone, business_license, status
) VALUES
('rockstar_admin', 'pbkdf2:sha256:demo_hash_organizer1', '星河演艺有限公司', '赵经理', '021-60000001', '91310000MA1K000001', 'approved'),
('theatre_admin', 'pbkdf2:sha256:demo_hash_organizer2', '春之声文化传媒', '钱经理', '021-60000002', '91310000MA1K000002', 'approved');

INSERT INTO venues (
    venue_name, address, city, capacity, description
) VALUES
('上海音乐厅', '上海市黄浦区延安东路523号', '上海', 1200, '适合音乐会和小型演唱会的经典剧场'),
('浦东体育馆', '上海市浦东新区云台路701号', '上海', 5000, '适合体育赛事和大型演出的综合场馆'),
('静安剧院', '上海市静安区南京西路1222号', '上海', 800, '适合话剧、音乐剧和实验剧目的中型剧院');

INSERT INTO seat_templates (
    venue_id, zone_name, row_count, col_count, base_price
) VALUES
((SELECT venue_id FROM venues WHERE venue_name = '上海音乐厅'), 'VIP区', 4, 8, 680.00),
((SELECT venue_id FROM venues WHERE venue_name = '上海音乐厅'), 'A区', 6, 10, 380.00),
((SELECT venue_id FROM venues WHERE venue_name = '上海音乐厅'), 'B区', 6, 12, 180.00),
((SELECT venue_id FROM venues WHERE venue_name = '浦东体育馆'), '内场区', 6, 10, 880.00),
((SELECT venue_id FROM venues WHERE venue_name = '浦东体育馆'), '看台A区', 8, 12, 480.00),
((SELECT venue_id FROM venues WHERE venue_name = '浦东体育馆'), '看台B区', 10, 14, 280.00),
((SELECT venue_id FROM venues WHERE venue_name = '静安剧院'), '前排区', 4, 8, 520.00),
((SELECT venue_id FROM venues WHERE venue_name = '静安剧院'), '中区', 6, 10, 320.00),
((SELECT venue_id FROM venues WHERE venue_name = '静安剧院'), '后区', 6, 10, 160.00);

INSERT INTO events (
    organizer_id, venue_id, event_name, event_type, description, poster_url, status
) VALUES
((SELECT organizer_id FROM organizers WHERE username = 'rockstar_admin'),
 (SELECT venue_id FROM venues WHERE venue_name = '浦东体育馆'),
 '夏夜摇滚音乐节', 'concert', '多组乐队同台演出，适合朋友结伴观看。', '/static/images/summer-rock.jpg', 'published'),
((SELECT organizer_id FROM organizers WHERE username = 'theatre_admin'),
 (SELECT venue_id FROM venues WHERE venue_name = '静安剧院'),
 '暗恋桃花源经典版', 'drama', '经典话剧复排版本，兼具喜剧与诗意。', '/static/images/secret-love.jpg', 'published'),
((SELECT organizer_id FROM organizers WHERE username = 'rockstar_admin'),
 (SELECT venue_id FROM venues WHERE venue_name = '上海音乐厅'),
 '城市弦乐四重奏', 'music', '古典弦乐专场，曲目覆盖莫扎特与德沃夏克。', '/static/images/string-quartet.jpg', 'published'),
((SELECT organizer_id FROM organizers WHERE username = 'rockstar_admin'),
 (SELECT venue_id FROM venues WHERE venue_name = '浦东体育馆'),
 '高校篮球邀请赛', 'sports', '四支高校球队参加的周末篮球赛事。', '/static/images/basketball.jpg', 'published'),
((SELECT organizer_id FROM organizers WHERE username = 'theatre_admin'),
 (SELECT venue_id FROM venues WHERE venue_name = '上海音乐厅'),
 '亲子魔术奇妙夜', 'other', '适合家庭观看的互动魔术秀。', '/static/images/magic-night.jpg', 'draft');

INSERT INTO event_sessions (
    event_id, session_time, door_open_time, sale_start_time, sale_end_time, status
) VALUES
((SELECT event_id FROM events WHERE event_name = '夏夜摇滚音乐节'), '2026-06-20 19:30:00', '2026-06-20 18:30:00', '2026-05-20 10:00:00', '2026-06-20 18:00:00', 'selling'),
((SELECT event_id FROM events WHERE event_name = '夏夜摇滚音乐节'), '2026-06-21 19:30:00', '2026-06-21 18:30:00', '2026-05-20 10:00:00', '2026-06-21 18:00:00', 'selling'),
((SELECT event_id FROM events WHERE event_name = '暗恋桃花源经典版'), '2026-06-15 19:00:00', '2026-06-15 18:20:00', '2026-05-18 10:00:00', '2026-06-15 18:30:00', 'selling'),
((SELECT event_id FROM events WHERE event_name = '暗恋桃花源经典版'), '2026-06-16 19:00:00', '2026-06-16 18:20:00', '2026-05-18 10:00:00', '2026-06-16 18:30:00', 'selling'),
((SELECT event_id FROM events WHERE event_name = '城市弦乐四重奏'), '2026-07-05 20:00:00', '2026-07-05 19:20:00', '2026-05-25 10:00:00', '2026-07-05 19:30:00', 'selling'),
((SELECT event_id FROM events WHERE event_name = '城市弦乐四重奏'), '2026-07-06 20:00:00', '2026-07-06 19:20:00', '2026-05-25 10:00:00', '2026-07-06 19:30:00', 'not_started'),
((SELECT event_id FROM events WHERE event_name = '高校篮球邀请赛'), '2026-06-28 15:00:00', '2026-06-28 14:00:00', '2026-05-22 10:00:00', '2026-06-28 14:30:00', 'selling'),
((SELECT event_id FROM events WHERE event_name = '亲子魔术奇妙夜'), '2026-07-12 14:30:00', '2026-07-12 13:50:00', '2026-06-01 10:00:00', '2026-07-12 14:00:00', 'not_started');

INSERT INTO seat_zones (
    session_id, zone_name, base_price, row_count, col_count
)
SELECT
    es.session_id,
    st.zone_name,
    st.base_price,
    st.row_count,
    st.col_count
FROM event_sessions es
JOIN events e ON es.event_id = e.event_id
JOIN seat_templates st ON e.venue_id = st.venue_id;

INSERT INTO seats (
    session_id, zone_id, seat_row, seat_col, seat_label, price, status
)
SELECT
    sz.session_id,
    sz.zone_id,
    row_numbers.n AS seat_row,
    col_numbers.n AS seat_col,
    CONCAT(CHAR(64 + row_numbers.n), '排', col_numbers.n, '座') AS seat_label,
    sz.base_price AS price,
    'available' AS status
FROM seat_zones sz
JOIN (
    SELECT 1 AS n UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4 UNION ALL SELECT 5
    UNION ALL SELECT 6 UNION ALL SELECT 7 UNION ALL SELECT 8 UNION ALL SELECT 9 UNION ALL SELECT 10
) row_numbers ON row_numbers.n <= sz.row_count
JOIN (
    SELECT 1 AS n UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4 UNION ALL SELECT 5
    UNION ALL SELECT 6 UNION ALL SELECT 7 UNION ALL SELECT 8 UNION ALL SELECT 9 UNION ALL SELECT 10
    UNION ALL SELECT 11 UNION ALL SELECT 12 UNION ALL SELECT 13 UNION ALL SELECT 14
) col_numbers ON col_numbers.n <= sz.col_count;

UPDATE event_sessions es
SET
    total_seats = (
        SELECT COUNT(*)
        FROM seats s
        WHERE s.session_id = es.session_id
    ),
    available_seats = (
        SELECT COUNT(*)
        FROM seats s
        WHERE s.session_id = es.session_id AND s.status = 'available'
    );
