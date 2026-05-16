from ticketgo.extensions import db


class Event(db.Model):
    __tablename__ = "events"

    event_id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    organizer_id = db.Column(
        db.BigInteger, db.ForeignKey("organizers.organizer_id"), nullable=False
    )
    venue_id = db.Column(db.BigInteger, db.ForeignKey("venues.venue_id"), nullable=False)
    event_name = db.Column(db.String(100), nullable=False)
    event_type = db.Column(
        db.Enum("concert", "drama", "music", "sports", "other"), nullable=False
    )
    description = db.Column(db.Text)
    poster_url = db.Column(db.String(255))
    status = db.Column(
        db.Enum("draft", "published", "ended", "cancelled"),
        nullable=False,
        default="draft",
    )
    create_time = db.Column(db.DateTime)
    update_time = db.Column(db.DateTime)

    organizer = db.relationship("Organizer", back_populates="events")
    venue = db.relationship("Venue", back_populates="events")
    sessions = db.relationship(
        "EventSession", back_populates="event", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Event {self.event_name}>"


class EventSession(db.Model):
    __tablename__ = "event_sessions"

    session_id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    event_id = db.Column(db.BigInteger, db.ForeignKey("events.event_id"), nullable=False)
    session_time = db.Column(db.DateTime, nullable=False)
    door_open_time = db.Column(db.DateTime)
    sale_start_time = db.Column(db.DateTime)
    sale_end_time = db.Column(db.DateTime)
    total_seats = db.Column(db.Integer, nullable=False, default=0)
    available_seats = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(
        db.Enum("not_started", "selling", "ended", "cancelled"),
        nullable=False,
        default="not_started",
    )
    create_time = db.Column(db.DateTime)
    update_time = db.Column(db.DateTime)

    event = db.relationship("Event", back_populates="sessions")
    seat_zones = db.relationship(
        "SeatZone", back_populates="session", cascade="all, delete-orphan"
    )
    seats = db.relationship(
        "Seat", back_populates="session", cascade="all, delete-orphan"
    )
    orders = db.relationship("Order", back_populates="session")
