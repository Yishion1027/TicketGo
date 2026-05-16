import os
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

import pymysql


DB_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
    "user": os.getenv("MYSQL_USER", "root"),
    "password": os.getenv("MYSQL_PASSWORD", ""),
    "database": os.getenv("MYSQL_DATABASE", "ticketgo"),
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor,
    "autocommit": True,
}


def get_connection():
    return pymysql.connect(**DB_CONFIG)


def test_multiple_buyers_cannot_book_same_seat():
    session_id = 1
    seat_id = pick_available_seat(session_id)
    contenders = 12
    barrier = threading.Barrier(contenders)

    with ThreadPoolExecutor(max_workers=contenders) as executor:
        futures = [
            executor.submit(try_book_one_seat, barrier, user_id, session_id, seat_id)
            for user_id in cycle_user_ids(contenders)
        ]
        results = [future.result() for future in as_completed(futures)]

    success_results = [row for row in results if row["result_code"] == 1]
    failure_results = [row for row in results if row["result_code"] == 0]
    unexpected_results = [row for row in results if row["result_code"] not in (0, 1)]

    assert len(success_results) == 1
    assert len(failure_results) == contenders - 1
    assert unexpected_results == []

    successful_order_no = success_results[0]["order_no"]
    successful_order_id = success_results[0]["order_id"]

    assert_booking_consistency(successful_order_id, successful_order_no, seat_id)
    cleanup_order(successful_order_no)
    assert_seat_released(seat_id)


def pick_available_seat(session_id):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT seat_id
                FROM seats
                WHERE session_id = %s AND status = 'available'
                ORDER BY seat_id
                LIMIT 1
                """,
                (session_id,),
            )
            row = cursor.fetchone()
    assert row is not None, "测试场次没有可用座位"
    return row["seat_id"]


def cycle_user_ids(count):
    user_ids = [1, 2, 3, 4]
    return [user_ids[index % len(user_ids)] for index in range(count)]


def try_book_one_seat(barrier, user_id, session_id, seat_id):
    barrier.wait(timeout=10)
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SET @result = NULL, @order_no = NULL, @order_id = NULL")
            cursor.execute(
                "CALL sp_book_seats(%s, %s, JSON_ARRAY(%s), @result, @order_no, @order_id)",
                (user_id, session_id, seat_id),
            )
            cursor.execute(
                """
                SELECT
                    @result AS result_code,
                    @order_no AS order_no,
                    @order_id AS order_id
                """
            )
            return cursor.fetchone()


def assert_booking_consistency(order_id, order_no, seat_id):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    o.order_id,
                    o.order_no,
                    o.status AS order_status,
                    COUNT(oi.item_id) AS item_count,
                    s.status AS seat_status,
                    s.lock_order_id
                FROM orders o
                JOIN order_items oi ON o.order_id = oi.order_id
                JOIN seats s ON oi.seat_id = s.seat_id
                WHERE o.order_id = %s AND o.order_no = %s AND oi.seat_id = %s
                GROUP BY o.order_id, o.order_no, o.status, s.status, s.lock_order_id
                """,
                (order_id, order_no, seat_id),
            )
            row = cursor.fetchone()

            cursor.execute(
                """
                SELECT COUNT(*) AS active_order_count
                FROM order_items oi
                JOIN orders o ON oi.order_id = o.order_id
                WHERE oi.seat_id = %s AND o.status IN ('pending', 'paid')
                """,
                (seat_id,),
            )
            active_order_count = cursor.fetchone()["active_order_count"]

    assert row is not None
    assert row["order_status"] == "pending"
    assert row["item_count"] == 1
    assert row["seat_status"] == "locked"
    assert row["lock_order_id"] == order_id
    assert active_order_count == 1


def cleanup_order(order_no):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SET @cancel_result = NULL")
            cursor.execute(
                "CALL sp_cancel_order(%s, '并发测试清理', @cancel_result)",
                (order_no,),
            )
            cursor.execute("SELECT @cancel_result AS result_code")
            row = cursor.fetchone()
            cursor.execute(
                "DELETE FROM audit_logs WHERE description LIKE CONCAT('%%', %s, '%%')",
                (order_no,),
            )
            cursor.execute("DELETE FROM orders WHERE order_no = %s", (order_no,))
    assert row["result_code"] == 1


def assert_seat_released(seat_id):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT status, lock_order_id
                FROM seats
                WHERE seat_id = %s
                """,
                (seat_id,),
            )
            row = cursor.fetchone()
    assert row["status"] == "available"
    assert row["lock_order_id"] is None
