from ticketgo.extensions import db


class Organizer(db.Model):
    __tablename__ = "organizers"

    organizer_id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    username = db.Column(db.String(50), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    company_name = db.Column(db.String(100), nullable=False)
    contact_person = db.Column(db.String(50))
    contact_phone = db.Column(db.String(20))
    business_license = db.Column(db.String(100))
    status = db.Column(
        db.Enum("pending", "approved", "rejected"), nullable=False, default="pending"
    )
    create_time = db.Column(db.DateTime)
    update_time = db.Column(db.DateTime)

    events = db.relationship("Event", back_populates="organizer")
    audit_logs = db.relationship("AuditLog", back_populates="organizer")

    def __repr__(self):
        return f"<Organizer {self.company_name}>"
