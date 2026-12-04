"""Idempotent database initializer and demo data seeder for Tamil Nadu healthcare directory."""

from database.db import db
from services.auth import hash_password
from services.tamilnadu_data import DEFAULT_FACILITIES, DEFAULT_SPECIALIZATIONS


DEMO_ADMIN_EMAIL = "admin@smarthealthcare.tn.gov.in"
DEMO_ADMIN_PASS = "Admin@12345"

DEMO_PATIENT_EMAIL = "patient.demo@example.com"
DEMO_PATIENT_PASS = "Patient@123"


def ensure_seed_data(seed_demo: bool = True) -> None:
    """Populate specializations, facilities, admin user, and optional clearly-labelled demo data."""
    # 1. Seed Specializations
    for name, name_ta, desc, icon in DEFAULT_SPECIALIZATIONS:
        existing = db.fetch_one("SELECT id FROM specializations WHERE name = %s", (name,))
        if not existing:
            db.execute(
                "INSERT INTO specializations (name, name_ta, description, icon) VALUES (%s, %s, %s, %s)",
                (name, name_ta, desc, icon),
            )

    # 2. Seed Facilities
    for name, name_ta, category, icon in DEFAULT_FACILITIES:
        existing = db.fetch_one("SELECT id FROM facilities WHERE name = %s", (name,))
        if not existing:
            db.execute(
                "INSERT INTO facilities (name, name_ta, category, icon) VALUES (%s, %s, %s, %s)",
                (name, name_ta, category, icon),
            )

    # 3. Ensure default Admin account exists
    admin_user = db.fetch_one("SELECT id FROM users WHERE email = %s", (DEMO_ADMIN_EMAIL,))
    if not admin_user:
        admin_id = db.execute(
            "INSERT INTO users (full_name, email, password_hash, role, phone, is_active) "
            "VALUES (%s, %s, %s, 'admin', %s, 1)",
            ("TN Health Directory Admin", DEMO_ADMIN_EMAIL, hash_password(DEMO_ADMIN_PASS), "044-24321000"),
        )
    else:
        admin_id = admin_user["id"]

    if not seed_demo:
        return

    # 4. Seed Demo Hospitals & Doctors only if no demo hospitals exist yet
    existing_hosp = db.fetch_one("SELECT id FROM hospitals LIMIT 1")
    if existing_hosp:
        return

    spec_rows = db.fetch_all("SELECT id, name FROM specializations")
    spec_map = {r["name"]: r["id"] for r in spec_rows}

    fac_rows = db.fetch_all("SELECT id, name FROM facilities")
    fac_map = {r["name"]: r["id"] for r in fac_rows}

    # Demo Patient
    patient_user = db.fetch_one("SELECT id FROM users WHERE email = %s", (DEMO_PATIENT_EMAIL,))
    if not patient_user:
        p_uid = db.execute(
            "INSERT INTO users (full_name, email, password_hash, role, phone, is_active) "
            "VALUES (%s, %s, %s, 'patient', %s, 1)",
            ("Karthik Subramanian (Demo Patient)", DEMO_PATIENT_EMAIL, hash_password(DEMO_PATIENT_PASS), "9840011223"),
        )
        db.execute(
            "INSERT INTO patients (user_id, district, preferred_language, privacy_consent) VALUES (%s, %s, 'en', 1)",
            (p_uid, "Chennai"),
        )

    demo_hospitals = [
        {
            "account_name": "Chennai Metro Demo Hospital Admin",
            "account_email": "chennai.demo@hospital.example",
            "account_pass": "Hospital@123",
            "name": "[DEMO] Chennai Metro Multispeciality Hospital",
            "reg_no": "TN-CEA-DEMO-1001",
            "type": "Multispeciality",
            "address": "42 Anna Salai, Teynampet",
            "city": "Chennai",
            "district": "Chennai",
            "pincode": "600018",
            "phone": "044-24350101",
            "email": "chennai.demo@hospital.example",
            "website": "https://demo-chennai-health.example",
            "lat": 13.0418,
            "lng": 80.2512,
            "emergency": 1,
            "is_24x7": 1,
            "status": "approved",
            "desc": "Clearly labelled DEMO multispeciality tertiary care hospital in central Chennai with 24x7 cardiac and trauma units.",
            "specs": ["Cardiology", "General Medicine", "Neurology", "Orthopedics", "Emergency & Trauma Care", "Pulmonology"],
            "facs": ["24x7 Emergency Unit", "ICU (Intensive Care Unit)", "Ambulance Service", "Diagnostic Lab & Pathology", "Radiology (X-Ray / CT / MRI)", "24x7 Pharmacy", "Blood Bank", "Operation Theatre"],
        },
        {
            "account_name": "Adyar Care Demo Clinic Admin",
            "account_email": "adyar.demo@hospital.example",
            "account_pass": "Hospital@123",
            "name": "[DEMO] Adyar Family & Specialty Clinic",
            "reg_no": "TN-CEA-DEMO-1002",
            "type": "Clinic",
            "address": "18 Sardar Patel Road, Adyar",
            "city": "Chennai",
            "district": "Chennai",
            "pincode": "600020",
            "phone": "044-24410202",
            "email": "adyar.demo@hospital.example",
            "website": "https://demo-adyar-clinic.example",
            "lat": 13.0067,
            "lng": 80.2565,
            "emergency": 0,
            "is_24x7": 0,
            "status": "approved",
            "desc": "Clearly labelled DEMO outpatient specialty clinic in Adyar offering cardiology follow-up, pediatrics, dermatology, and dentistry.",
            "specs": ["Cardiology", "Pediatrics", "Dermatology", "Dentistry", "General Medicine"],
            "facs": ["Diagnostic Lab & Pathology", "Teleconsultation", "Wheelchair Accessible"],
        },
        {
            "account_name": "Coimbatore Kongu Demo Hospital Admin",
            "account_email": "coimbatore.demo@hospital.example",
            "account_pass": "Hospital@123",
            "name": "[DEMO] Kongu Regional Medical Centre",
            "reg_no": "TN-CEA-DEMO-1003",
            "type": "Private",
            "address": "115 Avinashi Road, Peelamedu",
            "city": "Coimbatore",
            "district": "Coimbatore",
            "pincode": "641004",
            "phone": "0422-2570303",
            "email": "coimbatore.demo@hospital.example",
            "website": "https://demo-kongu-med.example",
            "lat": 11.0246,
            "lng": 77.0014,
            "emergency": 1,
            "is_24x7": 1,
            "status": "approved",
            "desc": "Clearly labelled DEMO regional hospital in Coimbatore providing orthopedics, obstetrics, endocrinology, and 24x7 emergency care.",
            "specs": ["Orthopedics", "Obstetrics & Gynecology", "Endocrinology", "General Medicine", "Emergency & Trauma Care", "Urology & Nephrology"],
            "facs": ["24x7 Emergency Unit", "ICU (Intensive Care Unit)", "NICU (Neonatal ICU)", "Ambulance Service", "Radiology (X-Ray / CT / MRI)", "Dialysis Unit", "24x7 Pharmacy"],
        },
        {
            "account_name": "Madurai Vaigai Demo Govt Hospital Admin",
            "account_email": "madurai.demo@hospital.example",
            "account_pass": "Hospital@123",
            "name": "[DEMO] Vaigai Government Teaching Hospital",
            "reg_no": "TN-CEA-DEMO-1004",
            "type": "Government",
            "address": "Panagal Road, Goripalayam",
            "city": "Madurai",
            "district": "Madurai",
            "pincode": "625020",
            "phone": "0452-2530404",
            "email": "madurai.demo@hospital.example",
            "website": "https://demo-vaigai-govt.example",
            "lat": 9.9295,
            "lng": 78.1332,
            "emergency": 1,
            "is_24x7": 1,
            "status": "approved",
            "desc": "Clearly labelled DEMO public teaching hospital in Madurai serving southern Tamil Nadu with comprehensive emergency and specialty care.",
            "specs": ["General Medicine", "Emergency & Trauma Care", "Ophthalmology", "ENT (Ear, Nose & Throat)", "Pediatrics", "Gastroenterology", "Psychiatry"],
            "facs": ["24x7 Emergency Unit", "ICU (Intensive Care Unit)", "Blood Bank", "Ambulance Service", "Operation Theatre", "Diagnostic Lab & Pathology", "Wheelchair Accessible"],
        },
        {
            "account_name": "Trichy Kaveri Demo Trust Hospital Admin",
            "account_email": "trichy.demo@hospital.example",
            "account_pass": "Hospital@123",
            "name": "[DEMO] Kaveri Charitable Trust Hospital",
            "reg_no": "TN-CEA-DEMO-1005",
            "type": "Trust",
            "address": "74 Thillai Nagar Main Road",
            "city": "Tiruchirappalli",
            "district": "Tiruchirappalli",
            "pincode": "620018",
            "phone": "0431-2740505",
            "email": "trichy.demo@hospital.example",
            "website": "https://demo-kaveri-trust.example",
            "lat": 10.8241,
            "lng": 78.6838,
            "emergency": 1,
            "is_24x7": 1,
            "status": "approved",
            "desc": "Clearly labelled DEMO charitable trust hospital in Tiruchirappalli focused on accessible maternity, eye care, and general medicine.",
            "specs": ["Obstetrics & Gynecology", "Ophthalmology", "General Medicine", "Gastroenterology", "Pulmonology"],
            "facs": ["24x7 Emergency Unit", "NICU (Neonatal ICU)", "24x7 Pharmacy", "Diagnostic Lab & Pathology", "Wheelchair Accessible", "Teleconsultation"],
        },
        {
            "account_name": "Salem Yercaud Foothills Demo Hospital Admin",
            "account_email": "salem.demo@hospital.example",
            "account_pass": "Hospital@123",
            "name": "[DEMO] Salem Hills Teaching & Heart Institute",
            "reg_no": "TN-CEA-DEMO-1006",
            "type": "Teaching",
            "address": "210 Omalur Main Road, Five Roads",
            "city": "Salem",
            "district": "Salem",
            "pincode": "636004",
            "phone": "0427-2440606",
            "email": "salem.demo@hospital.example",
            "website": "https://demo-salem-teaching.example",
            "lat": 11.6784,
            "lng": 78.1381,
            "emergency": 1,
            "is_24x7": 1,
            "status": "approved",
            "desc": "Clearly labelled DEMO teaching institute in Salem offering neurology, cardiology, ENT, and dialysis services.",
            "specs": ["Cardiology", "Neurology", "ENT (Ear, Nose & Throat)", "Urology & Nephrology", "Emergency & Trauma Care"],
            "facs": ["24x7 Emergency Unit", "ICU (Intensive Care Unit)", "Dialysis Unit", "Radiology (X-Ray / CT / MRI)", "Blood Bank", "Operation Theatre"],
        },
        {
            "account_name": "Vellore Fort Pending Demo Hospital Admin",
            "account_email": "vellore.pending@hospital.example",
            "account_pass": "Hospital@123",
            "name": "[DEMO] Vellore Fort Community Clinic (Pending)",
            "reg_no": "TN-CEA-DEMO-1099",
            "type": "Clinic",
            "address": "12 Katpadi Road",
            "city": "Vellore",
            "district": "Vellore",
            "pincode": "632004",
            "phone": "0416-2220999",
            "email": "vellore.pending@hospital.example",
            "website": "",
            "lat": 12.9285,
            "lng": 79.1342,
            "emergency": 0,
            "is_24x7": 0,
            "status": "pending",
            "desc": "Clearly labelled DEMO hospital awaiting Admin verification so evaluators can test the approval workflow.",
            "specs": ["General Medicine", "Dermatology"],
            "facs": ["Diagnostic Lab & Pathology", "Wheelchair Accessible"],
        },
    ]

    hospital_id_by_email = {}
    for h in demo_hospitals:
        u_id = db.execute(
            "INSERT INTO users (full_name, email, password_hash, role, phone, is_active) "
            "VALUES (%s, %s, %s, 'hospital', %s, 1)",
            (h["account_name"], h["account_email"], hash_password(h["account_pass"]), h["phone"]),
        )
        h_id = db.execute(
            "INSERT INTO hospitals (user_id, name, registration_number, hospital_type, address, city, district, "
            "pincode, phone, email, website, latitude, longitude, emergency_available, is_24x7, description, "
            "verification_status, is_active, is_demo) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 1, 1)",
            (
                u_id, h["name"], h["reg_no"], h["type"], h["address"], h["city"], h["district"],
                h["pincode"], h["phone"], h["email"], h["website"], h["lat"], h["lng"],
                h["emergency"], h["is_24x7"], h["desc"], h["status"],
            ),
        )
        hospital_id_by_email[h["account_email"]] = h_id

        for sp_name in h["specs"]:
            if sp_name in spec_map:
                db.execute(
                    "INSERT INTO hospital_specializations (hospital_id, specialization_id) VALUES (%s, %s)",
                    (h_id, spec_map[sp_name]),
                )
        for fac_name in h["facs"]:
            if fac_name in fac_map:
                db.execute(
                    "INSERT INTO hospital_facilities (hospital_id, facility_id) VALUES (%s, %s)",
                    (h_id, fac_map[fac_name]),
                )

        db.execute(
            "INSERT INTO verification_records (entity_type, entity_id, admin_user_id, action, remarks) "
            "VALUES ('hospital', %s, %s, %s, %s)",
            (
                h_id,
                admin_id if h["status"] == "approved" else None,
                h["status"],
                "Pre-verified demo hospital record." if h["status"] == "approved" else "Submitted for admin verification.",
            ),
        )

    # Demo Doctors — deliberately demonstrating REUSABLE profiles across multiple hospitals!
    demo_doctors = [
        {
            "full_name": "Dr. Kavitha Sundaram (Demo)",
            "qualification": "MBBS, MD, DM (Cardiology)",
            "spec": "Cardiology",
            "reg_no": "TNMC-DEMO-45102",
            "exp": 14,
            "bio": "Senior non-invasive cardiologist practicing across two Chennai centres (Demo profile).",
            "status": "approved",
            "creator": "chennai.demo@hospital.example",
            "assignments": [
                ("chennai.demo@hospital.example", "09:00 AM - 01:00 PM", "Mon - Sat", "Cardiology", "available"),
                ("adyar.demo@hospital.example", "05:00 PM - 08:00 PM", "Mon, Wed, Fri", "Evening Heart Clinic", "available"),
            ],
        },
        {
            "full_name": "Dr. Aravind Natarajan (Demo)",
            "qualification": "MBBS, MD (General Medicine)",
            "spec": "General Medicine",
            "reg_no": "TNMC-DEMO-38901",
            "exp": 11,
            "bio": "Internal medicine specialist focusing on fever evaluation, hypertension, and preventive care.",
            "status": "approved",
            "creator": "chennai.demo@hospital.example",
            "assignments": [
                ("chennai.demo@hospital.example", "10:00 AM - 02:00 PM", "Mon - Sat", "General Medicine", "available"),
                ("adyar.demo@hospital.example", "04:00 PM - 07:30 PM", "Tue, Thu, Sat", "Outpatient Medicine", "available"),
            ],
        },
        {
            "full_name": "Dr. Meenakshi Ramanathan (Demo)",
            "qualification": "MBBS, MS (Orthopedics)",
            "spec": "Orthopedics",
            "reg_no": "TNMC-DEMO-51204",
            "exp": 16,
            "bio": "Joint and sports injury specialist consulting across Coimbatore and Salem demo hospitals.",
            "status": "approved",
            "creator": "coimbatore.demo@hospital.example",
            "assignments": [
                ("coimbatore.demo@hospital.example", "09:30 AM - 01:30 PM", "Mon - Fri", "Orthopedics & Trauma", "available"),
                ("salem.demo@hospital.example", "03:00 PM - 06:00 PM", "Sat", "Visiting Ortho Clinic", "available"),
            ],
        },
        {
            "full_name": "Dr. Senthil Kumar Pandian (Demo)",
            "qualification": "MBBS, MS (Ophthalmology)",
            "spec": "Ophthalmology",
            "reg_no": "TNMC-DEMO-60311",
            "exp": 12,
            "bio": "Cataract and community eye care specialist serving Madurai and Tiruchirappalli.",
            "status": "approved",
            "creator": "madurai.demo@hospital.example",
            "assignments": [
                ("madurai.demo@hospital.example", "08:30 AM - 12:30 PM", "Mon - Thu", "Ophthalmology", "available"),
                ("trichy.demo@hospital.example", "10:00 AM - 02:00 PM", "Fri - Sat", "Community Eye Unit", "available"),
            ],
        },
        {
            "full_name": "Dr. Priya Dharshini (Demo)",
            "qualification": "MBBS, MD (Pediatrics)",
            "spec": "Pediatrics",
            "reg_no": "TNMC-DEMO-77410",
            "exp": 9,
            "bio": "Pediatrician dedicated to child immunization, respiratory infections, and newborn follow-up.",
            "status": "approved",
            "creator": "adyar.demo@hospital.example",
            "assignments": [
                ("adyar.demo@hospital.example", "09:00 AM - 12:30 PM", "Mon - Sat", "Child Care", "available"),
                ("madurai.demo@hospital.example", "04:00 PM - 06:30 PM", "Sat (Tele / Visiting)", "Pediatrics", "on_leave"),
            ],
        },
        {
            "full_name": "Dr. Vigneshwaran Balaji (Demo)",
            "qualification": "MBBS, MD (Dermatology)",
            "spec": "Dermatology",
            "reg_no": "TNMC-DEMO-81920",
            "exp": 8,
            "bio": "Clinical dermatologist managing eczema, allergies, and skin infections.",
            "status": "approved",
            "creator": "adyar.demo@hospital.example",
            "assignments": [
                ("adyar.demo@hospital.example", "11:00 AM - 03:00 PM", "Mon - Fri", "Dermatology", "available"),
            ],
        },
        {
            "full_name": "Dr. Anitha Rajagopal (Demo)",
            "qualification": "MBBS, DGO, MS (OBG)",
            "spec": "Obstetrics & Gynecology",
            "reg_no": "TNMC-DEMO-64219",
            "exp": 13,
            "bio": "Maternity and women's health specialist.",
            "status": "approved",
            "creator": "coimbatore.demo@hospital.example",
            "assignments": [
                ("coimbatore.demo@hospital.example", "10:00 AM - 04:00 PM", "Mon - Sat", "Maternity & OBG", "available"),
                ("trichy.demo@hospital.example", "09:30 AM - 01:00 PM", "Wed", "Visiting OBG", "available"),
            ],
        },
        {
            "full_name": "Dr. Bharathwaj Krishnan (Demo)",
            "qualification": "MBBS, DM (Neurology)",
            "spec": "Neurology",
            "reg_no": "TNMC-DEMO-90155",
            "exp": 15,
            "bio": "Neurologist managing migraine, epilepsy, and stroke rehabilitation.",
            "status": "approved",
            "creator": "salem.demo@hospital.example",
            "assignments": [
                ("salem.demo@hospital.example", "09:00 AM - 01:00 PM", "Mon - Fri", "Neurology", "available"),
                ("chennai.demo@hospital.example", "10:00 AM - 02:00 PM", "Sat", "Neurology OPD", "available"),
            ],
        },
        {
            "full_name": "Dr. Deepika Elangovan (Demo)",
            "qualification": "MBBS, MD (Pulmonology)",
            "spec": "Pulmonology",
            "reg_no": "TNMC-DEMO-93401",
            "exp": 7,
            "bio": "Respiratory physician focused on asthma, COPD, and chronic cough.",
            "status": "approved",
            "creator": "trichy.demo@hospital.example",
            "assignments": [
                ("trichy.demo@hospital.example", "03:00 PM - 07:00 PM", "Mon - Sat", "Pulmonology", "available"),
            ],
        },
        {
            "full_name": "Dr. Harishankar Murugan (Demo Pending)",
            "qualification": "MBBS, MDS (Dentistry)",
            "spec": "Dentistry",
            "reg_no": "TNMC-DEMO-99881",
            "exp": 5,
            "bio": "Pending verification demo dental surgeon for Admin approval testing.",
            "status": "pending",
            "creator": "adyar.demo@hospital.example",
            "assignments": [
                ("adyar.demo@hospital.example", "10:00 AM - 01:00 PM", "Mon - Sat", "Dental Care", "available"),
            ],
        },
    ]

    for doc in demo_doctors:
        creator_hid = hospital_id_by_email.get(doc["creator"])
        doc_id = db.execute(
            "INSERT INTO doctors (full_name, qualification, specialization_id, medical_council_reg_no, "
            "experience_years, bio, verification_status, is_active, is_demo, created_by_hospital_id) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, 1, 1, %s)",
            (
                doc["full_name"],
                doc["qualification"],
                spec_map[doc["spec"]],
                doc["reg_no"],
                doc["exp"],
                doc["bio"],
                doc["status"],
                creator_hid,
            ),
        )
        for h_email, timings, days, dept, avail in doc["assignments"]:
            hid = hospital_id_by_email.get(h_email)
            if hid:
                db.execute(
                    "INSERT INTO doctor_hospitals (doctor_id, hospital_id, consultation_timings, "
                    "consultation_days, department, availability_status, is_active) "
                    "VALUES (%s, %s, %s, %s, %s, %s, 1)",
                    (doc_id, hid, timings, days, dept, avail),
                )
        db.execute(
            "INSERT INTO verification_records (entity_type, entity_id, admin_user_id, action, remarks) "
            "VALUES ('doctor', %s, %s, %s, %s)",
            (
                doc_id,
                admin_id if doc["status"] == "approved" else None,
                doc["status"],
                "Pre-verified demo doctor profile." if doc["status"] == "approved" else "Submitted for admin verification.",
            ),
        )
