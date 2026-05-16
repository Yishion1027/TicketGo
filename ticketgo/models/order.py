from ticketgo.extensions import db


class Order(db.Model):
    __tablename__ = "orders"

    order_id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    order_no = db.Column(db.String(32), nullable=False, unique=True)
    user_id = db.Column(db.BigInteger, db.ForeignKey("users.user_id"), nullable=False)
    session_id = db.Column(
        db.BigInteger, db.ForeignKey("event_sessions.session_id"), nullable=False
    )
    total_amount = db.Column(db.Numeric(10, 2), nullable=False)
    status = db.Column(
        db.Enum("pending", "paid", "cancelled", "refunded"),
        nullable=False,
        default="pending",
    )
    create_time = db.Column(db.DateTime)
    pay_time = db.Column(db.DateTime)
    expire_time = db.Column(db.DateTime)
    cancel_reason = db.Column(db.String(255))

    user = db.relationship("User", back_populates="orders")
    session = db.relationship("EventSession", back_populates="orders")
    items = db.relationship(
        "OrderItem", back_populates="order", cascade="all, delete-orphan"
    )
    payments = db.relationship(
        "Payment", back_populates="order", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Order {self.order_no}>"


class OrderItem(db.Model):
    __tablename__ = "order_items"

    item_id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    order_id = db.Column(db.BigInteger, db.ForeignKey("orders.order_id"), nullable=False)
    seat_id = db.Column(db.BigInteger, db.ForeignKey("seats.seat_id"), nullable=False)
    price = db.Column(db.Numeric(10, 2), nullable=False)
    create_time = db.Column(db.DateTime)

    order = db.relationship("Order", back_populates="items")
    seat = db.relationship("Seat", back_populates="order_items")


class Payment(db.Model):
    __tablename__ = "payments"

    payment_id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    order_id = db.Column(db.BigInteger, db.ForeignKey("orders.order_id"), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    payment_method = db.Column(
        db.Enum("balance", "wechat", "alipay", "card"),
        nullable=False,
        default="balance",
    )
    payment_time = db.Column(db.DateTime)
    status = db.Column(
        db.Enum("pending", "success", "failed", "refunded"),
        nullable=False,
        default="pending",
    )
    transaction_no = db.Column(db.String(64))
    create_time = db.Column(db.DateTime)

    order = db.relationship("Order", back_populates="payments")
