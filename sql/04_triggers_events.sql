USE ticketgo;

SET GLOBAL event_scheduler = ON;

DROP TRIGGER IF EXISTS tr_order_status_change;
DROP EVENT IF EXISTS ev_release_expired_orders;

DELIMITER //

CREATE TRIGGER tr_order_status_change
AFTER UPDATE ON orders
FOR EACH ROW
BEGIN
    IF OLD.status <> NEW.status THEN
        INSERT INTO audit_logs (
            user_id, action, description, create_time
        ) VALUES (
            NEW.user_id,
            'ORDER_STATUS_CHANGE',
            CONCAT(
                '订单 ', NEW.order_no,
                ' 状态从 ', OLD.status,
                ' 变更为 ', NEW.status
            ),
            NOW()
        );
    END IF;
END//

CREATE EVENT ev_release_expired_orders
ON SCHEDULE EVERY 1 MINUTE
STARTS CURRENT_TIMESTAMP + INTERVAL 1 MINUTE
DO
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        DROP TEMPORARY TABLE IF EXISTS tmp_expired_orders;
    END;

    START TRANSACTION;

    CREATE TEMPORARY TABLE tmp_expired_orders (
        order_id BIGINT PRIMARY KEY,
        session_id BIGINT NOT NULL,
        seat_count INT NOT NULL
    ) ENGINE = MEMORY;

    INSERT INTO tmp_expired_orders (order_id, session_id, seat_count)
    SELECT
        o.order_id,
        o.session_id,
        COUNT(s.seat_id) AS seat_count
    FROM orders o
    LEFT JOIN seats s ON s.lock_order_id = o.order_id
    WHERE o.status = 'pending'
        AND o.expire_time < NOW()
    GROUP BY o.order_id, o.session_id;

    UPDATE seats s
    JOIN tmp_expired_orders teo ON s.lock_order_id = teo.order_id
    SET
        s.status = 'available',
        s.lock_time = NULL,
        s.lock_order_id = NULL
    WHERE s.status = 'locked';

    UPDATE event_sessions es
    JOIN (
        SELECT session_id, SUM(seat_count) AS released_count
        FROM tmp_expired_orders
        GROUP BY session_id
    ) released ON es.session_id = released.session_id
    SET es.available_seats = es.available_seats + released.released_count;

    UPDATE orders o
    JOIN tmp_expired_orders teo ON o.order_id = teo.order_id
    SET
        o.status = 'cancelled',
        o.cancel_reason = '订单超时自动取消';

    DROP TEMPORARY TABLE IF EXISTS tmp_expired_orders;

    COMMIT;
END//

DELIMITER ;
