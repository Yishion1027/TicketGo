from ticketgo.extensions import db


class SeatZone(db.Model):
    __tablename__ = "seat_zones"

    zone_id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    session_id = db.Column(
        db.BigInteger, db.ForeignKey("event_sessions.session_id"), nullable=False
    )
    zone_name = db.Column(db.String(50), nullable=False)
    base_price = db.Column(db.Numeric(10, 2), nullable=False)
    row_count = db.Column(db.Integer, nullable=False)
    col_count = db.Column(db.Integer, nullable=False)
    create_time = db.Column(db.DateTime)

    session = db.relationship("EventSession", back_populates="seat_zones")
    seats = db.relationship(
        "Seat", back_populates="zone", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<SeatZone {self.zone_name}>"


class Seat(db.Model):
    __tablename__ = "seats"

    seat_id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    session_id = db.Column(
        db.BigInteger, db.ForeignKey("event_sessions.session_id"), nullable=False
    )
    zone_id = db.Column(db.BigInteger, db.ForeignKey("seat_zones.zone_id"), nullable=False)
    seat_row = db.Column(db.Integer, nullable=False)
    seat_col = db.Column(db.Integer, nullable=False)
    seat_label = db.Column(db.String(20))
    price = db.Column(db.Numeric(10, 2), nullable=False)
    status = db.Column(
        db.Enum("available", "locked", "sold", "unavailable"),
        nullable=False,
        default="available",
    )
    lock_time = db.Column(db.DateTime)
    lock_order_id = db.Column(db.BigInteger, db.ForeignKey("orders.order_id"))
    create_time = db.Column(db.DateTime)
    update_time = db.Column(db.DateTime)

    session = db.relationship("EventSession", back_populates="seats")
    zone = db.relationship("SeatZone", back_populates="seats")
    locked_order = db.relationship("Order", foreign_keys=[lock_order_id])
    order_items = db.relationship("OrderItem", back_populates="seat")
