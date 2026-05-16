from flask import Blueprint, abort, flash, redirect, render_template, session, url_for

from ticketgo.services.event_service import get_event_detail, get_session_seats


page_bp = Blueprint("pages", __name__)


@page_bp.get("/")
def index():
    return render_template("index.html")


@page_bp.get("/events/<int:event_id>")
def event_detail_page(event_id):
    event = get_event_detail(event_id)
    if event is None:
        abort(404)
    return render_template("event_detail.html", event=event)


@page_bp.get("/sessions/<int:session_id>/seats")
def seats_page(session_id):
    if session.get("role") != "user":
        flash("请先使用普通用户账号登录后购票")
        return redirect(url_for("auth.login"))
    seat_data = get_session_seats(session_id)
    if seat_data is None:
        abort(404)
    return render_template("seats.html", seat_data=seat_data)


@page_bp.get("/orders")
def orders_page():
    if session.get("role") != "user":
        flash("请先使用普通用户账号登录后查看订单")
        return redirect(url_for("auth.login"))
    return render_template("orders.html")
