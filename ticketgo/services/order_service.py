import json

from sqlalchemy import text
from sqlalchemy.orm import joinedload

from ticketgo.extensions import db
from ticketgo.models import EventSession, Order, OrderItem, Payment, Seat


class OrderServiceError(Exception):
    def __init__(self, message, status_code=400, result_code=None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.result_code = result_code


def create_order(user_id, session_id, seat_ids):
    user_id = _to_positive_int(user_id)
    session_id = _to_positive_int(session_id)
    normalized_seat_ids = _normalize_seat_ids(seat_ids)

    if user_id is None:
        raise OrderServiceError("用户ID不能为空或非法", 400, -2)
    if session_id is None:
        raise OrderServiceError("场次ID不能为空或非法", 400, -2)

    seat_ids_json = json.dumps(normalized_seat_ids)

    try:
        db.session.execute(
            text(
                """
                CALL sp_book_seats(
                    :user_id,
                    :session_id,
                    :seat_ids,
                    @book_result,
                    @book_order_no,
                    @book_order_id
                )
                """
            ),
            {
                "user_id": user_id,
                "session_id": session_id,
                "seat_ids": seat_ids_json,
            },
        )
        result_row = db.session.execute(
            text(
                """
                SELECT
                    @book_result AS result_code,
                    @book_order_no AS order_no,
                    @book_order_id AS order_id
                """
            )
        ).mappings().one()
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    result_code = result_row["result_code"]
    order_id = result_row["order_id"]

    if result_code != 1:
        raise _map_booking_result(result_code)

    order = (
        Order.query.options(
            joinedload(Order.items).joinedload(OrderItem.seat).joinedload(Seat.zone),
            joinedload(Order.session),
        )
        .filter(Order.order_id == order_id)
        .one()
    )
    return _serialize_order(order)


def pay_order(order_no):
    order_no = _normalize_order_no(order_no)

    try:
        db.session.execute(
            text("CALL sp_pay_order(:order_no, @pay_result)"),
            {"order_no": order_no},
        )
        result_row = db.session.execute(
            text("SELECT @pay_result AS result_code")
        ).mappings().one()
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    result_code = result_row["result_code"]
    if result_code != 1:
        raise _map_pay_result(order_no, result_code)

    return get_order_by_no(order_no)


def cancel_order(order_no, reason=None):
    order_no = _normalize_order_no(order_no)
    reason = reason or "用户取消订单"

    try:
        db.session.execute(
            text("CALL sp_cancel_order(:order_no, :reason, @cancel_result)"),
            {"order_no": order_no, "reason": reason},
        )
        result_row = db.session.execute(
            text("SELECT @cancel_result AS result_code")
        ).mappings().one()
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    result_code = result_row["result_code"]
    if result_code != 1:
        raise _map_cancel_result(order_no, result_code)

    return get_order_by_no(order_no)


def list_user_orders(user_id):
    user_id = _to_positive_int(user_id)
    if user_id is None:
        raise OrderServiceError("用户ID不能为空或非法", 400, -2)

    orders = (
        _order_query()
        .filter(Order.user_id == user_id)
        .order_by(Order.create_time.desc(), Order.order_id.desc())
        .all()
    )
    return [_serialize_order(order) for order in orders]


def get_order_by_no(order_no):
    order = _order_query().filter(Order.order_no == order_no).first()
    if order is None:
        raise OrderServiceError("订单不存在", 404, 0)
    return _serialize_order(order)


def _normalize_seat_ids(seat_ids):
    if not isinstance(seat_ids, list) or not seat_ids:
        raise OrderServiceError("seat_ids 必须是非空数组", 400, -2)

    normalized = []
    for seat_id in seat_ids:
        value = _to_positive_int(seat_id)
        if value is None:
            raise OrderServiceError("seat_ids 中包含非法座位ID", 400, -2)
        normalized.append(value)

    if len(set(normalized)) != len(normalized):
        raise OrderServiceError("seat_ids 中不能包含重复座位", 400, -2)

    return normalized


def _to_positive_int(value):
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return None
    if parsed <= 0:
        return None
    return parsed


def _map_booking_result(result_code):
    if result_code == 0:
        return OrderServiceError("座位不存在或已被锁定/售出", 409, result_code)
    if result_code == -2:
        return OrderServiceError("下单参数非法", 400, result_code)
    if result_code == -3:
        return OrderServiceError("用户不可用，或场次未开放售票", 422, result_code)
    return OrderServiceError("下单失败，请稍后重试", 500, result_code)


def _map_pay_result(order_no, result_code):
    if result_code == -2:
        return OrderServiceError("订单号不能为空", 400, result_code)
    if result_code == -3:
        return OrderServiceError("订单已超时，无法支付", 410, result_code)
    if result_code == 0:
        existing_order = Order.query.filter(Order.order_no == order_no).first()
        if existing_order is None:
            return OrderServiceError("订单不存在", 404, result_code)
        return OrderServiceError("当前订单状态不允许支付", 409, result_code)
    return OrderServiceError("支付失败，请稍后重试", 500, result_code)


def _map_cancel_result(order_no, result_code):
    if result_code == -2:
        return OrderServiceError("订单号不能为空", 400, result_code)
    if result_code == 0:
        existing_order = Order.query.filter(Order.order_no == order_no).first()
        if existing_order is None:
            return OrderServiceError("订单不存在", 404, result_code)
        return OrderServiceError("当前订单状态不允许取消", 409, result_code)
    return OrderServiceError("取消订单失败，请稍后重试", 500, result_code)


def _normalize_order_no(order_no):
    if not isinstance(order_no, str) or not order_no.strip():
        raise OrderServiceError("订单号不能为空", 400, -2)
    return order_no.strip()


def _order_query():
    return Order.query.options(
        joinedload(Order.items).joinedload(OrderItem.seat).joinedload(Seat.zone),
        joinedload(Order.session).joinedload(EventSession.event),
        joinedload(Order.payments),
    )


def _format_datetime(value):
    if value is None:
        return None
    return value.strftime("%Y-%m-%d %H:%M:%S")


def _format_money(value):
    if value is None:
        return None
    return float(value)


def _serialize_order(order):
    return {
        "order_id": order.order_id,
        "order_no": order.order_no,
        "user_id": order.user_id,
        "session_id": order.session_id,
        "total_amount": _format_money(order.total_amount),
        "status": order.status,
        "create_time": _format_datetime(order.create_time),
        "pay_time": _format_datetime(order.pay_time),
        "expire_time": _format_datetime(order.expire_time),
        "cancel_reason": order.cancel_reason,
        "event": {
            "event_id": order.session.event.event_id,
            "event_name": order.session.event.event_name,
            "session_time": _format_datetime(order.session.session_time),
        },
        "items": [
            {
                "item_id": item.item_id,
                "seat_id": item.seat_id,
                "seat_label": item.seat.seat_label,
                "zone_name": item.seat.zone.zone_name,
                "price": _format_money(item.price),
            }
            for item in sorted(order.items, key=lambda item: item.item_id)
        ],
        "payments": [
            {
                "payment_id": payment.payment_id,
                "amount": _format_money(payment.amount),
                "payment_method": payment.payment_method,
                "payment_time": _format_datetime(payment.payment_time),
                "status": payment.status,
                "transaction_no": payment.transaction_no,
            }
            for payment in sorted(order.payments, key=lambda item: item.payment_id)
        ],
    }
