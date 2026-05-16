from ticketgo.extensions import db


class Venue(db.Model):
    __tablename__ = "venues"

    venue_id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    venue_name = db.Column(db.String(100), nullable=False)
    address = db.Column(db.String(255), nullable=False)
    city = db.Column(db.String(50))
    capacity = db.Column(db.Integer, nullable=False, default=0)
    description = db.Column(db.Text)
    create_time = db.Column(db.DateTime)
    update_time = db.Column(db.DateTime)

    seat_templates = db.relationship(
        "SeatTemplate", back_populates="venue", cascade="all, delete-orphan"
    )
    events = db.relationship("Event", back_populates="venue")

    def __repr__(self):
        return f"<Venue {self.venue_name}>"


class SeatTemplate(db.Model):
    __tablename__ = "seat_templates"

    template_id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    venue_id = db.Column(
        db.BigInteger, db.ForeignKey("venues.venue_id"), nullable=False
    )
    zone_name = db.Column(db.String(50), nullable=False)
    row_count = db.Column(db.Integer, nullable=False)
    col_count = db.Column(db.Integer, nullable=False)
    base_price = db.Column(db.Numeric(10, 2), nullable=False)
    create_time = db.Column(db.DateTime)

    venue = db.relationship("Venue", back_populates="seat_templates")
