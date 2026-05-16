from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from ticketgo.extensions import db
from ticketgo.services.auth_service import (
    AuthError,
    get_current_account,
    login_account,
    register_organizer,
    register_user,
    update_current_account,
)


auth_bp = Blueprint("auth", __name__)


@auth_bp.get("/login")
def login():
    return render_template("login.html")


@auth_bp.post("/login")
def do_login():
    try:
        identity = login_account(request.form.get("username"), request.form.get("password"))
    except AuthError as exc:
        flash(str(exc))
        return redirect(url_for("auth.login"))

    session.clear()
    session.update(identity)
    flash("登录成功")
    if identity["role"] == "organizer":
        return redirect(url_for("admin.events"))
    return redirect(url_for("auth.profile"))


@auth_bp.get("/register")
def register():
    return render_template("register.html")


@auth_bp.post("/register")
def do_register():
    role = request.form.get("role")
    try:
        if role == "organizer":
            account = register_organizer(request.form)
            identity = {
                "role": "organizer",
                "account_id": account.organizer_id,
                "display_name": account.company_name,
            }
        elif role == "user":
            account = register_user(request.form)
            identity = {
                "role": "user",
                "account_id": account.user_id,
                "display_name": account.real_name or account.username,
            }
        else:
            raise AuthError("请选择注册身份")
    except AuthError as exc:
        db.session.rollback()
        flash(str(exc))
        return render_template("register.html"), 400
    except Exception:
        db.session.rollback()
        raise

    session.clear()
    session.update(identity)
    flash("注册成功")
    return redirect(url_for("auth.profile"))


@auth_bp.get("/profile")
def profile():
    account = get_current_account(session)
    if account is None:
        return redirect(url_for("auth.login"))
    return render_template("profile.html", account=account)


@auth_bp.get("/profile/edit")
def edit_profile():
    account = get_current_account(session)
    if account is None:
        return redirect(url_for("auth.login"))
    return render_template("profile_edit.html", account=account)


@auth_bp.post("/profile/edit")
def update_profile():
    try:
        account = update_current_account(session, request.form)
    except AuthError as exc:
        db.session.rollback()
        flash(str(exc))
        account = get_current_account(session)
        return render_template("profile_edit.html", account=account), 400
    except Exception:
        db.session.rollback()
        raise

    flash("个人信息已更新")
    return redirect(url_for("auth.profile"))


@auth_bp.post("/logout")
def logout():
    session.clear()
    flash("已退出登录")
    return redirect(url_for("pages.index"))
