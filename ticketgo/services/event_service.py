from sqlalchemy import asc, func, or_
from sqlalchemy.orm import joinedload

from ticketgo.extensions import db
from ticketgo.models import Event, EventSession, Seat, SeatZone


def _format_datetime(value):
    if value is None:
        return None
    return value.strftime("%Y-%m-%d %H:%M:%S")


def _format_money(value):
    if value is None:
        return None
    return float(value)


def list_events(event_type=None, keyword=None, page=1, per_page=10):
    query = (
        Event.query.options(joinedload(Event.venue))
        .filter(Event.status == "published")
        .order_by(Event.create_time.desc(), Event.event_id.desc())
    )

    if event_type:
        query = query.filter(Event.event_type == event_type)

    if keyword:
        like_keyword = f"%{keyword}%"
        query = query.filter(
            or_(
                Event.event_name.like(like_keyword),
                Event.description.like(like_keyword),
            )
        )

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    events = [_serialize_event_summary(event) for event in pagination.items]

    return {
        "items": events,
        "pagination": {
            "page": pagination.page,
            "per_page": pagination.per_page,
            "total": pagination.total,
            "pages": pagination.pages,
        },
    }


def get_event_detail(event_id):
    event = (
        Event.query.options(
            joinedload(Event.venue),
            joinedload(Event.organizer),
            joinedload(Event.sessions),
        )
        .filter(Event.event_id == event_id)
        .filter(Event.status == "published")
        .first()
    )
    if event is None:
        return None

    sessions = sorted(event.sessions, key=lambda item: item.session_time)
    return {
        "event_id": event.event_id,
        "event_name": event.event_name,
        "event_type": event.event_type,
        "description": event.description,
        "poster_url": event.poster_url,
        "status": event.status,
        "venue": {
            "venue_id": event.venue.venue_id,
            "venue_name": event.venue.venue_name,
            "address": event.venue.address,
            "city": event.venue.city,
        },
        "organizer": {
            "organizer_id": event.organizer.organizer_id,
            "company_name": event.organizer.company_name,
        },
        "sessions": [_serialize_session(session) for session in sessions],
    }


def get_session_seats(session_id):
    session = (
        EventSession.query.join(Event, EventSession.event_id == Event.event_id)
        .filter(EventSession.session_id == session_id)
        .filter(Event.status == "published")
        .first()
    )
    if session is None:
        return None

    zones = (
        SeatZone.query.filter_by(session_id=session_id)
        .order_by(asc(SeatZone.zone_id))
        .all()
    )
    seats = (
        Seat.query.filter_by(session_id=session_id)
        .order_by(asc(Seat.zone_id), asc(Seat.seat_row), asc(Seat.seat_col))
        .all()
    )

    seats_by_zone = {}
    for seat in seats:
        seats_by_zone.setdefault(seat.zone_id, []).append(
            {
                "seat_id": seat.seat_id,
                "seat_row": seat.seat_row,
                "seat_col": seat.seat_col,
                "seat_label": seat.seat_label,
                "price": _format_money(seat.price),
                "status": seat.status,
            }
        )

    return {
        "session": _serialize_session(session),
        "zones": [
            {
                "zone_id": zone.zone_id,
                "zone_name": zone.zone_name,
                "base_price": _format_money(zone.base_price),
                "row_count": zone.row_count,
                "col_count": zone.col_count,
                "seats": seats_by_zone.get(zone.zone_id, []),
            }
            for zone in zones
        ],
    }


def _serialize_event_summary(event):
    min_price = (
        db.session.query(func.min(Seat.price))
        .join(EventSession, Seat.session_id == EventSession.session_id)
        .filter(EventSession.event_id == event.event_id)
        .scalar()
    )
    first_session = (
        EventSession.query.filter_by(event_id=event.event_id)
        .order_by(EventSession.session_time.asc())
        .first()
    )

    return {
        "event_id": event.event_id,
        "event_name": event.event_name,
        "event_type": event.event_type,
        "description": event.description,
        "poster_url": event.poster_url,
        "status": event.status,
        "venue": {
            "venue_id": event.venue.venue_id,
            "venue_name": event.venue.venue_name,
            "city": event.venue.city,
        },
        "min_price": _format_money(min_price),
        "first_session_time": _format_datetime(
            first_session.session_time if first_session else None
        ),
    }


def _serialize_session(session):
    return {
        "session_id": session.session_id,
        "event_id": session.event_id,
        "session_time": _format_datetime(session.session_time),
        "door_open_time": _format_datetime(session.door_open_time),
        "sale_start_time": _format_datetime(session.sale_start_time),
        "sale_end_time": _format_datetime(session.sale_end_time),
        "total_seats": session.total_seats,
        "available_seats": session.available_seats,
        "status": session.status,
    }
