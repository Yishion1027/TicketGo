from datetime import date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import text

from ticketgo.extensions import db


def get_sales_stats(start_date=None, end_date=None):
    pay_filter, params = _build_pay_time_filter(start_date, end_date, "o")
    summary = db.session.execute(
        text(
            f"""
            SELECT
                COUNT(DISTINCT o.order_id) AS paid_order_count,
                COUNT(oi.item_id) AS ticket_count,
                COALESCE(SUM(oi.price), 0) AS total_sales,
                COALESCE(
                    SUM(oi.price) / NULLIF(COUNT(DISTINCT o.order_id), 0),
                    0
                ) AS avg_order_amount
            FROM orders o
            LEFT JOIN order_items oi ON o.order_id = oi.order_id
            WHERE o.status = 'paid'
                {pay_filter}
            """
        ),
        params,
    ).mappings().one()

    ranking = db.session.execute(
        text(
            f"""
            SELECT
                ranked.event_id,
                ranked.event_name,
                ranked.event_type,
                ranked.venue_name,
                ranked.order_count,
                ranked.ticket_count,
                ranked.total_sales,
                ranked.type_rank,
                ranked.overall_rank
            FROM (
                SELECT
                    e.event_id,
                    e.event_name,
                    e.event_type,
                    v.venue_name,
                    COUNT(DISTINCT o.order_id) AS order_count,
                    COUNT(oi.item_id) AS ticket_count,
                    COALESCE(SUM(oi.price), 0) AS total_sales,
                    RANK() OVER (
                        PARTITION BY e.event_type
                        ORDER BY COALESCE(SUM(oi.price), 0) DESC
                    ) AS type_rank,
                    RANK() OVER (
                        ORDER BY COALESCE(SUM(oi.price), 0) DESC
                    ) AS overall_rank
                FROM events e
                JOIN venues v ON e.venue_id = v.venue_id
                LEFT JOIN event_sessions es ON e.event_id = es.event_id
                LEFT JOIN orders o ON es.session_id = o.session_id
                    AND o.status = 'paid'
                    {pay_filter}
                LEFT JOIN order_items oi ON o.order_id = oi.order_id
                GROUP BY e.event_id, e.event_name, e.event_type, v.venue_name
            ) ranked
            ORDER BY ranked.total_sales DESC, ranked.ticket_count DESC, ranked.event_id ASC
            LIMIT 10
            """
        ),
        params,
    ).mappings().all()

    daily_trend = db.session.execute(
        text(
            f"""
            SELECT
                daily.sale_date,
                daily.order_count,
                daily.ticket_count,
                daily.daily_sales,
                daily.avg_order_amount,
                SUM(daily.daily_sales) OVER (ORDER BY daily.sale_date) AS cumulative_sales
            FROM (
                SELECT
                    DATE(o.pay_time) AS sale_date,
                    COUNT(DISTINCT o.order_id) AS order_count,
                    COUNT(oi.item_id) AS ticket_count,
                    COALESCE(SUM(oi.price), 0) AS daily_sales,
                    COALESCE(
                        SUM(oi.price) / NULLIF(COUNT(DISTINCT o.order_id), 0),
                        0
                    ) AS avg_order_amount
                FROM orders o
                JOIN order_items oi ON o.order_id = oi.order_id
                WHERE o.status = 'paid' AND o.pay_time IS NOT NULL
                    {pay_filter}
                GROUP BY DATE(o.pay_time)
            ) daily
            ORDER BY daily.sale_date ASC
            """
        ),
        params,
    ).mappings().all()

    return {
        "filters": _format_filters(start_date, end_date),
        "summary": _convert_row(summary),
        "ranking": [_convert_row(row) for row in ranking],
        "daily_trend": [_convert_row(row) for row in daily_trend],
    }


def get_heatmap_stats(start_date=None, end_date=None):
    pay_filter, params = _build_pay_time_filter(start_date, end_date, "o")
    rows = db.session.execute(
        text(
            f"""
            SELECT
                e.event_id,
                e.event_name,
                es.session_id,
                es.session_time,
                sz.zone_id,
                sz.zone_name,
                sz.base_price,
                COUNT(DISTINCT s.seat_id) AS total_seats,
                SUM(CASE WHEN s.status = 'available' THEN 1 ELSE 0 END) AS available_seats,
                SUM(CASE WHEN s.status = 'locked' THEN 1 ELSE 0 END) AS locked_seats,
                COUNT(DISTINCT CASE WHEN o.order_id IS NOT NULL THEN s.seat_id END) AS sold_seats,
                ROUND(
                    COUNT(DISTINCT CASE WHEN o.order_id IS NOT NULL THEN s.seat_id END)
                    * 100.0 / NULLIF(COUNT(DISTINCT s.seat_id), 0),
                    2
                ) AS sell_rate
            FROM events e
            JOIN event_sessions es ON e.event_id = es.event_id
            JOIN seat_zones sz ON es.session_id = sz.session_id
            JOIN seats s ON sz.zone_id = s.zone_id
            LEFT JOIN order_items oi ON s.seat_id = oi.seat_id
            LEFT JOIN orders o ON oi.order_id = o.order_id
                AND o.status = 'paid'
                {pay_filter}
            GROUP BY
                e.event_id,
                e.event_name,
                es.session_id,
                es.session_time,
                sz.zone_id,
                sz.zone_name,
                sz.base_price
            ORDER BY e.event_id ASC, es.session_time ASC, sz.zone_id ASC
            """
        ),
        params,
    ).mappings().all()
    return [_convert_row(row) for row in rows]


def parse_date_filters(start_date_text=None, end_date_text=None):
    start_date = _parse_date(start_date_text)
    end_date = _parse_date(end_date_text)
    if start_date and end_date and start_date > end_date:
        raise ValueError("开始日期不能晚于结束日期")
    return start_date, end_date


def _convert_row(row):
    converted = {}
    for key, value in dict(row).items():
        if isinstance(value, Decimal):
            converted[key] = float(value)
        elif isinstance(value, datetime):
            converted[key] = value.strftime("%Y-%m-%d %H:%M:%S")
        elif isinstance(value, date):
            converted[key] = value.strftime("%Y-%m-%d")
        else:
            converted[key] = value
    return converted


def _parse_date(value):
    if not value:
        return None
    return datetime.strptime(value, "%Y-%m-%d").date()


def _build_pay_time_filter(start_date, end_date, table_alias):
    filters = []
    params = {}
    if start_date:
        filters.append(f"AND {table_alias}.pay_time >= :start_at")
        params["start_at"] = datetime.combine(start_date, datetime.min.time())
    if end_date:
        filters.append(f"AND {table_alias}.pay_time < :end_before")
        params["end_before"] = datetime.combine(
            end_date + timedelta(days=1), datetime.min.time()
        )
    return "\n                ".join(filters), params


def _format_filters(start_date, end_date):
    return {
        "start_date": start_date.strftime("%Y-%m-%d") if start_date else None,
        "end_date": end_date.strftime("%Y-%m-%d") if end_date else None,
    }
