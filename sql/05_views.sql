USE ticketgo;

CREATE OR REPLACE VIEW v_event_sales_ranking AS
SELECT
    e.event_id,
    e.event_name,
    e.event_type,
    v.venue_name,
    COUNT(DISTINCT CASE WHEN o.status = 'paid' THEN o.order_id END) AS order_count,
    COUNT(CASE WHEN o.status = 'paid' THEN oi.item_id END) AS ticket_count,
    COALESCE(SUM(CASE WHEN o.status = 'paid' THEN oi.price ELSE 0 END), 0) AS total_sales,
    RANK() OVER (
        PARTITION BY e.event_type
        ORDER BY COALESCE(SUM(CASE WHEN o.status = 'paid' THEN oi.price ELSE 0 END), 0) DESC
    ) AS type_rank,
    RANK() OVER (
        ORDER BY COALESCE(SUM(CASE WHEN o.status = 'paid' THEN oi.price ELSE 0 END), 0) DESC
    ) AS overall_rank
FROM events e
JOIN venues v ON e.venue_id = v.venue_id
LEFT JOIN event_sessions es ON e.event_id = es.event_id
LEFT JOIN orders o ON es.session_id = o.session_id
LEFT JOIN order_items oi ON o.order_id = oi.order_id
GROUP BY e.event_id, e.event_name, e.event_type, v.venue_name;

CREATE OR REPLACE VIEW v_daily_sales_trend AS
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
    GROUP BY DATE(o.pay_time)
) AS daily;

CREATE OR REPLACE VIEW v_seat_heatmap AS
SELECT
    e.event_id,
    e.event_name,
    es.session_id,
    es.session_time,
    sz.zone_id,
    sz.zone_name,
    sz.base_price,
    COUNT(s.seat_id) AS total_seats,
    SUM(CASE WHEN s.status = 'available' THEN 1 ELSE 0 END) AS available_seats,
    SUM(CASE WHEN s.status = 'locked' THEN 1 ELSE 0 END) AS locked_seats,
    SUM(CASE WHEN s.status = 'sold' THEN 1 ELSE 0 END) AS sold_seats,
    ROUND(
        SUM(CASE WHEN s.status = 'sold' THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(s.seat_id), 0),
        2
    ) AS sell_rate
FROM events e
JOIN event_sessions es ON e.event_id = es.event_id
JOIN seat_zones sz ON es.session_id = sz.session_id
JOIN seats s ON sz.zone_id = s.zone_id
GROUP BY
    e.event_id,
    e.event_name,
    es.session_id,
    es.session_time,
    sz.zone_id,
    sz.zone_name,
    sz.base_price;
