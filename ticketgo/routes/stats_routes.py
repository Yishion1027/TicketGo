from functools import wraps

from flask import Blueprint, jsonify, request, session

from ticketgo.services.stats_service import (
    get_heatmap_stats,
    get_sales_stats,
    parse_date_filters,
)


stats_bp = Blueprint("stats", __name__, url_prefix="/api/admin/stats")


def organizer_api_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("role") != "organizer":
            return jsonify({"status": "error", "message": "请先使用主办方账号登录"}), 401
        return view(*args, **kwargs)

    return wrapped


@stats_bp.get("/sales")
@organizer_api_required
def sales():
    try:
        start_date, end_date = _read_date_filters()
    except ValueError as exc:
        return jsonify({"status": "error", "message": str(exc)}), 400
    return jsonify({"status": "ok", "data": get_sales_stats(start_date, end_date)})


@stats_bp.get("/heatmap")
@organizer_api_required
def heatmap():
    try:
        start_date, end_date = _read_date_filters()
    except ValueError as exc:
        return jsonify({"status": "error", "message": str(exc)}), 400
    return jsonify({"status": "ok", "data": get_heatmap_stats(start_date, end_date)})


def _read_date_filters():
    return parse_date_filters(
        request.args.get("start_date"),
        request.args.get("end_date"),
    )
