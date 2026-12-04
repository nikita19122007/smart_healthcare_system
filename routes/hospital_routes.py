"""Protected Hospital Dashboard and Doctor Management routes for approved hospitals."""

from flask import Blueprint, flash, g, redirect, render_template, request, url_for
from database.db import db
from services.auth import approved_hospital_required, is_valid_email, is_valid_phone, is_valid_tn_pincode
from services.tamilnadu_data import DISTRICT_COORDS, DISTRICT_NAMES, HOSPITAL_TYPES
from services.uploads import save_hospital_document

hospital_bp = Blueprint("hospital", __name__, url_prefix="/hospital")


@hospital_bp.route("/dashboard", methods=["GET", "POST"])
@approved_hospital_required
def dashboard():
    """Approved hospital dashboard: edit profile, manage facilities/specializations, upload docs."""
    hospital = g.current_hospital
    hospital_id = hospital["id"]

    if request.method == "POST":
        action = request.form.get("action", "update_profile")

        if action == "update_profile":
            name = request.form.get("name", "").strip()
            hospital_type = request.form.get("hospital_type", "").strip()
            address = request.form.get("address", "").strip()
            city = request.form.get("city", "").strip()
            district = request.form.get("district", "").strip()
            pincode = request.form.get("pincode", "").strip()
            phone = request.form.get("phone", "").strip()
            email = request.form.get("email", "").strip().lower()
            website = request.form.get("website", "").strip()
            description = request.form.get("description", "").strip()
            lat_raw = request.form.get("latitude", "").strip()
            lng_raw = request.form.get("longitude", "").strip()
            emergency_available = 1 if request.form.get("emergency_available") == "1" else 0
            is_24x7 = 1 if request.form.get("is_24x7") == "1" else 0
            spec_ids = [int(x) for x in request.form.getlist("specializations") if x.isdigit()]
            fac_ids = [int(x) for x in request.form.getlist("facilities") if x.isdigit()]

            errors = []
            if len(name) < 3:
                errors.append("Hospital name must be at least 3 characters.")
            if hospital_type not in HOSPITAL_TYPES:
                errors.append("Please select a valid hospital type.")
            if len(address) < 5 or len(city) < 2:
                errors.append("Address and city are required.")
            if district not in DISTRICT_NAMES:
                errors.append("Please select a valid Tamil Nadu district.")
            if not is_valid_tn_pincode(pincode):
                errors.append("Please enter a valid 6-digit Tamil Nadu pincode.")
            if not is_valid_phone(phone):
                errors.append("Please enter a valid phone number.")
            if not is_valid_email(email):
                errors.append("Please enter a valid hospital contact email.")
            if not spec_ids:
                errors.append("Select at least one specialization.")

            lat, lng = DISTRICT_COORDS.get(district, (11.1271, 78.6569))
            if lat_raw or lng_raw:
                try:
                    lat = float(lat_raw)
                    lng = float(lng_raw)
                    if not (-90 <= lat <= 90 and -180 <= lng <= 180):
                        errors.append("Latitude/Longitude values are out of range.")
                except ValueError:
                    errors.append("Latitude/Longitude must be valid decimal coordinates.")

            if errors:
                for err in errors:
                    flash(err, "danger")
            else:
                db.execute(
                    "UPDATE hospitals SET name=%s, hospital_type=%s, address=%s, city=%s, district=%s, "
                    "pincode=%s, phone=%s, email=%s, website=%s, latitude=%s, longitude=%s, "
                    "emergency_available=%s, is_24x7=%s, description=%s WHERE id=%s",
                    (
                        name, hospital_type, address, city, district, pincode, phone, email,
                        website or None, lat, lng, emergency_available, is_24x7, description or None,
                        hospital_id,
                    ),
                    commit=False,
                )
                db.execute("DELETE FROM hospital_specializations WHERE hospital_id = %s", (hospital_id,), commit=False)
                for sid in spec_ids:
                    db.execute(
                        "INSERT INTO hospital_specializations (hospital_id, specialization_id) VALUES (%s, %s)",
                        (hospital_id, sid),
                        commit=False,
                    )
                db.execute("DELETE FROM hospital_facilities WHERE hospital_id = %s", (hospital_id,), commit=False)
                for fid in fac_ids:
                    db.execute(
                        "INSERT INTO hospital_facilities (hospital_id, facility_id) VALUES (%s, %s)",
                        (hospital_id, fid),
                        commit=False,
                    )
                db.commit()
                flash("Hospital profile, facilities, and specializations updated.", "success")
                return redirect(url_for("hospital.dashboard"))

        elif action == "upload_document":
            doc_type = request.form.get("document_type", "Supporting Certificate").strip()
            doc_file = request.files.get("supporting_document")
            if not doc_file or not doc_file.filename:
                flash("Please choose a file to upload.", "danger")
            else:
                try:
                    saved = save_hospital_document(doc_file, hospital_id)
                    if saved:
                        db.execute(
                            "INSERT INTO hospital_documents (hospital_id, document_type, original_filename, stored_filename, file_size) "
                            "VALUES (%s, %s, %s, %s, %s)",
                            (
                                hospital_id,
                                doc_type or "Supporting Certificate",
                                saved["original_filename"],
                                saved["stored_filename"],
                                saved["file_size"],
                            ),
                        )
                        flash("Supporting document uploaded securely.", "success")
                except ValueError as exc:
                    flash(str(exc), "danger")
            return redirect(url_for("hospital.dashboard"))

    hospital = db.fetch_one("SELECT * FROM hospitals WHERE id = %s", (hospital_id,))
    all_specs = db.fetch_all("SELECT * FROM specializations ORDER BY name")
    all_facs = db.fetch_all("SELECT * FROM facilities ORDER BY name")
    selected_specs = {
        r["specialization_id"]
        for r in db.fetch_all("SELECT specialization_id FROM hospital_specializations WHERE hospital_id = %s", (hospital_id,))
    }
    selected_facs = {
        r["facility_id"]
        for r in db.fetch_all("SELECT facility_id FROM hospital_facilities WHERE hospital_id = %s", (hospital_id,))
    }
    documents = db.fetch_all(
        "SELECT * FROM hospital_documents WHERE hospital_id = %s ORDER BY uploaded_at DESC",
        (hospital_id,),
    )
    doc_stats = db.fetch_one(
        "SELECT COUNT(*) AS total, "
        "SUM(CASE WHEN dh.is_active = 1 AND d.verification_status = 'approved' AND d.is_active = 1 THEN 1 ELSE 0 END) AS active_approved "
        "FROM doctor_hospitals dh JOIN doctors d ON d.id = dh.doctor_id WHERE dh.hospital_id = %s",
        (hospital_id,),
    )

    return render_template(
        "hospital/dashboard.html",
        hospital=hospital,
        all_specs=all_specs,
        all_facs=all_facs,
        selected_specs=selected_specs,
        selected_facs=selected_facs,
        documents=documents,
        doc_stats=doc_stats or {"total": 0, "active_approved": 0},
        districts=DISTRICT_NAMES,
        hospital_types=HOSPITAL_TYPES,
    )


@hospital_bp.route("/doctors", methods=["GET", "POST"])
@approved_hospital_required
def doctor_management():
    """Add, link reusable doctors by registration number, update timings/availability, or deactivate doctors."""
    hospital = g.current_hospital
    hospital_id = hospital["id"]

    if request.method == "POST":
        action = request.form.get("action", "")

        if action == "add_new":
            full_name = request.form.get("full_name", "").strip()
            qualification = request.form.get("qualification", "").strip()
            spec_id = request.form.get("specialization_id", "").strip()
            reg_no = request.form.get("medical_council_reg_no", "").strip().upper()
            exp_raw = request.form.get("experience_years", "0").strip()
            bio = request.form.get("bio", "").strip()
            timings = request.form.get("consultation_timings", "").strip()
            days = request.form.get("consultation_days", "Mon - Sat").strip()
            department = request.form.get("department", "").strip()
            availability = request.form.get("availability_status", "available").strip()

            errors = []
            if len(full_name) < 3:
                errors.append("Doctor's full name is required.")
            if len(qualification) < 2:
                errors.append("Doctor's qualification is required (e.g., MBBS, MD).")
            if not spec_id.isdigit():
                errors.append("Please select a specialization.")
            if len(reg_no) < 4:
                errors.append("Medical Council Registration Number is required.")
            try:
                exp_years = int(exp_raw)
                if not (0 <= exp_years <= 70):
                    errors.append("Experience years must be between 0 and 70.")
            except ValueError:
                errors.append("Experience years must be a whole number.")
                exp_years = 0
            if not timings:
                errors.append("Consultation timings are required.")
            if availability not in {"available", "on_leave", "unavailable"}:
                availability = "available"

            existing_doc = db.fetch_one(
                "SELECT id FROM doctors WHERE medical_council_reg_no = %s",
                (reg_no,),
            )
            if existing_doc:
                errors.append(
                    f"Doctor with registration number {reg_no} already exists in the directory! "
                    "Use 'Link Existing Doctor' tab to associate them with your hospital."
                )

            if errors:
                for err in errors:
                    flash(err, "danger")
            else:
                doc_id = db.execute(
                    "INSERT INTO doctors (full_name, qualification, specialization_id, medical_council_reg_no, "
                    "experience_years, bio, verification_status, is_active, is_demo, created_by_hospital_id) "
                    "VALUES (%s, %s, %s, %s, %s, %s, 'pending', 1, 0, %s)",
                    (full_name, qualification, int(spec_id), reg_no, exp_years, bio or None, hospital_id),
                    commit=False,
                )
                db.execute(
                    "INSERT INTO doctor_hospitals (doctor_id, hospital_id, consultation_timings, "
                    "consultation_days, department, availability_status, is_active) "
                    "VALUES (%s, %s, %s, %s, %s, %s, 1)",
                    (doc_id, hospital_id, timings, days or "Mon - Sat", department or None, availability),
                    commit=False,
                )
                db.execute(
                    "INSERT INTO verification_records (entity_type, entity_id, admin_user_id, action, remarks) "
                    "VALUES ('doctor', %s, NULL, 'pending', %s)",
                    (doc_id, f"Submitted by hospital #{hospital_id} ({hospital['name']})."),
                    commit=False,
                )
                db.commit()
                flash(
                    f"Doctor {full_name} added and queued for Admin verification. "
                    "Once verified, their profile will appear in public search.",
                    "success",
                )
                return redirect(url_for("hospital.doctor_management"))

        elif action == "link_existing":
            reg_no = request.form.get("existing_reg_no", "").strip().upper()
            timings = request.form.get("consultation_timings", "").strip()
            days = request.form.get("consultation_days", "Mon - Sat").strip()
            department = request.form.get("department", "").strip()
            availability = request.form.get("availability_status", "available").strip()

            doc = db.fetch_one("SELECT * FROM doctors WHERE medical_council_reg_no = %s", (reg_no,))
            if not doc:
                flash(f"No doctor found with Medical Council Registration Number '{reg_no}'.", "danger")
            elif not doc["is_active"]:
                flash("This doctor profile has been deactivated globally by Admin.", "danger")
            elif not timings:
                flash("Please specify consultation timings at your hospital.", "danger")
            else:
                existing_link = db.fetch_one(
                    "SELECT id FROM doctor_hospitals WHERE doctor_id = %s AND hospital_id = %s",
                    (doc["id"], hospital_id),
                )
                if availability not in {"available", "on_leave", "unavailable"}:
                    availability = "available"

                if existing_link:
                    db.execute(
                        "UPDATE doctor_hospitals SET consultation_timings=%s, consultation_days=%s, "
                        "department=%s, availability_status=%s, is_active=1 WHERE id=%s",
                        (timings, days or "Mon - Sat", department or None, availability, existing_link["id"]),
                    )
                    flash(f"Re-activated and updated existing association for {doc['full_name']}.", "success")
                else:
                    db.execute(
                        "INSERT INTO doctor_hospitals (doctor_id, hospital_id, consultation_timings, "
                        "consultation_days, department, availability_status, is_active) "
                        "VALUES (%s, %s, %s, %s, %s, %s, 1)",
                        (doc["id"], hospital_id, timings, days or "Mon - Sat", department or None, availability),
                    )
                    flash(
                        f"Reusable doctor profile '{doc['full_name']}' ({reg_no}) linked to your hospital!",
                        "success",
                    )
                return redirect(url_for("hospital.doctor_management"))

        elif action == "update_assignment":
            dh_id = request.form.get("dh_id", "").strip()
            timings = request.form.get("consultation_timings", "").strip()
            days = request.form.get("consultation_days", "Mon - Sat").strip()
            department = request.form.get("department", "").strip()
            availability = request.form.get("availability_status", "available").strip()
            qualification = request.form.get("qualification", "").strip()
            exp_raw = request.form.get("experience_years", "").strip()

            link = db.fetch_one(
                "SELECT dh.*, d.created_by_hospital_id FROM doctor_hospitals dh "
                "JOIN doctors d ON d.id = dh.doctor_id "
                "WHERE dh.id = %s AND dh.hospital_id = %s",
                (dh_id, hospital_id),
            )
            if not link:
                flash("Doctor association record not found for your hospital.", "danger")
            elif not timings:
                flash("Consultation timings cannot be empty.", "danger")
            else:
                if availability not in {"available", "on_leave", "unavailable"}:
                    availability = "available"
                db.execute(
                    "UPDATE doctor_hospitals SET consultation_timings=%s, consultation_days=%s, "
                    "department=%s, availability_status=%s WHERE id=%s AND hospital_id=%s",
                    (timings, days or "Mon - Sat", department or None, availability, dh_id, hospital_id),
                    commit=False,
                )
                # Allow creator hospital to update shared qualification/experience if provided
                if link["created_by_hospital_id"] == hospital_id and qualification and exp_raw.isdigit():
                    db.execute(
                        "UPDATE doctors SET qualification=%s, experience_years=%s WHERE id=%s",
                        (qualification, min(int(exp_raw), 70), link["doctor_id"]),
                        commit=False,
                    )
                db.commit()
                flash("Doctor schedule and availability updated.", "success")
                return redirect(url_for("hospital.doctor_management"))

        elif action == "toggle_active":
            dh_id = request.form.get("dh_id", "").strip()
            new_state = 1 if request.form.get("new_state") == "1" else 0
            db.execute(
                "UPDATE doctor_hospitals SET is_active = %s WHERE id = %s AND hospital_id = %s",
                (new_state, dh_id, hospital_id),
            )
            flash(
                "Doctor listing reactivated for your hospital." if new_state else "Doctor deactivated at your hospital.",
                "info",
            )
            return redirect(url_for("hospital.doctor_management"))

    doctors = db.fetch_all(
        "SELECT dh.id AS dh_id, dh.consultation_timings, dh.consultation_days, dh.department, "
        "dh.availability_status, dh.is_active AS dh_active, "
        "d.id AS doctor_id, d.full_name, d.qualification, d.medical_council_reg_no, "
        "d.experience_years, d.bio, d.verification_status, d.is_active AS doc_active, "
        "d.created_by_hospital_id, s.name AS specialization_name "
        "FROM doctor_hospitals dh "
        "JOIN doctors d ON d.id = dh.doctor_id "
        "JOIN specializations s ON s.id = d.specialization_id "
        "WHERE dh.hospital_id = %s "
        "ORDER BY dh.is_active DESC, d.full_name ASC",
        (hospital_id,),
    )

    # Fetch reusable doctor suggestions (verified/active doctors not yet linked to this hospital)
    reusable_doctors = db.fetch_all(
        "SELECT d.id, d.full_name, d.qualification, d.medical_council_reg_no, s.name AS specialization_name "
        "FROM doctors d "
        "JOIN specializations s ON s.id = d.specialization_id "
        "WHERE d.is_active = 1 AND d.id NOT IN (SELECT doctor_id FROM doctor_hospitals WHERE hospital_id = %s) "
        "ORDER BY d.full_name",
        (hospital_id,),
    )
    specializations = db.fetch_all("SELECT * FROM specializations ORDER BY name")

    return render_template(
        "hospital/doctor_management.html",
        hospital=hospital,
        doctors=doctors,
        reusable_doctors=reusable_doctors,
        specializations=specializations,
    )
