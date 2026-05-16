USE ticketgo;

DROP PROCEDURE IF EXISTS sp_book_seats;

DELIMITER //

CREATE PROCEDURE sp_book_seats(
    IN p_user_id BIGINT,
    IN p_session_id BIGINT,
    IN p_seat_ids JSON,
    OUT p_result INT,
    OUT p_order_no VARCHAR(32),
    OUT p_order_id BIGINT
)
main: BEGIN
    DECLARE v_requested_count INT DEFAULT 0;
    DECLARE v_matched_count INT DEFAULT 0;
    DECLARE v_available_count INT DEFAULT 0;
    DECLARE v_total_price DECIMAL(10, 2) DEFAULT 0.00;
    DECLARE v_user_count INT DEFAULT 0;
    DECLARE v_session_count INT DEFAULT 0;

    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        DROP TEMPORARY TABLE IF EXISTS tmp_requested_seats;
        SET p_result = -1;
        SET p_order_no = NULL;
        SET p_order_id = NULL;
    END;

    SET p_result = 0;
    SET p_order_no = NULL;
    SET p_order_id = NULL;

    IF p_user_id IS NULL
        OR p_session_id IS NULL
        OR p_seat_ids IS NULL
        OR JSON_VALID(p_seat_ids) = 0
        OR JSON_TYPE(p_seat_ids) != 'ARRAY'
        OR JSON_LENGTH(p_seat_ids) = 0 THEN
        SET p_result = -2;
        LEAVE main;
    END IF;

    CREATE TEMPORARY TABLE tmp_requested_seats (
        seat_id BIGINT PRIMARY KEY
    ) ENGINE = MEMORY;

    INSERT IGNORE INTO tmp_requested_seats (seat_id)
    SELECT seat_id
    FROM JSON_TABLE(
        p_seat_ids,
        '$[*]' COLUMNS (
            seat_id BIGINT PATH '$'
        )
    ) AS parsed_seats
    WHERE seat_id IS NOT NULL;

    SELECT COUNT(*) INTO v_requested_count
    FROM tmp_requested_seats;

    IF v_requested_count != JSON_LENGTH(p_seat_ids) THEN
        SET p_result = -2;
        DROP TEMPORARY TABLE IF EXISTS tmp_requested_seats;
        LEAVE main;
    END IF;

    SELECT COUNT(*) INTO v_user_count
    FROM users
    WHERE user_id = p_user_id AND status = 'active';

    SELECT COUNT(*) INTO v_session_count
    FROM event_sessions es
    JOIN events e ON es.event_id = e.event_id
    WHERE es.session_id = p_session_id
        AND es.status = 'selling'
        AND e.status = 'published';

    IF v_user_count = 0 OR v_session_count = 0 THEN
        SET p_result = -3;
        DROP TEMPORARY TABLE IF EXISTS tmp_requested_seats;
        LEAVE main;
    END IF;

    START TRANSACTION;

    SELECT COUNT(*), SUM(CASE WHEN locked_seats.status = 'available' THEN 1 ELSE 0 END)
    INTO v_matched_count, v_available_count
    FROM (
        SELECT s.seat_id, s.status
        FROM seats s
        JOIN tmp_requested_seats rs ON s.seat_id = rs.seat_id
        WHERE s.session_id = p_session_id
        FOR UPDATE
    ) AS locked_seats;

    IF v_matched_count != v_requested_count OR v_available_count != v_requested_count THEN
        SET p_result = 0;
        ROLLBACK;
        DROP TEMPORARY TABLE IF EXISTS tmp_requested_seats;
        LEAVE main;
    END IF;

    SELECT SUM(s.price) INTO v_total_price
    FROM seats s
    JOIN tmp_requested_seats rs ON s.seat_id = rs.seat_id
    WHERE s.session_id = p_session_id;

    SET p_order_no = CONCAT(
        'TG',
        DATE_FORMAT(NOW(6), '%Y%m%d%H%i%s'),
        LPAD(MICROSECOND(NOW(6)), 6, '0'),
        LPAD(p_user_id, 4, '0')
    );

    INSERT INTO orders (
        order_no, user_id, session_id, total_amount, status, expire_time
    ) VALUES (
        p_order_no,
        p_user_id,
        p_session_id,
        v_total_price,
        'pending',
        DATE_ADD(NOW(), INTERVAL 15 MINUTE)
    );

    SET p_order_id = LAST_INSERT_ID();

    INSERT INTO order_items (order_id, seat_id, price)
    SELECT p_order_id, s.seat_id, s.price
    FROM seats s
    JOIN tmp_requested_seats rs ON s.seat_id = rs.seat_id
    WHERE s.session_id = p_session_id;

    UPDATE seats s
    JOIN tmp_requested_seats rs ON s.seat_id = rs.seat_id
    SET
        s.status = 'locked',
        s.lock_time = NOW(),
        s.lock_order_id = p_order_id
    WHERE s.session_id = p_session_id;

    UPDATE event_sessions
    SET available_seats = available_seats - v_requested_count
    WHERE session_id = p_session_id;

    SET p_result = 1;

    COMMIT;
    DROP TEMPORARY TABLE IF EXISTS tmp_requested_seats;
END//

DELIMITER ;

DROP PROCEDURE IF EXISTS sp_pay_order;
DROP PROCEDURE IF EXISTS sp_cancel_order;

DELIMITER //

CREATE PROCEDURE sp_pay_order(
    IN p_order_no VARCHAR(32),
    OUT p_result INT
)
main: BEGIN
    DECLARE v_order_id BIGINT;
    DECLARE v_amount DECIMAL(10, 2);
    DECLARE v_expire_time DATETIME;
    DECLARE v_item_count INT DEFAULT 0;
    DECLARE v_updated_seats INT DEFAULT 0;
    DECLARE v_not_found BOOL DEFAULT FALSE;

    DECLARE CONTINUE HANDLER FOR NOT FOUND SET v_not_found = TRUE;
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        SET p_result = -1;
    END;

    SET p_result = 0;

    IF p_order_no IS NULL OR TRIM(p_order_no) = '' THEN
        SET p_result = -2;
        LEAVE main;
    END IF;

    START TRANSACTION;

    SET v_not_found = FALSE;
    SELECT order_id, total_amount, expire_time
    INTO v_order_id, v_amount, v_expire_time
    FROM orders
    WHERE order_no = p_order_no AND status = 'pending'
    FOR UPDATE;

    IF v_not_found THEN
        SET p_result = 0;
        ROLLBACK;
        LEAVE main;
    END IF;

    IF v_expire_time IS NOT NULL AND v_expire_time < NOW() THEN
        SELECT COUNT(*) INTO v_item_count
        FROM seats
        WHERE lock_order_id = v_order_id;

        UPDATE seats
        SET status = 'available',
            lock_time = NULL,
            lock_order_id = NULL
        WHERE lock_order_id = v_order_id;

        UPDATE event_sessions es
        JOIN orders o ON es.session_id = o.session_id
        SET es.available_seats = es.available_seats + v_item_count
        WHERE o.order_id = v_order_id;

        UPDATE orders
        SET status = 'cancelled',
            cancel_reason = '订单已超时，无法支付'
        WHERE order_id = v_order_id;

        SET p_result = -3;
        COMMIT;
        LEAVE main;
    END IF;

    SELECT COUNT(*) INTO v_item_count
    FROM order_items
    WHERE order_id = v_order_id;

    UPDATE seats
    SET status = 'sold',
        lock_time = NULL
    WHERE lock_order_id = v_order_id AND status = 'locked';

    SET v_updated_seats = ROW_COUNT();

    IF v_item_count = 0 OR v_updated_seats != v_item_count THEN
        SET p_result = -1;
        ROLLBACK;
        LEAVE main;
    END IF;

    UPDATE orders
    SET status = 'paid',
        pay_time = NOW()
    WHERE order_id = v_order_id;

    INSERT INTO payments (
        order_id, amount, payment_method, payment_time, status, transaction_no
    ) VALUES (
        v_order_id,
        v_amount,
        'balance',
        NOW(),
        'success',
        CONCAT('PAY', DATE_FORMAT(NOW(6), '%Y%m%d%H%i%s'), LPAD(MICROSECOND(NOW(6)), 6, '0'))
    );

    SET p_result = 1;
    COMMIT;
END//

CREATE PROCEDURE sp_cancel_order(
    IN p_order_no VARCHAR(32),
    IN p_reason VARCHAR(255),
    OUT p_result INT
)
main: BEGIN
    DECLARE v_order_id BIGINT;
    DECLARE v_session_id BIGINT;
    DECLARE v_status VARCHAR(20);
    DECLARE v_seat_count INT DEFAULT 0;
    DECLARE v_cancel_reason VARCHAR(255);
    DECLARE v_not_found BOOL DEFAULT FALSE;

    DECLARE CONTINUE HANDLER FOR NOT FOUND SET v_not_found = TRUE;
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        SET p_result = -1;
    END;

    SET p_result = 0;

    IF p_order_no IS NULL OR TRIM(p_order_no) = '' THEN
        SET p_result = -2;
        LEAVE main;
    END IF;

    SET v_cancel_reason = COALESCE(NULLIF(TRIM(p_reason), ''), '用户取消订单');

    START TRANSACTION;

    SET v_not_found = FALSE;
    SELECT order_id, session_id, status
    INTO v_order_id, v_session_id, v_status
    FROM orders
    WHERE order_no = p_order_no AND status IN ('pending', 'paid')
    FOR UPDATE;

    IF v_not_found THEN
        SET p_result = 0;
        ROLLBACK;
        LEAVE main;
    END IF;

    SELECT COUNT(*) INTO v_seat_count
    FROM seats
    WHERE lock_order_id = v_order_id;

    IF v_status = 'pending' THEN
        UPDATE orders
        SET status = 'cancelled',
            cancel_reason = v_cancel_reason
        WHERE order_id = v_order_id;
    ELSE
        UPDATE orders
        SET status = 'refunded',
            cancel_reason = v_cancel_reason
        WHERE order_id = v_order_id;

        UPDATE payments
        SET status = 'refunded'
        WHERE order_id = v_order_id AND status = 'success';
    END IF;

    UPDATE seats
    SET status = 'available',
        lock_time = NULL,
        lock_order_id = NULL
    WHERE lock_order_id = v_order_id;

    IF v_seat_count > 0 THEN
        UPDATE event_sessions
        SET available_seats = available_seats + v_seat_count
        WHERE session_id = v_session_id;
    END IF;

    SET p_result = 1;
    COMMIT;
END//

DELIMITER ;
