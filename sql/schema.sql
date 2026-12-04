-- Smart Healthcare – Hospital & Doctor Discovery Portal (Tamil Nadu, India)
-- MySQL Community Edition 8.0+ Relational Database Schema

CREATE DATABASE IF NOT EXISTS smart_healthcare_tn
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE smart_healthcare_tn;

-- 1. Users (Admin, Hospital, Patient)
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(190) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('admin', 'hospital', 'patient') NOT NULL,
    phone VARCHAR(20) NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_users_role (role)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. Hospitals
CREATE TABLE IF NOT EXISTS hospitals (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    registration_number VARCHAR(100) NOT NULL UNIQUE,
    hospital_type ENUM('Government', 'Private', 'Trust', 'Multispeciality', 'Clinic', 'Teaching') NOT NULL,
    address VARCHAR(300) NOT NULL,
    city VARCHAR(100) NOT NULL,
    district VARCHAR(100) NOT NULL,
    pincode VARCHAR(10) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    email VARCHAR(190) NOT NULL,
    website VARCHAR(255) NULL,
    latitude DECIMAL(9,6) NULL,
    longitude DECIMAL(9,6) NULL,
    emergency_available TINYINT(1) NOT NULL DEFAULT 0,
    is_24x7 TINYINT(1) NOT NULL DEFAULT 0,
    description TEXT NULL,
    verification_status ENUM('pending', 'approved', 'rejected') NOT NULL DEFAULT 'pending',
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    is_demo TINYINT(1) NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_hospitals_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_hospitals_district (district),
    INDEX idx_hospitals_city (city),
    INDEX idx_hospitals_pincode (pincode),
    INDEX idx_hospitals_status (verification_status, is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Hospital Supporting Documents
CREATE TABLE IF NOT EXISTS hospital_documents (
    id INT AUTO_INCREMENT PRIMARY KEY,
    hospital_id INT NOT NULL,
    document_type VARCHAR(100) NOT NULL,
    original_filename VARCHAR(255) NOT NULL,
    stored_filename VARCHAR(255) NOT NULL,
    file_size INT NOT NULL DEFAULT 0,
    uploaded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_hospital_docs_hospital FOREIGN KEY (hospital_id) REFERENCES hospitals(id) ON DELETE CASCADE,
    INDEX idx_hospital_docs_hospital (hospital_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Medical Specializations Master Table
CREATE TABLE IF NOT EXISTS specializations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL UNIQUE,
    name_ta VARCHAR(160) NOT NULL,
    description VARCHAR(300) NULL,
    icon VARCHAR(60) NOT NULL DEFAULT 'bi-heart-pulse'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. Hospital Facilities Master Table
CREATE TABLE IF NOT EXISTS facilities (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL UNIQUE,
    name_ta VARCHAR(160) NOT NULL,
    category VARCHAR(80) NOT NULL DEFAULT 'General',
    icon VARCHAR(60) NOT NULL DEFAULT 'bi-building-check'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. Hospital <-> Facilities (Many-to-Many)
CREATE TABLE IF NOT EXISTS hospital_facilities (
    hospital_id INT NOT NULL,
    facility_id INT NOT NULL,
    PRIMARY KEY (hospital_id, facility_id),
    CONSTRAINT fk_hf_hospital FOREIGN KEY (hospital_id) REFERENCES hospitals(id) ON DELETE CASCADE,
    CONSTRAINT fk_hf_facility FOREIGN KEY (facility_id) REFERENCES facilities(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. Hospital <-> Specializations (Many-to-Many)
CREATE TABLE IF NOT EXISTS hospital_specializations (
    hospital_id INT NOT NULL,
    specialization_id INT NOT NULL,
    PRIMARY KEY (hospital_id, specialization_id),
    CONSTRAINT fk_hs_hospital FOREIGN KEY (hospital_id) REFERENCES hospitals(id) ON DELETE CASCADE,
    CONSTRAINT fk_hs_spec FOREIGN KEY (specialization_id) REFERENCES specializations(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 8. Doctors (Reusable profiles across multiple hospitals)
CREATE TABLE IF NOT EXISTS doctors (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    qualification VARCHAR(150) NOT NULL,
    specialization_id INT NOT NULL,
    medical_council_reg_no VARCHAR(100) NOT NULL UNIQUE,
    experience_years INT NOT NULL DEFAULT 0,
    bio TEXT NULL,
    verification_status ENUM('pending', 'approved', 'rejected') NOT NULL DEFAULT 'pending',
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    is_demo TINYINT(1) NOT NULL DEFAULT 0,
    created_by_hospital_id INT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_doctors_spec FOREIGN KEY (specialization_id) REFERENCES specializations(id),
    CONSTRAINT fk_doctors_creator_hospital FOREIGN KEY (created_by_hospital_id) REFERENCES hospitals(id) ON DELETE SET NULL,
    INDEX idx_doctors_spec (specialization_id),
    INDEX idx_doctors_status (verification_status, is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 9. Doctor <-> Hospitals Association (Consultation timings & availability per hospital)
CREATE TABLE IF NOT EXISTS doctor_hospitals (
    id INT AUTO_INCREMENT PRIMARY KEY,
    doctor_id INT NOT NULL,
    hospital_id INT NOT NULL,
    consultation_timings VARCHAR(160) NOT NULL,
    consultation_days VARCHAR(120) NOT NULL DEFAULT 'Mon - Sat',
    department VARCHAR(120) NULL,
    availability_status ENUM('available', 'on_leave', 'unavailable') NOT NULL DEFAULT 'available',
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_doctor_hospital (doctor_id, hospital_id),
    CONSTRAINT fk_dh_doctor FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE CASCADE,
    CONSTRAINT fk_dh_hospital FOREIGN KEY (hospital_id) REFERENCES hospitals(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 10. Patients (Minimal privacy-first profile)
CREATE TABLE IF NOT EXISTS patients (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    district VARCHAR(100) NULL,
    preferred_language ENUM('en', 'ta') NOT NULL DEFAULT 'en',
    privacy_consent TINYINT(1) NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_patients_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 11. Verification Records (Admin Audit Trail for Hospitals and Doctors)
CREATE TABLE IF NOT EXISTS verification_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    entity_type ENUM('hospital', 'doctor') NOT NULL,
    entity_id INT NOT NULL,
    admin_user_id INT NULL,
    action ENUM('pending', 'approved', 'rejected', 'suspended', 'reactivated') NOT NULL,
    remarks VARCHAR(500) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_vr_admin FOREIGN KEY (admin_user_id) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_vr_entity (entity_type, entity_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 12. Contact Inquiries (Stores messages submitted on Contact page)
CREATE TABLE IF NOT EXISTS contact_inquiries (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    email VARCHAR(190) NOT NULL,
    district VARCHAR(100) NULL,
    subject VARCHAR(200) NOT NULL,
    message TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
