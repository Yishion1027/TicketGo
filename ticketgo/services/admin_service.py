from datetime import datetime, timedelta

from ticketgo.extensions import db
from ticketgo.models import Event, EventSession, Order, Organizer, Seat, SeatTemplate
from ticketgo.models import SeatZone, Venue


EVENT_TYPES = {
    "concert": "演唱会",
    "drama": "话剧",
    "music": "音乐会",
    "sports": "体育赛事",
    "other": "其他",
}

EVENT_STATUS_LABELS = {
    "draft": "Draft",
    "published": "Published",
    "ended": "Ended",
    "cancelled": "Cancelled",
}


def get_admin_form_options():
    return {
        "organizers": Organizer.query.filter_by(status="approved")
        .order_by(Organizer.organizer_id)
        .all(),
        "venues": Venue.query.order_by(Venue.venue_id).all(),
        "event_types": EVENT_TYPES,
        "event_status_labels": EVENT_STATUS_LABELS,
    }


def list_admin_events():
    return (
        Event.query.order_by(Event.create_time.desc(), Event.event_id.desc())
        .all()
    )


def list_admin_orders():
    return list_filtered_admin_orders({})


def list_filtered_admin_orders(filters):
    query = Order.query.join(Order.session).join(EventSession.event)

    event_id = _positive_int(filters.get("event_id"))
    status = (filters.get("status") or "").strip()
    amount_sort = (filters.get("amount_sort") or "").strip()

    if event_id:
        query = query.filter(Event.event_id == event_id)

    if status in {"pending", "paid", "cancelled", "refunded"}:
        query = query.filter(Order.status == status)

    if amount_sort == "amount_asc":
        query = query.order_by(Order.total_amount.asc(), Order.create_time.desc())
    elif amount_sort == "amount_desc":
        query = query.order_by(Order.total_amount.desc(), Order.create_time.desc())
    else:
        query = query.order_by(Order.create_time.desc(), Order.order_id.desc())

    return query.all()


def get_order_filter_options():
    return {
        "events": Event.query.order_by(Event.event_id).all(),
        "statuses": {
            "pending": "Pending",
            "paid": "Paid",
            "cancelled": "Cancelled",
            "refunded": "Refunded",
        },
        "amount_sorts": {
            "": "默认排序",
            "amount_desc": "金额从高到低",
            "amount_asc": "金额从低到高",
        },
    }


def get_editable_event(event_id):
    event = db.session.get(Event, event_id)
    if event is None:
        raise ValueError("演出不存在")
    if event.status != "draft":
        raise ValueError("只有 Draft 状态的演出可以编辑")
    return event


def create_event_with_session(form):
    organizer_id = _positive_int(form.get("organizer_id"))
    venue_id = _positive_int(form.get("venue_id"))
    event_name = (form.get("event_name") or "").strip()
    event_type = (form.get("event_type") or "").strip()
    description = (form.get("description") or "").strip()
    poster_url = (form.get("poster_url") or "").strip()
    status = (form.get("status") or "published").strip()
    session_time = _parse_datetime(form.get("session_time"))

    if organizer_id is None:
        raise ValueError("请选择主办方")
    if venue_id is None:
        raise ValueError("请选择场馆")
    if not event_name:
        raise ValueError("演出名称不能为空")
    if event_type not in EVENT_TYPES:
        raise ValueError("演出类型非法")
    if status not in {"draft", "published"}:
        raise ValueError("演出状态非法")
    if session_time is None:
        raise ValueError("场次时间不能为空")

    organizer = Organizer.query.filter_by(
        organizer_id=organizer_id, status="approved"
    ).first()
    venue = db.session.get(Venue, venue_id)
    if organizer is None:
        raise ValueError("主办方不存在或未审核")
    if venue is None:
        raise ValueError("场馆不存在")

    now = datetime.now()
    event = Event(
        organizer_id=organizer_id,
        venue_id=venue_id,
        event_name=event_name,
        event_type=event_type,
        description=description,
        poster_url=poster_url or "/static/images/default-event.jpg",
        status=status,
        create_time=now,
        update_time=now,
    )
    db.session.add(event)
    db.session.flush()

    session = EventSession(
        event_id=event.event_id,
        session_time=session_time,
        door_open_time=session_time - timedelta(hours=1),
        sale_start_time=datetime.now(),
        sale_end_time=session_time - timedelta(minutes=30),
        status="selling" if status == "published" else "not_started",
        create_time=now,
        update_time=now,
    )
    db.session.add(session)
    db.session.flush()

    templates = SeatTemplate.query.filter_by(venue_id=venue_id).order_by(
        SeatTemplate.template_id
    ).all()
    if not templates:
        templates = [
            SeatTemplate(
                venue_id=venue_id,
                zone_name="标准区",
                row_count=5,
                col_count=8,
                base_price=199,
            )
        ]

    total_seats = 0
    for template in templates:
        zone = SeatZone(
            session_id=session.session_id,
            zone_name=template.zone_name,
            base_price=template.base_price,
            row_count=template.row_count,
            col_count=template.col_count,
            create_time=now,
        )
        db.session.add(zone)
        db.session.flush()

        for row in range(1, template.row_count + 1):
            for col in range(1, template.col_count + 1):
                db.session.add(
                    Seat(
                        session_id=session.session_id,
                        zone_id=zone.zone_id,
                        seat_row=row,
                        seat_col=col,
                        seat_label=f"{chr(64 + row)}排{col}座",
                        price=template.base_price,
                        status="available",
                        create_time=now,
                        update_time=now,
                    )
                )
                total_seats += 1

    session.total_seats = total_seats
    session.available_seats = total_seats
    db.session.commit()
    return event


def update_draft_event(event_id, form, action):
    event = get_editable_event(event_id)
    event_name = (form.get("event_name") or "").strip()
    event_type = (form.get("event_type") or "").strip()
    description = (form.get("description") or "").strip()
    poster_url = (form.get("poster_url") or "").strip()
    session_time = _parse_datetime(form.get("session_time"))

    if not event_name:
        raise ValueError("演出名称不能为空")
    if event_type not in EVENT_TYPES:
        raise ValueError("演出类型非法")
    if session_time is None:
        raise ValueError("场次时间不能为空")
    if action not in {"save", "publish"}:
        raise ValueError("操作非法")

    now = datetime.now()
    event.event_name = event_name
    event.event_type = event_type
    event.description = description
    event.poster_url = poster_url or "/static/images/default-event.jpg"
    event.update_time = now

    primary_session = _get_primary_session(event)
    primary_session.session_time = session_time
    primary_session.door_open_time = session_time - timedelta(hours=1)
    primary_session.sale_end_time = session_time - timedelta(minutes=30)
    primary_session.update_time = now

    if action == "publish":
        event.status = "published"
        primary_session.status = "selling"
        primary_session.sale_start_time = now
    else:
        event.status = "draft"
        primary_session.status = "not_started"

    db.session.commit()
    return event


def get_event_form_context(event=None):
    context = get_admin_form_options()
    context["event"] = event
    context["primary_session"] = _get_primary_session(event) if event else None
    return context


def format_datetime_local(value):
    if value is None:
        return ""
    return value.strftime("%Y-%m-%dT%H:%M")


def _get_primary_session(event):
    if event is None:
        return None
    return sorted(event.sessions, key=lambda item: item.session_time)[0]


def _positive_int(value):
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return None
    if parsed <= 0:
        return None
    return parsed


def _parse_datetime(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None
