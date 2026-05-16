USE ticketgo;

INSERT INTO organizers (
    username, password_hash, company_name, contact_person, contact_phone, business_license, status
) VALUES
('demo_stage_admin', 'pbkdf2:sha256:demo_hash_organizer', '星火剧场制作', '周经理', '021-63000021', '91310000MORE00021', 'approved'),
('demo_family_admin', 'pbkdf2:sha256:demo_hash_organizer', '彩虹亲子娱乐', '吴经理', '021-63000022', '91310000MORE00022', 'approved'),
('demo_classic_admin', 'pbkdf2:sha256:demo_hash_organizer', '蓝鲸古典经纪', '郑经理', '021-63000023', '91310000MORE00023', 'approved')
ON DUPLICATE KEY UPDATE
    company_name = VALUES(company_name),
    contact_person = VALUES(contact_person),
    contact_phone = VALUES(contact_phone),
    business_license = VALUES(business_license),
    status = VALUES(status);

DROP PROCEDURE IF EXISTS sp_demo_add_event_with_session;

DELIMITER //

CREATE PROCEDURE sp_demo_add_event_with_session(
    IN p_organizer_username VARCHAR(50),
    IN p_venue_name VARCHAR(100),
    IN p_event_name VARCHAR(100),
    IN p_event_type VARCHAR(20),
    IN p_description TEXT,
    IN p_poster_url VARCHAR(255),
    IN p_event_status VARCHAR(20),
    IN p_session_time DATETIME
)
BEGIN
    DECLARE v_organizer_id BIGINT;
    DECLARE v_venue_id BIGINT;
    DECLARE v_event_id BIGINT;
    DECLARE v_session_id BIGINT;
    DECLARE v_total_seats INT DEFAULT 0;

    SELECT organizer_id INTO v_organizer_id
    FROM organizers
    WHERE username = p_organizer_username;

    SELECT venue_id INTO v_venue_id
    FROM venues
    WHERE venue_name = p_venue_name;

    IF v_organizer_id IS NOT NULL AND v_venue_id IS NOT NULL THEN
        SELECT event_id INTO v_event_id
        FROM events
        WHERE event_name = p_event_name
        LIMIT 1;

        IF v_event_id IS NULL THEN
            INSERT INTO events (
                organizer_id, venue_id, event_name, event_type, description, poster_url, status
            ) VALUES (
                v_organizer_id,
                v_venue_id,
                p_event_name,
                p_event_type,
                p_description,
                p_poster_url,
                p_event_status
            );
            SET v_event_id = LAST_INSERT_ID();
        ELSE
            UPDATE events
            SET
                organizer_id = v_organizer_id,
                venue_id = v_venue_id,
                event_type = p_event_type,
                description = p_description,
                poster_url = p_poster_url,
                status = p_event_status
            WHERE event_id = v_event_id;
        END IF;

        SELECT session_id INTO v_session_id
        FROM event_sessions
        WHERE event_id = v_event_id AND session_time = p_session_time
        LIMIT 1;

        IF v_session_id IS NULL THEN
            INSERT INTO event_sessions (
                event_id, session_time, door_open_time, sale_start_time, sale_end_time, status
            ) VALUES (
                v_event_id,
                p_session_time,
                DATE_SUB(p_session_time, INTERVAL 1 HOUR),
                NOW(),
                DATE_SUB(p_session_time, INTERVAL 30 MINUTE),
                CASE WHEN p_event_status = 'published' THEN 'selling' ELSE 'not_started' END
            );
            SET v_session_id = LAST_INSERT_ID();

            INSERT INTO seat_zones (
                session_id, zone_name, base_price, row_count, col_count
            )
            SELECT
                v_session_id,
                st.zone_name,
                st.base_price,
                st.row_count,
                st.col_count
            FROM seat_templates st
            WHERE st.venue_id = v_venue_id;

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
            ) col_numbers ON col_numbers.n <= sz.col_count
            WHERE sz.session_id = v_session_id;
        ELSE
            UPDATE event_sessions
            SET status = CASE WHEN p_event_status = 'published' THEN 'selling' ELSE 'not_started' END
            WHERE session_id = v_session_id;
        END IF;

        SELECT COUNT(*) INTO v_total_seats
        FROM seats
        WHERE session_id = v_session_id;

        UPDATE event_sessions
        SET
            total_seats = v_total_seats,
            available_seats = (
                SELECT COUNT(*)
                FROM seats
                WHERE session_id = v_session_id AND status = 'available'
            )
        WHERE session_id = v_session_id;
    END IF;
END//

DELIMITER ;

CALL sp_demo_add_event_with_session(
    'demo_classic_admin',
    '上海音乐厅',
    '爵士夜航',
    'music',
    '融合爵士、蓝调与城市流行的夜间音乐会。',
    '/static/images/jazz-night.jpg',
    'published',
    '2026-07-18 20:00:00'
);

CALL sp_demo_add_event_with_session(
    'demo_stage_admin',
    '静安剧院',
    '雾都来信',
    'drama',
    '悬疑题材话剧，围绕一封迟到十年的来信展开。',
    '/static/images/misty-letter.jpg',
    'published',
    '2026-07-20 19:30:00'
);

CALL sp_demo_add_event_with_session(
    'demo_family_admin',
    '上海音乐厅',
    '海底小纵队亲子音乐会',
    'music',
    '面向家庭观众的互动式亲子音乐会。',
    '/static/images/family-ocean.jpg',
    'published',
    '2026-07-26 15:00:00'
);

CALL sp_demo_add_event_with_session(
    'demo_sports_admin',
    '浦东体育馆',
    '城市羽毛球公开赛',
    'sports',
    '业余高手与城市俱乐部参与的羽毛球公开赛。',
    '/static/images/badminton-open.jpg',
    'published',
    '2026-08-02 14:00:00'
);

CALL sp_demo_add_event_with_session(
    'demo_live_admin',
    '浦东体育馆',
    '霓虹电音派对',
    'concert',
    '电子音乐、灯光秀和沉浸式舞台结合的大型现场。',
    '/static/images/neon-party.jpg',
    'published',
    '2026-08-08 21:00:00'
);

CALL sp_demo_add_event_with_session(
    'demo_stage_admin',
    '静安剧院',
    '深夜便利店',
    'drama',
    '温暖现实主义小剧场作品，讲述夜班店员与顾客的故事。',
    '/static/images/midnight-store.jpg',
    'draft',
    '2026-08-16 19:30:00'
);

DROP PROCEDURE IF EXISTS sp_demo_add_event_with_session;
