"""Public discovery routes: Home, About, Contact, Hospital & Doctor Search, Details, Compare, Protected Uploads."""

from pathlib import Path
from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, send_from_directory, session, url_for
from database.db import db
from services.auth import is_valid_email, login_required
from services.symptom_matcher import COMMON_SYMPTOM_CHIPS, match_symptoms
from services.tamilnadu_data import DISTRICT_COORDS, DISTRICT_NAMES, HOSPITAL_TYPES

public_bp = Blueprint("public", __name__)


def _enrich_hospitals(hospitals: list[dict]) -> list[dict]:
    """Attach specializations, facilities, and active verified doctor counts to hospital dicts."""
    if not hospitals:
        return []
    ids = [h["id"] for h in hospitals]
    placeholders = ",".join(["%s"] * len(ids))

    spec_rows = db.fetch_all(
        f"SELECT hs.hospital_id, s.id, s.name, s.name_ta, s.icon "
        f"FROM hospital_specializations hs "
        f"JOIN specializations s ON s.id = hs.specialization_id "
        f"WHERE hs.hospital_id IN ({placeholders}) ORDER BY s.name",
        tuple(ids),
    )
    fac_rows = db.fetch_all(
        f"SELECT hf.hospital_id, f.id, f.name, f.name_ta, f.icon "
        f"FROM hospital_facilities hf "
        f"JOIN facilities f ON f.id = hf.facility_id "
        f"WHERE hf.hospital_id IN ({placeholders}) ORDER BY f.name",
        tuple(ids),
    )
    doc_counts = db.fetch_all(
        f"SELECT dh.hospital_id, COUNT(DISTINCT d.id) AS total_doctors "
        f"FROM doctor_hospitals dh "
        f"JOIN doctors d ON d.id = dh.doctor_id "
        f"WHERE dh.hospital_id IN ({placeholders}) AND dh.is_active = 1 "
        f"AND d.is_active = 1 AND d.verification_status = 'approved' "
        f"GROUP BY dh.hospital_id",
        tuple(ids),
    )

    specs_map = {hid: [] for hid in ids}
    for r in spec_rows:
        specs_map[r["hospital_id"]].append(r)

    facs_map = {hid: [] for hid in ids}
    for r in fac_rows:
        facs_map[r["hospital_id"]].append(r)

    count_map = {r["hospital_id"]: r["total_doctors"] for r in doc_counts}

    for h in hospitals:
        h["specializations"] = specs_map.get(h["id"], [])
        h["facilities"] = facs_map.get(h["id"], [])
        h["doctor_count"] = count_map.get(h["id"], 0)
        if h.get("latitude") is None or h.get("longitude") is None:
            lat, lng = DISTRICT_COORDS.get(h["district"], (11.1271, 78.6569))
            h["latitude"] = lat
            h["longitude"] = lng
        else:
            h["latitude"] = float(h["latitude"])
            h["longitude"] = float(h["longitude"])
    return hospitals


@public_bp.route("/")
def home():
    """Home page with symptom-guided discovery, quick filters, and verified directory stats."""
    stats_hosp = db.fetch_one(
        "SELECT COUNT(*) AS cnt FROM hospitals WHERE verification_status = 'approved' AND is_active = 1"
    )
    stats_doc = db.fetch_one(
        "SELECT COUNT(*) AS cnt FROM doctors WHERE verification_status = 'approved' AND is_active = 1"
    )
    stats_dist = db.fetch_one(
        "SELECT COUNT(DISTINCT district) AS cnt FROM hospitals WHERE verification_status = 'approved' AND is_active = 1"
    )
    stats_spec = db.fetch_one("SELECT COUNT(*) AS cnt FROM specializations")

    featured = db.fetch_all(
        "SELECT * FROM hospitals WHERE verification_status = 'approved' AND is_active = 1 "
        "ORDER BY emergency_available DESC, is_24x7 DESC, id ASC LIMIT 6"
    )
    featured = _enrich_hospitals(featured)
    specializations = db.fetch_all("SELECT * FROM specializations ORDER BY name")

    return render_template(
        "home.html",
        stats={
            "hospitals": stats_hosp["cnt"] if stats_hosp else 0,
            "doctors": stats_doc["cnt"] if stats_doc else 0,
            "districts": stats_dist["cnt"] if stats_dist else 0,
            "specialties": stats_spec["cnt"] if stats_spec else 0,
        },
        featured_hospitals=featured,
        specializations=specializations,
        districts=DISTRICT_NAMES,
        hospital_types=HOSPITAL_TYPES,
        symptom_chips=COMMON_SYMPTOM_CHIPS,
    )


@public_bp.route("/about")
def about():
    """About page explaining verification workflow, privacy model, and system limitations."""
    return render_template(
        "about.html",
        active_backend=current_app.config.get("ACTIVE_DB_BACKEND", "mysql"),
    )


@public_bp.route("/contact", methods=["GET", "POST"])
def contact():
    """Contact page with persisted inquiries and Tamil Nadu emergency helplines."""
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        district = request.form.get("district", "").strip()
        subject = request.form.get("subject", "").strip()
        message = request.form.get("message", "").strip()

        errors = []
        if len(name) < 2:
            errors.append("Please enter your full name.")
        if not is_valid_email(email):
            errors.append("Please enter a valid email address.")
        if len(subject) < 3:
            errors.append("Please enter a brief subject.")
        if len(message) < 10:
            errors.append("Message must be at least 10 characters.")

        if errors:
            for err in errors:
                flash(err, "danger")
        else:
            db.execute(
                "INSERT INTO contact_inquiries (name, email, district, subject, message) VALUES (%s, %s, %s, %s, %s)",
                (name, email, district or None, subject, message),
            )
            flash("Thank you! Your inquiry has been recorded for the directory support team.", "success")
            return redirect(url_for("public.contact"))

    return render_template("contact.html", districts=DISTRICT_NAMES)


@public_bp.route("/set-language/<lang>")
def set_language(lang: str):
    """Switch interface language between English ('en') and Tamil ('ta')."""
    session["lang"] = "ta" if lang == "ta" else "en"
    next_url = request.args.get("next", "")
    # Restrict redirect target strictly to local relative paths
    if next_url and next_url.startswith("/") and not next_url.startswith("//"):
        return redirect(next_url)
    return redirect(url_for("public.home"))


@public_bp.route("/hospitals")
def hospital_search():
    """Search and filter verified hospitals with Leaflet map and comparison support."""
    q = request.args.get("q", "").strip()
    district = request.args.get("district", "").strip()
    hospital_type = request.args.get("hospital_type", "").strip()
    spec_id = request.args.get("specialization_id", "").strip()
    fac_id = request.args.get("facility_id", "").strip()
    emergency_only = request.args.get("emergency_only", "").strip() == "1"
    symptoms = request.args.get("symptoms", "").strip()

    symptom_result = match_symptoms(symptoms) if symptoms else None

    sql = (
        "SELECT DISTINCT h.* FROM hospitals h "
        "LEFT JOIN hospital_specializations hs ON hs.hospital_id = h.id "
        "LEFT JOIN specializations sp ON sp.id = hs.specialization_id "
        "LEFT JOIN hospital_facilities hf ON hf.hospital_id = h.id "
        "WHERE h.verification_status = 'approved' AND h.is_active = 1"
    )
    params = []

    if q:
        like_q = f"%{q}%"
        sql += (
            " AND (h.name LIKE %s OR h.city LIKE %s OR h.district LIKE %s "
            "OR h.pincode LIKE %s OR h.address LIKE %s OR sp.name LIKE %s)"
        )
        params.extend([like_q, like_q, like_q, like_q, like_q, like_q])

    if district:
        sql += " AND h.district = %s"
        params.append(district)

    if hospital_type:
        sql += " AND h.hospital_type = %s"
        params.append(hospital_type)

    if spec_id and spec_id.isdigit():
        sql += " AND EXISTS (SELECT 1 FROM hospital_specializations hs2 WHERE hs2.hospital_id = h.id AND hs2.specialization_id = %s)"
        params.append(int(spec_id))
    elif symptom_result and symptom_result.suggested_specialties:
        placeholders = ",".join(["%s"] * len(symptom_result.suggested_specialties))
        sql += (
            f" AND EXISTS (SELECT 1 FROM hospital_specializations hs3 "
            f"JOIN specializations sp3 ON sp3.id = hs3.specialization_id "
            f"WHERE hs3.hospital_id = h.id AND sp3.name IN ({placeholders}))"
        )
        params.extend(symptom_result.suggested_specialties)

    if fac_id and fac_id.isdigit():
        sql += " AND EXISTS (SELECT 1 FROM hospital_facilities hf2 WHERE hf2.hospital_id = h.id AND hf2.facility_id = %s)"
        params.append(int(fac_id))

    if emergency_only:
        sql += " AND h.emergency_available = 1"

    sql += " ORDER BY h.emergency_available DESC, h.is_24x7 DESC, h.name ASC"
    hospitals = _enrich_hospitals(db.fetch_all(sql, tuple(params)))

    specializations = db.fetch_all("SELECT * FROM specializations ORDER BY name")
    facilities = db.fetch_all("SELECT * FROM facilities ORDER BY name")

    map_points = [
        {
            "id": h["id"],
            "name": h["name"],
            "type": h["hospital_type"],
            "city": h["city"],
            "district": h["district"],
            "pincode": h["pincode"],
            "lat": h["latitude"],
            "lng": h["longitude"],
            "emergency": bool(h["emergency_available"]),
            "url": url_for("public.hospital_details", hospital_id=h["id"]),
        }
        for h in hospitals
    ]

    return render_template(
        "search/hospital_search.html",
        hospitals=hospitals,
        map_points=map_points,
        specializations=specializations,
        facilities=facilities,
        districts=DISTRICT_NAMES,
        hospital_types=HOSPITAL_TYPES,
        symptom_result=symptom_result,
        symptom_chips=COMMON_SYMPTOM_CHIPS,
        filters={
            "q": q,
            "district": district,
            "hospital_type": hospital_type,
            "specialization_id": spec_id,
            "facility_id": fac_id,
            "emergency_only": emergency_only,
            "symptoms": symptoms,
        },
    )


@public_bp.route("/doctors")
def doctor_search():
    """Search verified doctors and run rule-based symptom-to-specialty matching."""
    symptoms = request.args.get("symptoms", "").strip()
    q = request.args.get("q", "").strip()
    spec_id = request.args.get("specialization_id", "").strip()
    district = request.args.get("district", "").strip()
    availability = request.args.get("availability", "").strip()

    symptom_result = match_symptoms(symptoms) if symptoms else None

    sql = (
        "SELECT DISTINCT d.id, d.full_name, d.qualification, d.medical_council_reg_no, "
        "d.experience_years, d.bio, d.is_demo, s.id AS specialization_id, "
        "s.name AS specialization_name, s.name_ta AS specialization_name_ta "
        "FROM doctors d "
        "JOIN specializations s ON s.id = d.specialization_id "
        "JOIN doctor_hospitals dh ON dh.doctor_id = d.id AND dh.is_active = 1 "
        "JOIN hospitals h ON h.id = dh.hospital_id AND h.verification_status = 'approved' AND h.is_active = 1 "
        "WHERE d.verification_status = 'approved' AND d.is_active = 1"
    )
    params = []

    if q:
        like_q = f"%{q}%"
        sql += (
            " AND (d.full_name LIKE %s OR d.qualification LIKE %s OR d.medical_council_reg_no LIKE %s "
            "OR s.name LIKE %s OR h.name LIKE %s OR h.city LIKE %s OR h.district LIKE %s OR h.pincode LIKE %s)"
        )
        params.extend([like_q] * 8)

    if spec_id and spec_id.isdigit():
        sql += " AND d.specialization_id = %s"
        params.append(int(spec_id))
    elif symptom_result and symptom_result.suggested_specialties:
        placeholders = ",".join(["%s"] * len(symptom_result.suggested_specialties))
        sql += f" AND s.name IN ({placeholders})"
        params.extend(symptom_result.suggested_specialties)

    if district:
        sql += " AND h.district = %s"
        params.append(district)

    if availability:
        sql += " AND dh.availability_status = %s"
        params.append(availability)

    sql += " ORDER BY d.experience_years DESC, d.full_name ASC"
    doctors = db.fetch_all(sql, tuple(params))

    # Attach all verified hospital associations for each returned doctor
    if doctors:
        doc_ids = [d["id"] for d in doctors]
        ph = ",".join(["%s"] * len(doc_ids))
        assoc_rows = db.fetch_all(
            f"SELECT dh.doctor_id, dh.consultation_timings, dh.consultation_days, dh.department, "
            f"dh.availability_status, h.id AS hospital_id, h.name AS hospital_name, "
            f"h.city, h.district, h.pincode, h.hospital_type "
            f"FROM doctor_hospitals dh "
            f"JOIN hospitals h ON h.id = dh.hospital_id "
            f"WHERE dh.doctor_id IN ({ph}) AND dh.is_active = 1 "
            f"AND h.verification_status = 'approved' AND h.is_active = 1 "
            f"ORDER BY h.name",
            tuple(doc_ids),
        )
        assoc_map = {did: [] for did in doc_ids}
        for row in assoc_rows:
            assoc_map[row["doctor_id"]].append(row)
        for d in doctors:
            d["hospitals"] = assoc_map.get(d["id"], [])

    # Also find matching verified hospitals when symptom query is active
    matched_hospitals = []
    if symptom_result and symptom_result.suggested_specialties:
        ph = ",".join(["%s"] * len(symptom_result.suggested_specialties))
        h_sql = (
            f"SELECT DISTINCT h.* FROM hospitals h "
            f"JOIN hospital_specializations hs ON hs.hospital_id = h.id "
            f"JOIN specializations sp ON sp.id = hs.specialization_id "
            f"WHERE h.verification_status = 'approved' AND h.is_active = 1 "
            f"AND sp.name IN ({ph})"
        )
        h_params = list(symptom_result.suggested_specialties)
        if district:
            h_sql += " AND h.district = %s"
            h_params.append(district)
        h_sql += " ORDER BY h.emergency_available DESC, h.name ASC LIMIT 6"
        matched_hospitals = _enrich_hospitals(db.fetch_all(h_sql, tuple(h_params)))

    specializations = db.fetch_all("SELECT * FROM specializations ORDER BY name")
    return render_template(
        "search/doctor_search.html",
        doctors=doctors,
        matched_hospitals=matched_hospitals,
        symptom_result=symptom_result,
        symptom_chips=COMMON_SYMPTOM_CHIPS,
        specializations=specializations,
        districts=DISTRICT_NAMES,
        filters={
            "symptoms": symptoms,
            "q": q,
            "specialization_id": spec_id,
            "district": district,
            "availability": availability,
        },
    )


@public_bp.route("/hospitals/<int:hospital_id>")
def hospital_details(hospital_id: int):
    """Hospital details page with Leaflet map, facilities, specializations, and doctors."""
    hospital = db.fetch_one("SELECT * FROM hospitals WHERE id = %s", (hospital_id,))
    if not hospital:
        abort(404)

    user = g.get("current_user")
    is_owner = bool(g.get("current_hospital") and g.current_hospital["id"] == hospital_id)
    is_admin = bool(user and user["role"] == "admin")

    if (hospital["verification_status"] != "approved" or not hospital["is_active"]) and not (is_owner or is_admin):
        abort(404)

    hospital = _enrich_hospitals([hospital])[0]

    doctors = db.fetch_all(
        "SELECT d.id, d.full_name, d.qualification, d.medical_council_reg_no, d.experience_years, "
        "d.bio, d.is_demo, s.name AS specialization_name, s.name_ta AS specialization_name_ta, "
        "dh.consultation_timings, dh.consultation_days, dh.department, dh.availability_status "
        "FROM doctor_hospitals dh "
        "JOIN doctors d ON d.id = dh.doctor_id "
        "JOIN specializations s ON s.id = d.specialization_id "
        "WHERE dh.hospital_id = %s AND dh.is_active = 1 AND d.is_active = 1 "
        "AND d.verification_status = 'approved' "
        "ORDER BY s.name, d.full_name",
        (hospital_id,),
    )

    # Show other verified hospitals where each doctor also practices (reusable profile transparency)
    if doctors:
        d_ids = [doc["id"] for doc in doctors]
        ph = ",".join(["%s"] * len(d_ids))
        other_rows = db.fetch_all(
            f"SELECT dh.doctor_id, h.id AS hospital_id, h.name AS hospital_name, h.city "
            f"FROM doctor_hospitals dh "
            f"JOIN hospitals h ON h.id = dh.hospital_id "
            f"WHERE dh.doctor_id IN ({ph}) AND dh.hospital_id != %s "
            f"AND dh.is_active = 1 AND h.verification_status = 'approved' AND h.is_active = 1",
            tuple(d_ids) + (hospital_id,),
        )
        other_map = {did: [] for did in d_ids}
        for r in other_rows:
            other_map[r["doctor_id"]].append(r)
        for doc in doctors:
            doc["other_hospitals"] = other_map.get(doc["id"], [])

    return render_template(
        "search/hospital_details.html",
        hospital=hospital,
        doctors=doctors,
    )


@public_bp.route("/hospitals/compare")
def hospital_compare():
    """Compare up to 4 verified hospitals side-by-side."""
    raw_ids = request.args.get("ids", "").strip()
    selected_ids = []
    for part in raw_ids.split(","):
        part = part.strip()
        if part.isdigit():
            val = int(part)
            if val not in selected_ids:
                selected_ids.append(val)
    selected_ids = selected_ids[:4]

    hospitals = []
    if selected_ids:
        ph = ",".join(["%s"] * len(selected_ids))
        rows = db.fetch_all(
            f"SELECT * FROM hospitals WHERE id IN ({ph}) AND verification_status = 'approved' AND is_active = 1",
            tuple(selected_ids),
        )
        # Preserve selected order
        row_map = {r["id"]: r for r in rows}
        ordered = [row_map[i] for i in selected_ids if i in row_map]
        hospitals = _enrich_hospitals(ordered)

    all_approved = db.fetch_all(
        "SELECT id, name, city, district, hospital_type FROM hospitals "
        "WHERE verification_status = 'approved' AND is_active = 1 ORDER BY name"
    )
    all_facilities = db.fetch_all("SELECT * FROM facilities ORDER BY name")

    return render_template(
        "search/hospital_compare.html",
        hospitals=hospitals,
        all_approved=all_approved,
        all_facilities=all_facilities,
        selected_ids=selected_ids,
    )


@public_bp.route("/uploads/documents/<int:doc_id>")
@login_required
def download_document(doc_id: int):
    """Serve uploaded hospital verification document only to Admin or owning Hospital."""
    doc = db.fetch_one("SELECT * FROM hospital_documents WHERE id = %s", (doc_id,))
    if not doc:
        abort(404)

    user = g.current_user
    is_admin = user["role"] == "admin"
    is_owner = bool(g.get("current_hospital") and g.current_hospital["id"] == doc["hospital_id"])
    if not (is_admin or is_owner):
        abort(403, description="You are not authorized to access this verification document.")

    upload_root = Path(current_app.config["UPLOAD_FOLDER"])
    file_path = upload_root / doc["stored_filename"]
    if not file_path.exists():
        abort(404, description="Document file not found on server.")

    return send_from_directory(
        str(upload_root),
        doc["stored_filename"],
        as_attachment=False,
        download_name=doc["original_filename"],
    )
