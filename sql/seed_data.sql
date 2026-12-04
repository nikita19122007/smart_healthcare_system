-- Smart Healthcare – Hospital & Doctor Discovery Portal (Tamil Nadu, India)
-- Sample Seed Data for MySQL Community Edition 8.0+
-- Note: Demo accounts and hospitals are clearly labelled as DEMO.

USE smart_healthcare_tn;

-- 1. Specializations
INSERT IGNORE INTO specializations (name, name_ta, description, icon) VALUES
('General Medicine', 'பொது மருத்துவம்', 'Primary adult medical care, fevers, infections, and chronic care.', 'bi-clipboard2-pulse'),
('Cardiology', 'இதயவியல்', 'Heart and blood vessel evaluation and cardiac care.', 'bi-heart-pulse'),
('Pediatrics', 'குழந்தை மருத்துவம்', 'Medical care for infants, children, and adolescents.', 'bi-emoji-smile'),
('Orthopedics', 'எலும்பியல்', 'Bone, joint, spine, fracture, and musculoskeletal care.', 'bi-bandaid'),
('Dermatology', 'தோல் மருத்துவம்', 'Skin, hair, and nail conditions.', 'bi-droplet'),
('Obstetrics & Gynecology', 'மகப்பேறு மற்றும் மகளிர் மருத்துவம்', 'Women health, maternity, and prenatal care.', 'bi-person-heart'),
('ENT (Ear, Nose & Throat)', 'காது, மூக்கு, தொண்டை மருத்துவம்', 'Ear, nose, throat, sinus, and hearing care.', 'bi-ear'),
('Ophthalmology', 'கண் மருத்துவம்', 'Eye examinations, vision care, and cataract management.', 'bi-eye'),
('Neurology', 'நரம்பியல்', 'Brain, spinal cord, nerve, and headache care.', 'bi-activity'),
('Gastroenterology', 'இரைப்பை குடல் மருத்துவம்', 'Digestive tract, liver, and abdominal care.', 'bi-capsule'),
('Pulmonology', 'நுரையீரல் மருத்துவம்', 'Respiratory, asthma, bronchitis, and lung care.', 'bi-lungs'),
('Psychiatry', 'மனநல மருத்துவம்', 'Mental health, stress, anxiety, and sleep support.', 'bi-chat-heart'),
('Dentistry', 'பல் மருத்துவம்', 'Dental, gum, and oral health care.', 'bi-shield-plus'),
('Urology & Nephrology', 'சிறுநீரக மருத்துவம்', 'Kidney, urinary tract, and dialysis care.', 'bi-droplet-half'),
('Endocrinology', 'நாளமில்லா சுரப்பி மருத்துவம்', 'Diabetes, thyroid, and hormonal conditions.', 'bi-thermometer-half'),
('Emergency & Trauma Care', 'அவசர மற்றும் விபத்து சிகிச்சை', '24x7 acute injury, stabilization, and urgent care.', 'bi-hospital');

-- 2. Facilities
INSERT IGNORE INTO facilities (name, name_ta, category, icon) VALUES
('24x7 Emergency Unit', '24x7 அவசர சிகிச்சை பிரிவு', 'Emergency', 'bi-ambulance'),
('ICU (Intensive Care Unit)', 'தீவிர சிகிச்சை பிரிவு (ICU)', 'Critical Care', 'bi-heart-pulse'),
('NICU (Neonatal ICU)', 'பச்சிளம் குழந்தை தீவிர சிகிச்சை (NICU)', 'Critical Care', 'bi-emoji-smile'),
('Ambulance Service', 'ஆம்புலன்ஸ் சேவை', 'Emergency', 'bi-truck'),
('Diagnostic Lab & Pathology', 'ஆய்வகம் & நோய்க்குறியியல்', 'Diagnostics', 'bi-microscope'),
('Radiology (X-Ray / CT / MRI)', 'கதிரியக்கவியல் (X-Ray / CT / MRI)', 'Diagnostics', 'bi-radioactive'),
('24x7 Pharmacy', '24x7 மருந்தகம்', 'Support', 'bi-capsule-pill'),
('Blood Bank', 'இரத்த வங்கி', 'Critical Care', 'bi-droplet-fill'),
('Operation Theatre', 'அறுவை சிகிச்சை அரங்கம்', 'Surgical', 'bi-scissors'),
('Dialysis Unit', 'டயாலிசிஸ் பிரிவு', 'Specialty', 'bi-water'),
('Teleconsultation', 'தொலை மருத்துவ ஆலோசனை', 'Support', 'bi-camera-video'),
('Wheelchair Accessible', 'சக்கர நாற்காலி வசதி', 'Accessibility', 'bi-universal-access');

-- 3. Users (Demo Credentials: Admin@12345 / Hospital@123 / Patient@123)
INSERT IGNORE INTO users (id, full_name, email, password_hash, role, phone, is_active) VALUES
(1, 'TN Health Directory Admin', 'admin@smarthealthcare.tn.gov.in', 'pbkdf2:sha256:1000000$dNm3gvxsJPPzhaqy$abc88651c4db5dcabee8cd3e6e54981f6907b3d0a4b19b68c6d2d12b766d2932', 'admin', '044-24321000', 1),
(2, 'Karthik Subramanian (Demo Patient)', 'patient.demo@example.com', 'pbkdf2:sha256:1000000$YJ7DYsLdxeqPxLWw$a7e7395e7602bd1ad27ed692ae9d0bf61bf2952aee72cdc8260eb9ef23f062d3', 'patient', '9840011223', 1),
(3, 'Chennai Metro Demo Hospital Admin', 'chennai.demo@hospital.example', 'pbkdf2:sha256:1000000$trK7RSvxe9qffhGS$07598f4e44be82fe85ab2b5e4ddc9fa0299acb22bc3729cfa27ba97056b8a8ac', 'hospital', '044-24350101', 1),
(4, 'Adyar Care Demo Clinic Admin', 'adyar.demo@hospital.example', 'pbkdf2:sha256:1000000$trK7RSvxe9qffhGS$07598f4e44be82fe85ab2b5e4ddc9fa0299acb22bc3729cfa27ba97056b8a8ac', 'hospital', '044-24410202', 1),
(5, 'Coimbatore Kongu Demo Hospital Admin', 'coimbatore.demo@hospital.example', 'pbkdf2:sha256:1000000$trK7RSvxe9qffhGS$07598f4e44be82fe85ab2b5e4ddc9fa0299acb22bc3729cfa27ba97056b8a8ac', 'hospital', '0422-2570303', 1),
(6, 'Madurai Vaigai Demo Govt Hospital Admin', 'madurai.demo@hospital.example', 'pbkdf2:sha256:1000000$trK7RSvxe9qffhGS$07598f4e44be82fe85ab2b5e4ddc9fa0299acb22bc3729cfa27ba97056b8a8ac', 'hospital', '0452-2530404', 1);

INSERT IGNORE INTO patients (user_id, district, preferred_language, privacy_consent) VALUES
(2, 'Chennai', 'en', 1);

-- 4. Demo Hospitals
INSERT IGNORE INTO hospitals (id, user_id, name, registration_number, hospital_type, address, city, district, pincode, phone, email, website, latitude, longitude, emergency_available, is_24x7, description, verification_status, is_active, is_demo) VALUES
(1, 3, '[DEMO] Chennai Metro Multispeciality Hospital', 'TN-CEA-DEMO-1001', 'Multispeciality', '42 Anna Salai, Teynampet', 'Chennai', 'Chennai', '600018', '044-24350101', 'chennai.demo@hospital.example', 'https://demo-chennai-health.example', 13.041800, 80.251200, 1, 1, 'Clearly labelled DEMO multispeciality tertiary care hospital in central Chennai.', 'approved', 1, 1),
(2, 4, '[DEMO] Adyar Family & Specialty Clinic', 'TN-CEA-DEMO-1002', 'Clinic', '18 Sardar Patel Road, Adyar', 'Chennai', 'Chennai', '600020', '044-24410202', 'adyar.demo@hospital.example', 'https://demo-adyar-clinic.example', 13.006700, 80.256500, 0, 0, 'Clearly labelled DEMO outpatient specialty clinic in Adyar.', 'approved', 1, 1),
(3, 5, '[DEMO] Kongu Regional Medical Centre', 'TN-CEA-DEMO-1003', 'Private', '115 Avinashi Road, Peelamedu', 'Coimbatore', 'Coimbatore', '641004', '0422-2570303', 'coimbatore.demo@hospital.example', 'https://demo-kongu-med.example', 11.024600, 77.001400, 1, 1, 'Clearly labelled DEMO regional hospital in Coimbatore.', 'approved', 1, 1),
(4, 6, '[DEMO] Vaigai Government Teaching Hospital', 'TN-CEA-DEMO-1004', 'Government', 'Panagal Road, Goripalayam', 'Madurai', 'Madurai', '625020', '0452-2530404', 'madurai.demo@hospital.example', 'https://demo-vaigai-govt.example', 9.929500, 78.133200, 1, 1, 'Clearly labelled DEMO public teaching hospital in Madurai.', 'approved', 1, 1);

-- 5. Demo Reusable Doctors
INSERT IGNORE INTO doctors (id, full_name, qualification, specialization_id, medical_council_reg_no, experience_years, bio, verification_status, is_active, is_demo, created_by_hospital_id) VALUES
(1, 'Dr. Kavitha Sundaram (Demo)', 'MBBS, MD, DM (Cardiology)', 2, 'TNMC-DEMO-45102', 14, 'Senior non-invasive cardiologist practicing across two Chennai centres (Demo profile).', 'approved', 1, 1, 1),
(2, 'Dr. Meenakshi Ramanathan (Demo)', 'MBBS, MS (Orthopedics)', 4, 'TNMC-DEMO-51204', 16, 'Joint and trauma specialist in Coimbatore (Demo profile).', 'approved', 1, 1, 3),
(3, 'Dr. Senthil Kumar Pandian (Demo)', 'MBBS, MS (Ophthalmology)', 8, 'TNMC-DEMO-60311', 12, 'Eye care specialist in Madurai (Demo profile).', 'approved', 1, 1, 4);

INSERT IGNORE INTO doctor_hospitals (doctor_id, hospital_id, consultation_timings, consultation_days, department, availability_status, is_active) VALUES
(1, 1, '09:00 AM - 01:00 PM', 'Mon - Sat', 'Cardiology', 'available', 1),
(1, 2, '05:00 PM - 08:00 PM', 'Mon, Wed, Fri', 'Evening Heart Clinic', 'available', 1),
(2, 3, '09:30 AM - 01:30 PM', 'Mon - Fri', 'Orthopedics & Trauma', 'available', 1),
(3, 4, '08:30 AM - 12:30 PM', 'Mon - Thu', 'Ophthalmology', 'available', 1);

INSERT IGNORE INTO verification_records (entity_type, entity_id, admin_user_id, action, remarks) VALUES
('hospital', 1, 1, 'approved', 'Pre-verified demo hospital record.'),
('hospital', 2, 1, 'approved', 'Pre-verified demo hospital record.'),
('hospital', 3, 1, 'approved', 'Pre-verified demo hospital record.'),
('hospital', 4, 1, 'approved', 'Pre-verified demo hospital record.'),
('doctor', 1, 1, 'approved', 'Pre-verified demo doctor profile.'),
('doctor', 2, 1, 'approved', 'Pre-verified demo doctor profile.'),
('doctor', 3, 1, 'approved', 'Pre-verified demo doctor profile.');
