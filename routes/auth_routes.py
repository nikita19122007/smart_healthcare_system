"""Authentication and registration routes for Admin, Hospital, and Patient roles."""

from flask import Blueprint, flash, g, redirect, render_template, request, url_for
from database.db import db
from services.auth import (
    hash_password,
    is_valid_email,
    is_valid_phone,
    is_valid_tn_pincode,
    login_user_session,
    logout_user_session,
    validate_password_strength,
    verify_password,
)
from services.tamilnadu_data import DISTRICT_COORDS, DISTRICT_NAMES, HOSPITAL_TYPES
from services.uploads import save_hospital_document

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/hospital/register", methods=["GET", "POST"])
def hospital_register():
    """Hospital registration form creating a pending hospital awaiting Admin verification."""
    specializations = db.fetch_all("SELECT * FROM specializations ORDER BY name")
    facilities = db.fetch_all("SELECT * FROM facilities ORDER BY name")

    if request.method == "POST":
        full_name = request.form.get("contact_person", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        hosp_name = request.form.get("hospital_name", "").strip()
        reg_no = request.form.get("registration_number", "").strip()
        hosp_type = request.form.get("hospital_type", "").strip()
        address = request.form.get("address", "").strip()
        city = request.form.get("city", "").strip()
        district = request.form.get("district", "").strip()
        pincode = request.form.get("pincode", "").strip()
        phone = request.form.get("phone", "").strip()
        website = request.form.get("website", "").strip()
        description = request.form.get("description", "").strip()
        lat_raw = request.form.get("latitude", "").strip()
        lng_raw = request.form.get("longitude", "").strip()
        emergency_available = 1 if request.form.get("emergency_available") == "1" else 0
        is_24x7 = 1 if request.form.get("is_24x7") == "1" else 0
        spec_ids = [int(x) for x in request.form.getlist("specializations") if x.isdigit()]
        fac_ids = [int(x) for x in request.form.getlist("facilities") if x.isdigit()]
        doc_type = request.form.get("document_type", "Clinical Establishment License").strip()
        doc_file = request.files.get("supporting_document")

        errors = []
        if len(full_name) < 2:
            errors.append("Contact person name is required.")
        if not is_valid_email(email):
            errors.append("Please enter a valid official email address.")
        pw_err = validate_password_strength(password)
        if pw_err:
            errors.append(pw_err)
        if password != confirm_password:
            errors.append("Passwords do not match.")
        if len(hosp_name) < 3:
            errors.append("Official hospital name is required.")
        if len(reg_no) < 3:
            errors.append("Hospital registration / license number is required.")
        if hosp_type not in HOSPITAL_TYPES:
            errors.append("Please select a valid hospital type.")
        if len(address) < 5 or len(city) < 2:
            errors.append("Complete street address and city/town are required.")
        if district not in DISTRICT_NAMES:
            errors.append("Please select a valid Tamil Nadu district.")
        if not is_valid_tn_pincode(pincode):
            errors.append("Please enter a valid 6-digit Tamil Nadu pincode (starting with 6).")
        if not is_valid_phone(phone):
            errors.append("Please enter a valid contact phone number (10-12 digits).")
        if not spec_ids:
            errors.append("Please select at least one medical specialization.")
        if not doc_file or not doc_file.filename:
            errors.append("Please upload at least one supporting registration/license document (PDF, PNG, or JPG).")

        if db.fetch_one("SELECT id FROM users WHERE email = %s", (email,)):
            errors.append("An account with this email already exists.")
        if db.fetch_one("SELECT id FROM hospitals WHERE registration_number = %s", (reg_no,)):
            errors.append("A hospital with this registration/license number is already registered.")

        # Validate coordinates if provided, otherwise default to district centroid
        lat, lng = DISTRICT_COORDS.get(district, (11.1271, 78.6569))
        if lat_raw or lng_raw:
            try:
                lat = float(lat_raw)
                lng = float(lng_raw)
                if not (-90 <= lat <= 90 and -180 <= lng <= 180):
                    errors.append("Latitude/Longitude values are out of range.")
            except ValueError:
                errors.append("Latitude and Longitude must be valid decimal numbers.")

        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template(
                "auth/hospital_register.html",
                specializations=specializations,
                facilities=facilities,
                districts=DISTRICT_NAMES,
                hospital_types=HOSPITAL_TYPES,
                district_coords=DISTRICT_COORDS,
                form_data=request.form,
            )

        user_id = db.execute(
            "INSERT INTO users (full_name, email, password_hash, role, phone, is_active) "
            "VALUES (%s, %s, %s, 'hospital', %s, 1)",
            (full_name, email, hash_password(password), phone),
            commit=False,
        )
        hospital_id = db.execute(
            "INSERT INTO hospitals (user_id, name, registration_number, hospital_type, address, city, "
            "district, pincode, phone, email, website, latitude, longitude, emergency_available, is_24x7, "
            "description, verification_status, is_active, is_demo) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'pending', 1, 0)",
            (
                user_id, hosp_name, reg_no, hosp_type, address, city, district, pincode,
                phone, email, website or None, lat, lng, emergency_available, is_24x7, description or None,
            ),
            commit=False,
        )

        try:
            saved_doc = save_hospital_document(doc_file, hospital_id)
            if saved_doc:
                db.execute(
                    "INSERT INTO hospital_documents (hospital_id, document_type, original_filename, stored_filename, file_size) "
                    "VALUES (%s, %s, %s, %s, %s)",
                    (
                        hospital_id,
                        doc_type or "Registration Certificate",
                        saved_doc["original_filename"],
                        saved_doc["stored_filename"],
                        saved_doc["file_size"],
                    ),
                    commit=False,
                )
        except ValueError as exc:
            db.rollback()
            flash(str(exc), "danger")
            return render_template(
                "auth/hospital_register.html",
                specializations=specializations,
                facilities=facilities,
                districts=DISTRICT_NAMES,
                hospital_types=HOSPITAL_TYPES,
                district_coords=DISTRICT_COORDS,
                form_data=request.form,
            )

        for sid in spec_ids:
            db.execute(
                "INSERT INTO hospital_specializations (hospital_id, specialization_id) VALUES (%s, %s)",
                (hospital_id, sid),
                commit=False,
            )
        for fid in fac_ids:
            db.execute(
                "INSERT INTO hospital_facilities (hospital_id, facility_id) VALUES (%s, %s)",
                (hospital_id, fid),
                commit=False,
            )
        db.execute(
            "INSERT INTO verification_records (entity_type, entity_id, admin_user_id, action, remarks) "
            "VALUES ('hospital', %s, NULL, 'pending', 'New hospital registration submitted for Admin review.')",
            (hospital_id,),
            commit=False,
        )
        db.commit()

        flash(
            "Hospital registration submitted! Your profile is currently PENDING Admin verification. "
            "You will be able to log in and manage doctors once an Admin approves your registration.",
            "success",
        )
        return redirect(url_for("auth.hospital_login"))

    return render_template(
        "auth/hospital_register.html",
        specializations=specializations,
        facilities=facilities,
        districts=DISTRICT_NAMES,
        hospital_types=HOSPITAL_TYPES,
        district_coords=DISTRICT_COORDS,
        form_data={},
    )


@auth_bp.route("/hospital/login", methods=["GET", "POST"])
def hospital_login():
    """Hospital login — blocks pending/rejected hospitals until approved by Admin."""
    if g.get("current_user") and g.current_user["role"] == "hospital" and g.get("current_hospital"):
        if g.current_hospital["verification_status"] == "approved" and g.current_hospital["is_active"]:
            return redirect(url_for("hospital.dashboard"))

    status_notice = None
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = db.fetch_one("SELECT * FROM users WHERE email = %s AND role = 'hospital'", (email,))

        if not user or not verify_password(user["password_hash"], password):
            flash("Invalid hospital email or password.", "danger")
        elif not user["is_active"]:
            flash("This hospital user account has been deactivated.", "danger")
        else:
            hospital = db.fetch_one("SELECT * FROM hospitals WHERE user_id = %s", (user["id"],))
            if not hospital:
                flash("Hospital profile record not found.", "danger")
            elif hospital["verification_status"] == "pending":
                status_notice = {
                    "state": "pending",
                    "hospital_name": hospital["name"],
                    "remarks": "Your registration and supporting documents are awaiting Admin verification.",
                }
            elif hospital["verification_status"] == "rejected":
                latest_vr = db.fetch_one(
                    "SELECT remarks FROM verification_records WHERE entity_type = 'hospital' AND entity_id = %s "
                    "ORDER BY id DESC LIMIT 1",
                    (hospital["id"],),
                )
                status_notice = {
                    "state": "rejected",
                    "hospital_name": hospital["name"],
                    "remarks": latest_vr["remarks"] if latest_vr and latest_vr["remarks"] else "Registration was rejected by Admin.",
                }
            elif not hospital["is_active"]:
                status_notice = {
                    "state": "suspended",
                    "hospital_name": hospital["name"],
                    "remarks": "Your hospital listing is currently deactivated by the portal Admin.",
                }
            else:
                login_user_session(user)
                flash(f"Welcome back, {hospital['name']}!", "success")
                return redirect(url_for("hospital.dashboard"))

    return render_template("auth/hospital_login.html", status_notice=status_notice)


@auth_bp.route("/patient/register", methods=["GET", "POST"])
def patient_register():
    """Minimal privacy-first patient registration."""
    if g.get("current_user") and g.current_user["role"] == "patient":
        return redirect(url_for("patient.dashboard"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        district = request.form.get("district", "").strip()
        preferred_language = request.form.get("preferred_language", "en").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        consent = request.form.get("privacy_consent") == "1"

        errors = []
        if len(full_name) < 2:
            errors.append("Please enter your full name.")
        if not is_valid_email(email):
            errors.append("Please enter a valid email address.")
        if phone and not is_valid_phone(phone):
            errors.append("Please enter a valid 10-digit phone number or leave it blank.")
        pw_err = validate_password_strength(password)
        if pw_err:
            errors.append(pw_err)
        if password != confirm_password:
            errors.append("Passwords do not match.")
        if not consent:
            errors.append("Please confirm the privacy-first data collection notice.")
        if db.fetch_one("SELECT id FROM users WHERE email = %s", (email,)):
            errors.append("An account with this email already exists.")

        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template(
                "auth/patient_register.html",
                districts=DISTRICT_NAMES,
                form_data=request.form,
            )

        user_id = db.execute(
            "INSERT INTO users (full_name, email, password_hash, role, phone, is_active) "
            "VALUES (%s, %s, %s, 'patient', %s, 1)",
            (full_name, email, hash_password(password), phone or None),
            commit=False,
        )
        db.execute(
            "INSERT INTO patients (user_id, district, preferred_language, privacy_consent) VALUES (%s, %s, %s, 1)",
            (user_id, district if district in DISTRICT_NAMES else None, "ta" if preferred_language == "ta" else "en"),
            commit=False,
        )
        db.commit()

        flash("Registration successful! Please log in with your patient credentials.", "success")
        return redirect(url_for("auth.patient_login"))

    return render_template("auth/patient_register.html", districts=DISTRICT_NAMES, form_data={})


@auth_bp.route("/patient/login", methods=["GET", "POST"])
def patient_login():
    """Patient login route."""
    if g.get("current_user") and g.current_user["role"] == "patient":
        return redirect(url_for("patient.dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = db.fetch_one("SELECT * FROM users WHERE email = %s AND role = 'patient'", (email,))
        if not user or not verify_password(user["password_hash"], password):
            flash("Invalid patient email or password.", "danger")
        elif not user["is_active"]:
            flash("This patient account is inactive.", "danger")
        else:
            login_user_session(user)
            flash("Logged in successfully.", "success")
            return redirect(url_for("patient.dashboard"))

    return render_template("auth/patient_login.html")


@auth_bp.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    """Admin login route."""
    if g.get("current_user") and g.current_user["role"] == "admin":
        return redirect(url_for("admin.dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = db.fetch_one("SELECT * FROM users WHERE email = %s AND role = 'admin'", (email,))
        if not user or not verify_password(user["password_hash"], password):
            flash("Invalid administrator credentials.", "danger")
        elif not user["is_active"]:
            flash("Administrator account is inactive.", "danger")
        else:
            login_user_session(user)
            flash("Administrator session started.", "success")
            return redirect(url_for("admin.dashboard"))

    return render_template("auth/admin_login.html")


@auth_bp.route("/logout", methods=["POST", "GET"])
def logout():
    """Log out current user safely."""
    logout_user_session()
    flash("You have been logged out.", "info")
    return redirect(url_for("public.home"))
