DROP DATABASE IF EXISTS ticketgo;
CREATE DATABASE ticketgo
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE ticketgo;

CREATE TABLE users (
    user_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    uid_code CHAR(10) NOT NULL UNIQUE,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    phone VARCHAR(20),
    real_name VARCHAR(50),
    id_card VARCHAR(18),
    balance DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    status ENUM('active', 'inactive', 'banned') NOT NULL DEFAULT 'active',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_users_phone (phone),
    INDEX idx_users_uid_code (uid_code),
    INDEX idx_users_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE organizers (
    organizer_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    company_name VARCHAR(100) NOT NULL,
    contact_person VARCHAR(50),
    contact_phone VARCHAR(20),
    business_license VARCHAR(100),
    status ENUM('pending', 'approved', 'rejected') NOT NULL DEFAULT 'pending',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_organizers_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE venues (
    venue_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    venue_name VARCHAR(100) NOT NULL,
    address VARCHAR(255) NOT NULL,
    city VARCHAR(50),
    capacity INT NOT NULL DEFAULT 0,
    description TEXT,
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_venues_city (city)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE seat_templates (
    template_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    venue_id BIGINT NOT NULL,
    zone_name VARCHAR(50) NOT NULL,
    row_count INT NOT NULL,
    col_count INT NOT NULL,
    base_price DECIMAL(10, 2) NOT NULL,
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_seat_templates_venue
        FOREIGN KEY (venue_id) REFERENCES venues(venue_id)
        ON DELETE CASCADE,
    UNIQUE KEY uk_seat_templates_zone (venue_id, zone_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE events (
    event_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    organizer_id BIGINT NOT NULL,
    venue_id BIGINT NOT NULL,
    event_name VARCHAR(100) NOT NULL,
    event_type ENUM('concert', 'drama', 'music', 'sports', 'other') NOT NULL,
    description TEXT,
    poster_url VARCHAR(255),
    status ENUM('draft', 'published', 'ended', 'cancelled') NOT NULL DEFAULT 'draft',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_events_organizer
        FOREIGN KEY (organizer_id) REFERENCES organizers(organizer_id),
    CONSTRAINT fk_events_venue
        FOREIGN KEY (venue_id) REFERENCES venues(venue_id),
    INDEX idx_events_type (event_type),
    INDEX idx_events_status (status),
    INDEX idx_events_organizer (organizer_id),
    INDEX idx_events_venue (venue_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE event_sessions (
    session_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    event_id BIGINT NOT NULL,
    session_time DATETIME NOT NULL,
    door_open_time DATETIME,
    sale_start_time DATETIME,
    sale_end_time DATETIME,
    total_seats INT NOT NULL DEFAULT 0,
    available_seats INT NOT NULL DEFAULT 0,
    status ENUM('not_started', 'selling', 'ended', 'cancelled') NOT NULL DEFAULT 'not_started',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_event_sessions_event
        FOREIGN KEY (event_id) REFERENCES events(event_id)
        ON DELETE CASCADE,
    INDEX idx_event_sessions_time (session_time),
    INDEX idx_event_sessions_status (status),
    INDEX idx_event_sessions_event (event_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE seat_zones (
    zone_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    session_id BIGINT NOT NULL,
    zone_name VARCHAR(50) NOT NULL,
    base_price DECIMAL(10, 2) NOT NULL,
    row_count INT NOT NULL,
    col_count INT NOT NULL,
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_seat_zones_session
        FOREIGN KEY (session_id) REFERENCES event_sessions(session_id)
        ON DELETE CASCADE,
    UNIQUE KEY uk_seat_zones_name (session_id, zone_name),
    INDEX idx_seat_zones_session (session_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE seats (
    seat_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    session_id BIGINT NOT NULL,
    zone_id BIGINT NOT NULL,
    seat_row INT NOT NULL,
    seat_col INT NOT NULL,
    seat_label VARCHAR(20),
    price DECIMAL(10, 2) NOT NULL,
    status ENUM('available', 'locked', 'sold', 'unavailable') NOT NULL DEFAULT 'available',
    lock_time DATETIME,
    lock_order_id BIGINT,
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_seats_session
        FOREIGN KEY (session_id) REFERENCES event_sessions(session_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_seats_zone
        FOREIGN KEY (zone_id) REFERENCES seat_zones(zone_id)
        ON DELETE CASCADE,
    UNIQUE KEY uk_seats_position (session_id, zone_id, seat_row, seat_col),
    INDEX idx_seats_status (session_id, status),
    INDEX idx_seats_zone (zone_id),
    INDEX idx_seats_lock_order (lock_order_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE orders (
    order_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    order_no VARCHAR(32) NOT NULL UNIQUE,
    user_id BIGINT NOT NULL,
    session_id BIGINT NOT NULL,
    total_amount DECIMAL(10, 2) NOT NULL,
    status ENUM('pending', 'paid', 'cancelled', 'refunded') NOT NULL DEFAULT 'pending',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    pay_time DATETIME,
    expire_time DATETIME,
    cancel_reason VARCHAR(255),
    CONSTRAINT fk_orders_user
        FOREIGN KEY (user_id) REFERENCES users(user_id),
    CONSTRAINT fk_orders_session
        FOREIGN KEY (session_id) REFERENCES event_sessions(session_id),
    INDEX idx_orders_user (user_id),
    INDEX idx_orders_session (session_id),
    INDEX idx_orders_status (status),
    INDEX idx_orders_expire (status, expire_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

ALTER TABLE seats
    ADD CONSTRAINT fk_seats_lock_order
    FOREIGN KEY (lock_order_id) REFERENCES orders(order_id)
    ON DELETE SET NULL;

CREATE TABLE order_items (
    item_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    order_id BIGINT NOT NULL,
    seat_id BIGINT NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_order_items_order
        FOREIGN KEY (order_id) REFERENCES orders(order_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_order_items_seat
        FOREIGN KEY (seat_id) REFERENCES seats(seat_id),
    UNIQUE KEY uk_order_items_seat (order_id, seat_id),
    INDEX idx_order_items_order (order_id),
    INDEX idx_order_items_seat (seat_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE payments (
    payment_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    order_id BIGINT NOT NULL,
    amount DECIMAL(10, 2) NOT NULL,
    payment_method ENUM('balance', 'wechat', 'alipay', 'card') NOT NULL DEFAULT 'balance',
    payment_time DATETIME,
    status ENUM('pending', 'success', 'failed', 'refunded') NOT NULL DEFAULT 'pending',
    transaction_no VARCHAR(64),
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_payments_order
        FOREIGN KEY (order_id) REFERENCES orders(order_id)
        ON DELETE CASCADE,
    INDEX idx_payments_order (order_id),
    INDEX idx_payments_status (status),
    INDEX idx_payments_transaction (transaction_no)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE audit_logs (
    log_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT,
    organizer_id BIGINT,
    action VARCHAR(50) NOT NULL,
    description VARCHAR(500),
    ip_address VARCHAR(45),
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_audit_logs_user
        FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE SET NULL,
    CONSTRAINT fk_audit_logs_organizer
        FOREIGN KEY (organizer_id) REFERENCES organizers(organizer_id)
        ON DELETE SET NULL,
    INDEX idx_audit_logs_user (user_id),
    INDEX idx_audit_logs_organizer (organizer_id),
    INDEX idx_audit_logs_action (action),
    INDEX idx_audit_logs_time (create_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
