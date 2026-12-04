"""Patient Dashboard routes (privacy-first, minimal personal data)."""

from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for
from database.db import db
from services.auth import role_required
from services.symptom_matcher import COMMON_SYMPTOM_CHIPS
from services.tamilnadu_data import DISTRICT_NAMES

patient_bp = Blueprint("patient", __name__, url_prefix="/patient")


@patient_bp.route("/dashboard", methods=["GET", "POST"])
@role_required("patient")
def dashboard():
    """Patient dashboard: minimal preferences, quick symptom & hospital discovery, emergency info."""
    user = g.current_user
    patient = db.fetch_one("SELECT * FROM patients WHERE user_id = %s", (user["id"],))

    if request.method == "POST":
        district = request.form.get("district", "").strip()
        preferred_language = "ta" if request.form.get("preferred_language") == "ta" else "en"
        db.execute(
            "UPDATE patients SET district = %s, preferred_language = %s WHERE user_id = %s",
            (district if district in DISTRICT_NAMES else None, preferred_language, user["id"]),
        )
        session["lang"] = preferred_language
        flash("Your district and language preferences have been updated.", "success")
        return redirect(url_for("patient.dashboard"))

    local_hospitals = []
    if patient and patient.get("district"):
        local_hospitals = db.fetch_all(
            "SELECT * FROM hospitals WHERE verification_status = 'approved' AND is_active = 1 "
            "AND district = %s ORDER BY emergency_available DESC, name ASC LIMIT 6",
            (patient["district"],),
        )

    specializations = db.fetch_all("SELECT * FROM specializations ORDER BY name")
    return render_template(
        "patient/dashboard.html",
        user=user,
        patient=patient,
        local_hospitals=local_hospitals,
        districts=DISTRICT_NAMES,
        specializations=specializations,
        symptom_chips=COMMON_SYMPTOM_CHIPS,
    )
