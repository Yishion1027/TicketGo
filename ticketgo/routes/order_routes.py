from flask import Blueprint, jsonify, request, session

from ticketgo.models import Order
from ticketgo.services.order_service import (
    OrderServiceError,
    cancel_order,
    create_order,
    list_user_orders,
    pay_order,
)


order_bp = Blueprint("orders", __name__, url_prefix="/api")


@order_bp.post("/orders")
def orders():
    if session.get("role") != "user":
        return jsonify({"status": "error", "message": "请先使用普通用户账号登录"}), 401

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"status": "error", "message": "请求体必须是 JSON 对象"}), 400

    try:
        order = create_order(
            user_id=session.get("account_id"),
            session_id=payload.get("session_id"),
            seat_ids=payload.get("seat_ids"),
        )
    except OrderServiceError as exc:
        return (
            jsonify(
                {
                    "status": "error",
                    "message": exc.message,
                    "result_code": exc.result_code,
                }
            ),
            exc.status_code,
        )

    return jsonify({"status": "ok", "data": order}), 201


@order_bp.get("/orders")
def user_orders():
    if session.get("role") != "user":
        return jsonify({"status": "error", "message": "请先使用普通用户账号登录"}), 401

    try:
        orders_data = list_user_orders(session.get("account_id"))
    except OrderServiceError as exc:
        return _error_response(exc)

    return jsonify({"status": "ok", "data": orders_data})


@order_bp.post("/orders/<order_no>/pay")
def pay(order_no):
    if session.get("role") != "user":
        return jsonify({"status": "error", "message": "请先使用普通用户账号登录"}), 401
    if not _can_user_operate_order(order_no):
        return jsonify({"status": "error", "message": "只能操作自己的订单"}), 403

    try:
        order = pay_order(order_no)
    except OrderServiceError as exc:
        return _error_response(exc)

    return jsonify({"status": "ok", "data": order})


@order_bp.post("/orders/<order_no>/cancel")
def cancel(order_no):
    if session.get("role") not in {"user", "organizer"}:
        return jsonify({"status": "error", "message": "请先登录"}), 401
    if session.get("role") == "user" and not _can_user_operate_order(order_no):
        return jsonify({"status": "error", "message": "只能操作自己的订单"}), 403

    payload = request.get_json(silent=True) or {}
    if not isinstance(payload, dict):
        return jsonify({"status": "error", "message": "请求体必须是 JSON 对象"}), 400

    try:
        order = cancel_order(order_no, reason=payload.get("reason"))
    except OrderServiceError as exc:
        return _error_response(exc)

    return jsonify({"status": "ok", "data": order})


def _error_response(exc):
    return (
        jsonify(
            {
                "status": "error",
                "message": exc.message,
                "result_code": exc.result_code,
            }
        ),
        exc.status_code,
    )


def _can_user_operate_order(order_no):
    return (
        Order.query.filter_by(order_no=order_no, user_id=session.get("account_id")).first()
        is not None
    )
