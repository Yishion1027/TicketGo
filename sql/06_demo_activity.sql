USE ticketgo;

DROP TEMPORARY TABLE IF EXISTS tmp_demo_order_ids;
DROP TEMPORARY TABLE IF EXISTS tmp_demo_order_seats;

CREATE TEMPORARY TABLE tmp_demo_order_ids AS
SELECT o.order_id
FROM orders o
JOIN users u ON o.user_id = u.user_id
WHERE u.username LIKE 'demo_%';

CREATE TEMPORARY TABLE tmp_demo_order_seats AS
SELECT DISTINCT oi.seat_id
FROM order_items oi
JOIN tmp_demo_order_ids t ON oi.order_id = t.order_id;

UPDATE seats s
JOIN tmp_demo_order_seats ds ON s.seat_id = ds.seat_id
SET
    s.status = 'available',
    s.lock_time = NULL,
    s.lock_order_id = NULL;

DELETE al
FROM audit_logs al
JOIN users u ON al.user_id = u.user_id
WHERE u.username LIKE 'demo_%';

DELETE o
FROM orders o
JOIN tmp_demo_order_ids t ON o.order_id = t.order_id;

INSERT INTO users (
    uid_code, username, password_hash, email, phone, real_name, id_card, balance, status
) VALUES
('9037462815', 'demo_anna', 'pbkdf2:sha256:demo_hash_user', 'demo_anna@example.com', '13910000001', '安娜', '310101200101010001', 880.00, 'active'),
('6172948305', 'demo_ben', 'pbkdf2:sha256:demo_hash_user', 'demo_ben@example.com', '13910000002', '白彬', '310101200102020002', 620.00, 'active'),
('4509281736', 'demo_chloe', 'pbkdf2:sha256:demo_hash_user', 'demo_chloe@example.com', '13910000003', '陈可', '310101200103030003', 460.00, 'active'),
('8293017465', 'demo_dylan', 'pbkdf2:sha256:demo_hash_user', 'demo_dylan@example.com', '13910000004', '丁远', '310101200104040004', 720.00, 'active'),
('1765309482', 'demo_eva', 'pbkdf2:sha256:demo_hash_user', 'demo_eva@example.com', '13910000005', '方怡', '310101200105050005', 980.00, 'active'),
('3948172605', 'demo_felix', 'pbkdf2:sha256:demo_hash_user', 'demo_felix@example.com', '13910000006', '高飞', '310101200106060006', 300.00, 'active'),
('6825049137', 'demo_grace', 'pbkdf2:sha256:demo_hash_user', 'demo_grace@example.com', '13910000007', '何佳', '310101200107070007', 540.00, 'active'),
('2509364817', 'demo_henry', 'pbkdf2:sha256:demo_hash_user', 'demo_henry@example.com', '13910000008', '胡航', '310101200108080008', 660.00, 'active'),
('7416083925', 'demo_iris', 'pbkdf2:sha256:demo_hash_user', 'demo_iris@example.com', '13910000009', '林依', '310101200109090009', 760.00, 'active'),
('5369271048', 'demo_jason', 'pbkdf2:sha256:demo_hash_user', 'demo_jason@example.com', '13910000010', '姜森', '310101200110100010', 520.00, 'active')
ON DUPLICATE KEY UPDATE
    uid_code = VALUES(uid_code),
    phone = VALUES(phone),
    real_name = VALUES(real_name),
    balance = VALUES(balance),
    status = VALUES(status);

INSERT INTO organizers (
    username, password_hash, company_name, contact_person, contact_phone, business_license, status
) VALUES
('demo_live_admin', 'pbkdf2:sha256:demo_hash_organizer', '晨星现场娱乐', '沈经理', '021-62000011', '91310000DEMO00011', 'approved'),
('demo_sports_admin', 'pbkdf2:sha256:demo_hash_organizer', '锋线体育运营', '陆经理', '021-62000012', '91310000DEMO00012', 'approved')
ON DUPLICATE KEY UPDATE
    company_name = VALUES(company_name),
    contact_person = VALUES(contact_person),
    contact_phone = VALUES(contact_phone),
    business_license = VALUES(business_license),
    status = VALUES(status);

DROP PROCEDURE IF EXISTS sp_demo_make_order;

DELIMITER //

CREATE PROCEDURE sp_demo_make_order(
    IN p_username VARCHAR(50),
    IN p_session_id BIGINT,
    IN p_seat_count INT,
    IN p_target_status VARCHAR(20),
    IN p_days_ago INT
)
BEGIN
    DECLARE v_user_id BIGINT;
    DECLARE v_seat_ids JSON;
    DECLARE v_result INT DEFAULT 0;
    DECLARE v_order_no VARCHAR(32);
    DECLARE v_order_id BIGINT;
    DECLARE v_pay_result INT DEFAULT 0;
    DECLARE v_cancel_result INT DEFAULT 0;

    SELECT user_id INTO v_user_id
    FROM users
    WHERE username = p_username;

    SELECT JSON_ARRAYAGG(seat_id) INTO v_seat_ids
    FROM (
        SELECT seat_id
        FROM seats
        WHERE session_id = p_session_id AND status = 'available'
        ORDER BY seat_id
        LIMIT p_seat_count
    ) selected_seats;

    IF v_user_id IS NOT NULL AND JSON_LENGTH(v_seat_ids) = p_seat_count THEN
        CALL sp_book_seats(v_user_id, p_session_id, v_seat_ids, v_result, v_order_no, v_order_id);

        IF v_result = 1 THEN
            IF p_target_status = 'paid' THEN
                CALL sp_pay_order(v_order_no, v_pay_result);
                UPDATE orders
                SET
                    create_time = DATE_SUB(create_time, INTERVAL p_days_ago DAY),
                    pay_time = DATE_SUB(pay_time, INTERVAL p_days_ago DAY),
                    expire_time = DATE_SUB(expire_time, INTERVAL p_days_ago DAY)
                WHERE order_id = v_order_id;

                UPDATE payments
                SET
                    payment_time = DATE_SUB(payment_time, INTERVAL p_days_ago DAY),
                    create_time = DATE_SUB(create_time, INTERVAL p_days_ago DAY)
                WHERE order_id = v_order_id;
            ELSEIF p_target_status = 'pending' THEN
                UPDATE orders
                SET
                    create_time = DATE_SUB(create_time, INTERVAL p_days_ago DAY),
                    expire_time = DATE_ADD(NOW(), INTERVAL 15 MINUTE)
                WHERE order_id = v_order_id;
            ELSEIF p_target_status = 'cancelled' THEN
                CALL sp_cancel_order(v_order_no, '演示数据：用户取消', v_cancel_result);
                UPDATE orders
                SET create_time = DATE_SUB(create_time, INTERVAL p_days_ago DAY)
                WHERE order_id = v_order_id;
            ELSEIF p_target_status = 'refunded' THEN
                CALL sp_pay_order(v_order_no, v_pay_result);
                CALL sp_cancel_order(v_order_no, '演示数据：退票处理', v_cancel_result);
                UPDATE orders
                SET
                    create_time = DATE_SUB(create_time, INTERVAL p_days_ago DAY),
                    pay_time = DATE_SUB(pay_time, INTERVAL p_days_ago DAY)
                WHERE order_id = v_order_id;

                UPDATE payments
                SET
                    payment_time = DATE_SUB(payment_time, INTERVAL p_days_ago DAY),
                    create_time = DATE_SUB(create_time, INTERVAL p_days_ago DAY)
                WHERE order_id = v_order_id;
            END IF;
        END IF;
    END IF;
END//

DELIMITER ;

CALL sp_demo_make_order('demo_anna', 1, 2, 'paid', 9);
CALL sp_demo_make_order('demo_ben', 1, 3, 'paid', 8);
CALL sp_demo_make_order('demo_chloe', 2, 2, 'paid', 7);
CALL sp_demo_make_order('demo_dylan', 2, 4, 'paid', 7);
CALL sp_demo_make_order('demo_eva', 3, 2, 'paid', 6);
CALL sp_demo_make_order('demo_felix', 3, 3, 'paid', 5);
CALL sp_demo_make_order('demo_grace', 4, 2, 'paid', 4);
CALL sp_demo_make_order('demo_henry', 5, 2, 'paid', 3);
CALL sp_demo_make_order('demo_iris', 5, 4, 'paid', 2);
CALL sp_demo_make_order('demo_jason', 7, 3, 'paid', 1);
CALL sp_demo_make_order('demo_anna', 7, 2, 'paid', 0);
CALL sp_demo_make_order('demo_ben', 1, 2, 'pending', 0);
CALL sp_demo_make_order('demo_chloe', 3, 2, 'pending', 0);
CALL sp_demo_make_order('demo_dylan', 5, 1, 'pending', 0);
CALL sp_demo_make_order('demo_eva', 2, 2, 'cancelled', 3);
CALL sp_demo_make_order('demo_felix', 4, 2, 'cancelled', 2);
CALL sp_demo_make_order('demo_grace', 1, 2, 'refunded', 5);
CALL sp_demo_make_order('demo_henry', 7, 2, 'refunded', 1);

DROP PROCEDURE IF EXISTS sp_demo_make_order;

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
