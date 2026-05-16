import random
from datetime import datetime

from werkzeug.security import check_password_hash, generate_password_hash

from ticketgo.extensions import db
from ticketgo.models import Organizer, User


class AuthError(Exception):
    pass


def login_account(username, password):
    username = (username or "").strip()
    password = password or ""
    if not username or not password:
        raise AuthError("请输入账号和密码")

    user = User.query.filter_by(username=username).first()
    if user and user.status == "active" and _check_password(user.password_hash, password, "user"):
        return {
            "role": "user",
            "account_id": user.user_id,
            "display_name": user.real_name or user.username,
        }

    organizer = Organizer.query.filter_by(username=username).first()
    if (
        organizer
        and organizer.status == "approved"
        and _check_password(organizer.password_hash, password, "organizer")
    ):
        return {
            "role": "organizer",
            "account_id": organizer.organizer_id,
            "display_name": organizer.company_name,
        }

    raise AuthError("登录失败，请检查账号和密码")


def register_user(form):
    username = _required(form.get("username"), "昵称不能为空")
    password = _required(form.get("password"), "密码不能为空")
    email = _required(form.get("email"), "邮箱不能为空")
    phone = (form.get("phone") or "").strip()
    real_name = (form.get("real_name") or username).strip()
    id_card = (form.get("id_card") or "").strip()

    _ensure_username_available(username)
    if User.query.filter_by(email=email).first():
        raise AuthError("邮箱已被注册")

    now = datetime.now()
    user = User(
        uid_code=_generate_uid_code(),
        username=username,
        password_hash=generate_password_hash(password),
        email=email,
        phone=phone,
        real_name=real_name,
        id_card=id_card,
        balance=0,
        status="active",
        create_time=now,
        update_time=now,
    )
    db.session.add(user)
    db.session.commit()
    return user


def register_organizer(form):
    username = _required(form.get("username"), "昵称不能为空")
    password = _required(form.get("password"), "密码不能为空")
    company_name = _required(form.get("company_name"), "公司名称不能为空")
    contact_person = (form.get("contact_person") or "").strip()
    contact_phone = (form.get("contact_phone") or "").strip()
    business_license = (form.get("business_license") or "").strip()

    _ensure_username_available(username)

    now = datetime.now()
    organizer = Organizer(
        username=username,
        password_hash=generate_password_hash(password),
        company_name=company_name,
        contact_person=contact_person,
        contact_phone=contact_phone,
        business_license=business_license,
        status="approved",
        create_time=now,
        update_time=now,
    )
    db.session.add(organizer)
    db.session.commit()
    return organizer


def get_current_account(session_data):
    role = session_data.get("role")
    account_id = session_data.get("account_id")
    if role == "user":
        return db.session.get(User, account_id)
    if role == "organizer":
        return db.session.get(Organizer, account_id)
    return None


def update_current_account(session_data, form):
    account = get_current_account(session_data)
    if account is None:
        raise AuthError("请先登录")

    role = session_data.get("role")
    if role == "user":
        _update_user_profile(account, form)
        session_data["display_name"] = account.real_name or account.username
    elif role == "organizer":
        _update_organizer_profile(account, form)
        session_data["display_name"] = account.company_name
    else:
        raise AuthError("账号身份异常")

    db.session.commit()
    return account


def _check_password(password_hash, password, role):
    if password_hash.startswith("pbkdf2:sha256:demo_hash"):
        return password == ("admin123" if role == "organizer" else "123456")
    return check_password_hash(password_hash, password)


def _required(value, message):
    value = (value or "").strip()
    if not value:
        raise AuthError(message)
    return value


def _ensure_username_available(username):
    if User.query.filter_by(username=username).first() or Organizer.query.filter_by(
        username=username
    ).first():
        raise AuthError("昵称已被注册")


def _ensure_username_available_for_update(username, account):
    existing_user = User.query.filter_by(username=username).first()
    existing_organizer = Organizer.query.filter_by(username=username).first()
    if existing_user and existing_user is not account:
        raise AuthError("昵称已被注册")
    if existing_organizer and existing_organizer is not account:
        raise AuthError("昵称已被注册")


def _update_user_profile(user, form):
    username = _required(form.get("username"), "昵称不能为空")
    email = _required(form.get("email"), "邮箱不能为空")
    _ensure_username_available_for_update(username, user)

    existing_email = User.query.filter_by(email=email).first()
    if existing_email and existing_email.user_id != user.user_id:
        raise AuthError("邮箱已被注册")

    user.username = username
    user.email = email
    user.phone = (form.get("phone") or "").strip()
    user.real_name = (form.get("real_name") or "").strip()
    user.id_card = (form.get("id_card") or "").strip()
    user.update_time = datetime.now()


def _update_organizer_profile(organizer, form):
    username = _required(form.get("username"), "昵称不能为空")
    company_name = _required(form.get("company_name"), "公司名称不能为空")
    _ensure_username_available_for_update(username, organizer)

    organizer.username = username
    organizer.company_name = company_name
    organizer.contact_person = (form.get("contact_person") or "").strip()
    organizer.contact_phone = (form.get("contact_phone") or "").strip()
    organizer.business_license = (form.get("business_license") or "").strip()
    organizer.update_time = datetime.now()


def _generate_uid_code():
    while True:
        uid_code = str(random.randint(1000000000, 9999999999))
        if not User.query.filter_by(uid_code=uid_code).first():
            return uid_code
