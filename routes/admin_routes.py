"""Admin Dashboard routes for verifying, approving, rejecting, and managing hospitals and doctors."""

from flask import Blueprint, flash, g, redirect, render_template, request, url_for
from database.db import db
from services.auth import role_required

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/dashboard", methods=["GET", "POST"])
@role_required("admin")
def dashboard():
    """Admin verification & management console for hospitals and doctors."""
    admin_user = g.current_user

    if request.method == "POST":
        entity_type = request.form.get("entity_type", "").strip()
        entity_id_raw = request.form.get("entity_id", "").strip()
        decision = request.form.get("decision", "").strip()
        remarks = request.form.get("remarks", "").strip()

        if not entity_id_raw.isdigit() or entity_type not in {"hospital", "doctor"}:
            flash("Invalid verification request.", "danger")
            return redirect(url_for("admin.dashboard"))

        entity_id = int(entity_id_raw)
        valid_decisions = {"approved", "rejected", "suspended", "reactivated"}
        if decision not in valid_decisions:
            flash("Invalid action selected.", "danger")
            return redirect(url_for("admin.dashboard"))

        table = "hospitals" if entity_type == "hospital" else "doctors"
        record = db.fetch_one(f"SELECT * FROM {table} WHERE id = %s", (entity_id,))
        if not record:
            flash(f"{entity_type.capitalize()} record not found.", "danger")
            return redirect(url_for("admin.dashboard"))

        if decision in {"approved", "rejected"}:
            if decision == "rejected" and len(remarks) < 3:
                flash("Please provide brief remarks when rejecting a registration.", "warning")
                return redirect(url_for("admin.dashboard"))
            is_active = 1 if decision == "approved" else 0
            db.execute(
                f"UPDATE {table} SET verification_status = %s, is_active = %s WHERE id = %s",
                (decision, is_active, entity_id),
                commit=False,
            )
        elif decision == "suspended":
            db.execute(f"UPDATE {table} SET is_active = 0 WHERE id = %s", (entity_id,), commit=False)
        elif decision == "reactivated":
            db.execute(
                f"UPDATE {table} SET is_active = 1, verification_status = 'approved' WHERE id = %s",
                (entity_id,),
                commit=False,
            )

        db.execute(
            "INSERT INTO verification_records (entity_type, entity_id, admin_user_id, action, remarks) "
            "VALUES (%s, %s, %s, %s, %s)",
            (entity_type, entity_id, admin_user["id"], decision, remarks or f"Marked {decision} by Admin."),
            commit=False,
        )
        db.commit()
        flash(f"{entity_type.capitalize()} #{entity_id} updated: {decision.upper()}.", "success")
        return redirect(url_for("admin.dashboard"))

    hospitals = db.fetch_all(
        "SELECT h.*, u.full_name AS contact_person, u.email AS account_email "
        "FROM hospitals h JOIN users u ON u.id = h.user_id "
        "ORDER BY CASE h.verification_status WHEN 'pending' THEN 0 WHEN 'approved' THEN 1 ELSE 2 END, h.created_at DESC"
    )
    docs_by_hospital = {}
    for d in db.fetch_all("SELECT * FROM hospital_documents ORDER BY uploaded_at DESC"):
        docs_by_hospital.setdefault(d["hospital_id"], []).append(d)
    for h in hospitals:
        h["documents"] = docs_by_hospital.get(h["id"], [])

    doctors = db.fetch_all(
        "SELECT d.*, s.name AS specialization_name, ch.name AS created_by_hospital_name "
        "FROM doctors d "
        "JOIN specializations s ON s.id = d.specialization_id "
        "LEFT JOIN hospitals ch ON ch.id = d.created_by_hospital_id "
        "ORDER BY CASE d.verification_status WHEN 'pending' THEN 0 WHEN 'approved' THEN 1 ELSE 2 END, d.created_at DESC"
    )
    assoc_rows = db.fetch_all(
        "SELECT dh.doctor_id, h.name AS hospital_name, dh.consultation_timings, dh.is_active "
        "FROM doctor_hospitals dh JOIN hospitals h ON h.id = dh.hospital_id"
    )
    assoc_map = {}
    for r in assoc_rows:
        assoc_map.setdefault(r["doctor_id"], []).append(r)
    for doc in doctors:
        doc["associations"] = assoc_map.get(doc["id"], [])

    audit_logs = db.fetch_all(
        "SELECT vr.*, u.full_name AS admin_name "
        "FROM verification_records vr LEFT JOIN users u ON u.id = vr.admin_user_id "
        "ORDER BY vr.created_at DESC, vr.id DESC LIMIT 30"
    )
    inquiries = db.fetch_all("SELECT * FROM contact_inquiries ORDER BY created_at DESC LIMIT 15")

    counts = {
        "pending_hospitals": sum(1 for h in hospitals if h["verification_status"] == "pending"),
        "approved_hospitals": sum(1 for h in hospitals if h["verification_status"] == "approved" and h["is_active"]),
        "pending_doctors": sum(1 for d in doctors if d["verification_status"] == "pending"),
        "approved_doctors": sum(1 for d in doctors if d["verification_status"] == "approved" and d["is_active"]),
    }

    return render_template(
        "admin/dashboard.html",
        hospitals=hospitals,
        doctors=doctors,
        audit_logs=audit_logs,
        inquiries=inquiries,
        counts=counts,
    )
