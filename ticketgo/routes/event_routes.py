from flask import Blueprint, jsonify, request

from ticketgo.services.event_service import (
    get_event_detail,
    get_session_seats,
    list_events,
)


event_bp = Blueprint("events", __name__, url_prefix="/api")


@event_bp.get("/events")
def events():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 10, type=int)
    event_type = request.args.get("type")
    keyword = request.args.get("keyword")

    page = max(page, 1)
    per_page = min(max(per_page, 1), 50)

    return jsonify(
        {
            "status": "ok",
            "data": list_events(
                event_type=event_type,
                keyword=keyword,
                page=page,
                per_page=per_page,
            ),
        }
    )


@event_bp.get("/events/<int:event_id>")
def event_detail(event_id):
    data = get_event_detail(event_id)
    if data is None:
        return jsonify({"status": "error", "message": "演出不存在"}), 404

    return jsonify({"status": "ok", "data": data})


@event_bp.get("/sessions/<int:session_id>/seats")
def session_seats(session_id):
    data = get_session_seats(session_id)
    if data is None:
        return jsonify({"status": "error", "message": "场次不存在"}), 404

    return jsonify({"status": "ok", "data": data})
