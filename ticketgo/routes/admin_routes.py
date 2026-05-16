from functools import wraps

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from ticketgo.extensions import db
from ticketgo.services.admin_service import (
    EVENT_STATUS_LABELS,
    create_event_with_session,
    format_datetime_local,
    get_admin_form_options,
    get_editable_event,
    get_event_form_context,
    get_order_filter_options,
    list_admin_events,
    list_filtered_admin_orders,
    update_draft_event,
)


admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("role") != "organizer":
            flash("请先使用主办方账号登录")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped


@admin_bp.get("/login")
def login():
    return redirect(url_for("auth.login"))


@admin_bp.post("/login")
def do_login():
    return redirect(url_for("auth.do_login"), code=307)


@admin_bp.post("/logout")
def logout():
    return redirect(url_for("auth.logout"), code=307)


@admin_bp.get("/")
@admin_required
def dashboard():
    return redirect(url_for("admin.events"))


@admin_bp.get("/events")
@admin_required
def events():
    return render_template(
        "admin/events.html",
        events=list_admin_events(),
        event_status_labels=EVENT_STATUS_LABELS,
    )


@admin_bp.get("/events/new")
@admin_required
def new_event():
    return render_template(
        "admin/event_form.html",
        mode="create",
        form_action=url_for("admin.create_event"),
        **get_admin_form_options(),
    )


@admin_bp.post("/events/new")
@admin_required
def create_event():
    try:
        event = create_event_with_session(request.form)
    except ValueError as exc:
        db.session.rollback()
        flash(str(exc))
        return (
            render_template(
                "admin/event_form.html",
                mode="create",
                form_action=url_for("admin.create_event"),
                **get_admin_form_options(),
            ),
            400,
        )
    except Exception:
        db.session.rollback()
        raise

    flash(f"已创建演出：{event.event_name}")
    return redirect(url_for("admin.events"))


@admin_bp.get("/events/<int:event_id>/edit")
@admin_required
def edit_event(event_id):
    try:
        event = get_editable_event(event_id)
    except ValueError as exc:
        flash(str(exc))
        return redirect(url_for("admin.events"))

    return render_template(
        "admin/event_form.html",
        mode="edit",
        form_action=url_for("admin.update_event", event_id=event_id),
        format_datetime_local=format_datetime_local,
        **get_event_form_context(event),
    )


@admin_bp.post("/events/<int:event_id>/edit")
@admin_required
def update_event(event_id):
    try:
        event = update_draft_event(
            event_id,
            request.form,
            action=request.form.get("action", "save"),
        )
    except ValueError as exc:
        db.session.rollback()
        flash(str(exc))
        try:
            event = get_editable_event(event_id)
        except ValueError:
            return redirect(url_for("admin.events"))
        return (
            render_template(
                "admin/event_form.html",
                mode="edit",
                form_action=url_for("admin.update_event", event_id=event_id),
                format_datetime_local=format_datetime_local,
                **get_event_form_context(event),
            ),
            400,
        )
    except Exception:
        db.session.rollback()
        raise

    flash(f"已更新演出：{event.event_name}")
    return redirect(url_for("admin.events"))


@admin_bp.get("/orders")
@admin_required
def orders():
    next_amount_sort = (
        "amount_asc" if request.args.get("amount_sort") == "amount_desc" else "amount_desc"
    )
    filters = {
        "event_id": request.args.get("event_id", ""),
        "status": request.args.get("status", ""),
        "amount_sort": request.args.get("amount_sort", ""),
    }
    return render_template(
        "admin/orders.html",
        orders=list_filtered_admin_orders(filters),
        filters=filters,
        next_amount_sort=next_amount_sort,
        **get_order_filter_options(),
    )


@admin_bp.get("/stats")
@admin_required
def stats():
    return render_template("admin/stats.html")
