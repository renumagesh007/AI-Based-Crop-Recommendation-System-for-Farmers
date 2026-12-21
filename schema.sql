-- =============================================================================
-- AI-Based Smart Agriculture and Crop Recommendation System for Farmers
-- Normalized MySQL Database Schema (InnoDB, UTF8MB4)
-- =============================================================================

CREATE DATABASE IF NOT EXISTS smart_agriculture_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE smart_agriculture_db;

-- 1. Users Table
CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('farmer', 'admin') NOT NULL DEFAULT 'farmer',
    preferred_language ENUM('en', 'ta') NOT NULL DEFAULT 'en',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_users_email (email),
    INDEX idx_users_role (role)
) ENGINE=InnoDB;

-- 2. Farmer Profiles Table
CREATE TABLE IF NOT EXISTS farmer_profiles (
    profile_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    phone VARCHAR(25),
    state VARCHAR(80),
    district VARCHAR(80),
    village VARCHAR(100),
    farm_size_hectares DECIMAL(8, 2) DEFAULT 1.00,
    primary_soil_type VARCHAR(50),
    irrigation_source VARCHAR(60),
    preferred_crops VARCHAR(255),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_farmer_profile_user
        FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

-- 3. Password Reset Tokens (Forgot Password Workflow)
CREATE TABLE IF NOT EXISTS password_reset_tokens (
    token_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    token VARCHAR(128) NOT NULL UNIQUE,
    expires_at DATETIME NOT NULL,
    used BOOLEAN NOT NULL DEFAULT FALSE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_reset_user
        FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

-- 4. Soil Records Table
CREATE TABLE IF NOT EXISTS soil_records (
    soil_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    nitrogen DECIMAL(6, 2) NOT NULL,
    phosphorus DECIMAL(6, 2) NOT NULL,
    potassium DECIMAL(6, 2) NOT NULL,
    ph DECIMAL(4, 2) NOT NULL,
    soil_type VARCHAR(50) NOT NULL,
    soil_health_score DECIMAL(5, 2),
    health_status VARCHAR(40),
    suitability_notes TEXT,
    recorded_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_soil_user
        FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE CASCADE,
    INDEX idx_soil_user_date (user_id, recorded_at)
) ENGINE=InnoDB;

-- 5. Weather Records Table
CREATE TABLE IF NOT EXISTS weather_records (
    weather_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    location_name VARCHAR(120) NOT NULL,
    temperature DECIMAL(5, 2) NOT NULL,
    humidity DECIMAL(5, 2) NOT NULL,
    rainfall DECIMAL(7, 2) NOT NULL,
    weather_condition VARCHAR(80),
    data_source ENUM('live_api', 'manual', 'sample') NOT NULL DEFAULT 'manual',
    advisory_summary TEXT,
    recorded_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_weather_user
        FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE CASCADE,
    INDEX idx_weather_user_date (user_id, recorded_at)
) ENGINE=InnoDB;

-- 6. Crop Details Master Table
CREATE TABLE IF NOT EXISTS crop_details (
    crop_id INT AUTO_INCREMENT PRIMARY KEY,
    crop_name VARCHAR(80) NOT NULL UNIQUE,
    tamil_name VARCHAR(120),
    category VARCHAR(60) NOT NULL,
    ideal_soil_types VARCHAR(150) NOT NULL,
    ideal_ph_min DECIMAL(4, 2) NOT NULL,
    ideal_ph_max DECIMAL(4, 2) NOT NULL,
    ideal_temp_min DECIMAL(5, 2) NOT NULL,
    ideal_temp_max DECIMAL(5, 2) NOT NULL,
    ideal_rainfall_min DECIMAL(7, 2) NOT NULL,
    ideal_rainfall_max DECIMAL(7, 2) NOT NULL,
    water_requirement_level ENUM('Low', 'Medium', 'High') NOT NULL DEFAULT 'Medium',
    water_requirement_mm VARCHAR(60),
    growing_duration_days INT NOT NULL,
    sowing_season VARCHAR(100),
    harvesting_season VARCHAR(100),
    estimated_cost_per_hectare_inr INT,
    description TEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 7. Crop Recommendations Table
CREATE TABLE IF NOT EXISTS crop_recommendations (
    recommendation_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    soil_id INT NULL,
    weather_id INT NULL,
    nitrogen DECIMAL(6, 2) NOT NULL,
    phosphorus DECIMAL(6, 2) NOT NULL,
    potassium DECIMAL(6, 2) NOT NULL,
    temperature DECIMAL(5, 2) NOT NULL,
    humidity DECIMAL(5, 2) NOT NULL,
    ph DECIMAL(4, 2) NOT NULL,
    rainfall DECIMAL(7, 2) NOT NULL,
    predicted_crop VARCHAR(80) NOT NULL,
    confidence_score DECIMAL(5, 2) NOT NULL,
    top_predictions_json TEXT,
    model_name VARCHAR(80) NOT NULL DEFAULT 'RandomForestClassifier',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_crop_rec_user
        FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_crop_rec_soil
        FOREIGN KEY (soil_id) REFERENCES soil_records(soil_id)
        ON DELETE SET NULL,
    CONSTRAINT fk_crop_rec_weather
        FOREIGN KEY (weather_id) REFERENCES weather_records(weather_id)
        ON DELETE SET NULL,
    INDEX idx_crop_rec_user_date (user_id, created_at)
) ENGINE=InnoDB;

-- 8. Fertilizer Recommendations Table
CREATE TABLE IF NOT EXISTS fertilizer_recommendations (
    fert_rec_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    soil_id INT NULL,
    crop_name VARCHAR(80),
    nitrogen DECIMAL(6, 2) NOT NULL,
    phosphorus DECIMAL(6, 2) NOT NULL,
    potassium DECIMAL(6, 2) NOT NULL,
    ph DECIMAL(4, 2) NOT NULL,
    deficiencies_detected VARCHAR(255) NOT NULL,
    recommended_fertilizers TEXT NOT NULL,
    explanation TEXT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_fert_user
        FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_fert_soil
        FOREIGN KEY (soil_id) REFERENCES soil_records(soil_id)
        ON DELETE SET NULL
) ENGINE=InnoDB;

-- 9. Disease Detection Records Table
CREATE TABLE IF NOT EXISTS disease_detection_records (
    detection_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    crop_type VARCHAR(80),
    image_filename VARCHAR(255) NOT NULL,
    model_available BOOLEAN NOT NULL DEFAULT FALSE,
    detected_disease VARCHAR(150),
    confidence_score DECIMAL(5, 2),
    preventive_guidance TEXT,
    status_message VARCHAR(255) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_disease_user
        FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

-- 10. Yield Predictions Table
CREATE TABLE IF NOT EXISTS yield_predictions (
    yield_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    crop_name VARCHAR(80) NOT NULL,
    season VARCHAR(50) NOT NULL,
    state_region VARCHAR(80) NOT NULL,
    area_hectares DECIMAL(8, 2) NOT NULL,
    annual_rainfall_mm DECIMAL(8, 2) NOT NULL,
    fertilizer_kg_per_ha DECIMAL(8, 2) NOT NULL,
    pesticide_kg_per_ha DECIMAL(8, 2) NOT NULL,
    predicted_yield_t_per_ha DECIMAL(8, 3) NOT NULL,
    estimated_total_tonnes DECIMAL(10, 3) NOT NULL,
    model_name VARCHAR(80) NOT NULL DEFAULT 'RandomForestRegressor',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_yield_user
        FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

-- 11. Market Prices Table
CREATE TABLE IF NOT EXISTS market_prices (
    price_id INT AUTO_INCREMENT PRIMARY KEY,
    crop_name VARCHAR(80) NOT NULL,
    market_name VARCHAR(120) NOT NULL,
    state VARCHAR(80) NOT NULL,
    price_per_quintal_inr DECIMAL(10, 2) NOT NULL,
    min_price_inr DECIMAL(10, 2),
    max_price_inr DECIMAL(10, 2),
    price_date DATE NOT NULL,
    data_source ENUM('verified_api', 'sample') NOT NULL DEFAULT 'sample',
    INDEX idx_market_crop_date (crop_name, price_date)
) ENGINE=InnoDB;

-- 12. Crop Calendar Table
CREATE TABLE IF NOT EXISTS crop_calendar (
    calendar_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    crop_name VARCHAR(80) NOT NULL,
    field_name VARCHAR(100) NOT NULL,
    sowing_date DATE NOT NULL,
    expected_harvest_date DATE NOT NULL,
    current_stage VARCHAR(80) NOT NULL DEFAULT 'Land Preparation & Sowing',
    reminder_note VARCHAR(255),
    is_completed BOOLEAN NOT NULL DEFAULT FALSE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_calendar_user
        FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

-- 13. Notifications Table
CREATE TABLE IF NOT EXISTS notifications (
    notification_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    title VARCHAR(150) NOT NULL,
    message TEXT NOT NULL,
    category ENUM('weather', 'calendar', 'recommendation', 'system') NOT NULL DEFAULT 'system',
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_notif_user
        FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE CASCADE,
    INDEX idx_notif_user_read (user_id, is_read)
) ENGINE=InnoDB;

-- 14. Recommendation History Table
CREATE TABLE IF NOT EXISTS recommendation_history (
    history_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    module_name VARCHAR(80) NOT NULL,
    summary_title VARCHAR(150) NOT NULL,
    input_summary TEXT,
    output_summary TEXT NOT NULL,
    reference_id INT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_history_user
        FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE CASCADE,
    INDEX idx_history_user_date (user_id, created_at)
) ENGINE=InnoDB;

-- 15. System Modules Management (Admin Control)
CREATE TABLE IF NOT EXISTS system_modules (
    module_id INT AUTO_INCREMENT PRIMARY KEY,
    module_key VARCHAR(60) NOT NULL UNIQUE,
    display_name VARCHAR(100) NOT NULL,
    description VARCHAR(255),
    is_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;
