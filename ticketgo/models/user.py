from ticketgo.extensions import db


class User(db.Model):
    __tablename__ = "users"

    user_id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    uid_code = db.Column(db.String(10), nullable=False, unique=True)
    username = db.Column(db.String(50), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(100), nullable=False, unique=True)
    phone = db.Column(db.String(20))
    real_name = db.Column(db.String(50))
    id_card = db.Column(db.String(18))
    balance = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    status = db.Column(
        db.Enum("active", "inactive", "banned"), nullable=False, default="active"
    )
    create_time = db.Column(db.DateTime)
    update_time = db.Column(db.DateTime)

    orders = db.relationship("Order", back_populates="user")
    audit_logs = db.relationship("AuditLog", back_populates="user")

    def __repr__(self):
        return f"<User {self.username}>"


class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    log_id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    user_id = db.Column(db.BigInteger, db.ForeignKey("users.user_id"))
    organizer_id = db.Column(db.BigInteger, db.ForeignKey("organizers.organizer_id"))
    action = db.Column(db.String(50), nullable=False)
    description = db.Column(db.String(500))
    ip_address = db.Column(db.String(45))
    create_time = db.Column(db.DateTime)

    user = db.relationship("User", back_populates="audit_logs")
    organizer = db.relationship("Organizer", back_populates="audit_logs")
