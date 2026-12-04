"""Authentication, password hashing, CSRF protection, validation, and RBAC helpers."""

import re
import secrets
from functools import wraps
from flask import abort, current_app, flash, g, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from database.db import db


EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
TN_PINCODE_RE = re.compile(r"^6\d{5}$")
PHONE_RE = re.compile(r"^(\+91[\s-]?)?[0-9\s-]{8,15}$")


def hash_password(password: str) -> str:
    """Hash a plaintext password using PBKDF2-SHA256."""
    return generate_password_hash(password, method="pbkdf2:sha256")


def verify_password(password_hash: str, password: str) -> bool:
    """Verify a plaintext password against a stored hash."""
    if not password_hash or not password:
        return False
    return check_password_hash(password_hash, password)


def is_valid_email(email: str) -> bool:
    return bool(email and EMAIL_RE.match(email.strip()))


def is_valid_tn_pincode(pincode: str) -> bool:
    """Validate 6-digit Tamil Nadu pincode (starts with 6)."""
    return bool(pincode and TN_PINCODE_RE.match(pincode.strip()))


def is_valid_phone(phone: str) -> bool:
    if not phone:
        return False
    cleaned = phone.strip()
    digits = re.sub(r"\D", "", cleaned)
    return bool(PHONE_RE.match(cleaned) and 10 <= len(digits) <= 12)


def validate_password_strength(password: str) -> str | None:
    """Return error message if password is weak, else None."""
    if not password or len(password) < 8:
        return "Password must be at least 8 characters long."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return "Password must contain at least one letter and one number."
    return None


def get_csrf_token() -> str:
    """Get or generate a per-session CSRF token."""
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def validate_csrf() -> None:
    """Abort with 403 if a state-changing POST request lacks a valid CSRF token."""
    if request.method != "POST":
        return
    if not current_app.config.get("CSRF_ENABLED", True):
        return
    sent = request.form.get("csrf_token") or request.headers.get("X-CSRFToken")
    expected = session.get("_csrf_token")
    if not expected or not sent or not secrets.compare_digest(str(sent), str(expected)):
        abort(403, description="Invalid or missing CSRF token. Please refresh the page and try again.")


def load_current_user():
    """Populate g.current_user and g.current_hospital from session."""
    user_id = session.get("user_id")
    g.current_user = None
    g.current_hospital = None
    if not user_id:
        return
    user = db.fetch_one(
        "SELECT id, full_name, email, role, phone, is_active FROM users WHERE id = %s",
        (user_id,),
    )
    if not user or not user["is_active"]:
        session.clear()
        return
    g.current_user = user
    if user["role"] == "hospital":
        g.current_hospital = db.fetch_one(
            "SELECT * FROM hospitals WHERE user_id = %s",
            (user["id"],),
        )


def login_user_session(user: dict) -> None:
    """Establish a clean authenticated session preserving preferred language."""
    lang = session.get("lang", "en")
    session.clear()
    session["lang"] = lang
    session["user_id"] = user["id"]
    session["user_role"] = user["role"]
    session["_csrf_token"] = secrets.token_urlsafe(32)


def logout_user_session() -> None:
    """Clear authentication keys while keeping UI language preference."""
    lang = session.get("lang", "en")
    session.clear()
    session["lang"] = lang


def _login_route_for_role(role: str | None) -> str:
    if role == "admin":
        return url_for("auth.admin_login")
    if role == "hospital":
        return url_for("auth.hospital_login")
    return url_for("auth.patient_login")


def login_required(view):
    """Require any authenticated user."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not g.get("current_user"):
            flash("Please log in to continue.", "warning")
            return redirect(_login_route_for_role(None))
        return view(*args, **kwargs)
    return wrapped


def role_required(*roles):
    """Require an authenticated user whose role is in allowed roles."""
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            user = g.get("current_user")
            if not user:
                flash("Please log in with the appropriate account to access this page.", "warning")
                target_role = roles[0] if len(roles) == 1 else None
                return redirect(_login_route_for_role(target_role))
            if user["role"] not in roles:
                abort(403, description="You do not have permission to access this area.")
            return view(*args, **kwargs)
        return wrapped
    return decorator


def approved_hospital_required(view):
    """Require an authenticated hospital whose profile is admin-approved and active."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = g.get("current_user")
        if not user:
            flash("Please log in with your hospital account.", "warning")
            return redirect(url_for("auth.hospital_login"))
        if user["role"] != "hospital":
            abort(403, description="Hospital account required.")
        hospital = g.get("current_hospital")
        if not hospital:
            abort(403, description="Hospital profile not found.")
        if hospital["verification_status"] == "pending":
            flash("Your hospital registration is still pending admin verification.", "warning")
            return redirect(url_for("auth.hospital_login"))
        if hospital["verification_status"] == "rejected":
            flash("Your hospital registration was rejected by Admin. Contact support for clarification.", "danger")
            return redirect(url_for("auth.hospital_login"))
        if not hospital["is_active"]:
            flash("Your hospital listing is currently deactivated by Admin.", "danger")
            return redirect(url_for("auth.hospital_login"))
        return view(*args, **kwargs)
    return wrapped
