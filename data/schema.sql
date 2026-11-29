-- =============================================================================
-- SecureScan-AI: SQLite Relational Database Schema (3NF)
-- Tệp CSDL: SecureScan-AI/data/securescan.db
-- Quy ước:
--   - Chỉ sử dụng kiểu dữ liệu chuẩn SQLite: INTEGER, TEXT, REAL
--   - Tuyệt đối không lưu ảnh dạng BLOB (chỉ lưu đường dẫn image_path + SHA-256)
--   - Bật kiểm tra khóa ngoại: PRAGMA foreign_keys = ON
-- =============================================================================

PRAGMA foreign_keys = ON;

-- -----------------------------------------------------------------------------
-- 1. Bảng tài khoản nhân viên soi chiếu (operators)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS operators (
    operator_id   TEXT    PRIMARY KEY,
    full_name     TEXT    NOT NULL,
    role          TEXT    NOT NULL DEFAULT 'TSO'
                          CHECK (role IN ('TSO', 'ADMIN')),
    password_hash TEXT    NOT NULL,
    is_active     INTEGER NOT NULL DEFAULT 1
                          CHECK (is_active IN (0, 1)),
    created_at    TEXT    NOT NULL
);

-- -----------------------------------------------------------------------------
-- 2. Bảng phiên / ca soi chiếu (scan_sessions)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS scan_sessions (
    session_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    operator_id  TEXT    NOT NULL,
    lane_code    TEXT    NOT NULL DEFAULT 'T1-L01',
    started_at   TEXT    NOT NULL,
    ended_at     TEXT,
    total_bags   INTEGER NOT NULL DEFAULT 0 CHECK (total_bags >= 0),
    red_count    INTEGER NOT NULL DEFAULT 0 CHECK (red_count >= 0),
    yellow_count INTEGER NOT NULL DEFAULT 0 CHECK (yellow_count >= 0),
    FOREIGN KEY (operator_id)
        REFERENCES operators(operator_id)
        ON DELETE RESTRICT
        ON UPDATE CASCADE
);

-- -----------------------------------------------------------------------------
-- 3. Bảng nhật ký từng kiện hành lý đã soi (scan_records)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS scan_records (
    scan_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id     INTEGER NOT NULL,
    bag_tag        TEXT    NOT NULL DEFAULT '',
    flight_no      TEXT    NOT NULL DEFAULT '',
    image_filename TEXT    NOT NULL,
    scanned_at     TEXT    NOT NULL,
    model_name     TEXT    NOT NULL,
    overall_level  TEXT    NOT NULL
                           CHECK (overall_level IN ('GREEN', 'YELLOW', 'RED')),
    inference_ms   REAL    NOT NULL DEFAULT 0.0
                           CHECK (inference_ms >= 0.0),
    organic_pct    REAL    NOT NULL DEFAULT 0.0
                           CHECK (organic_pct >= 0.0 AND organic_pct <= 100.0),
    inorganic_pct  REAL    NOT NULL DEFAULT 0.0
                           CHECK (inorganic_pct >= 0.0 AND inorganic_pct <= 100.0),
    metal_pct      REAL    NOT NULL DEFAULT 0.0
                           CHECK (metal_pct >= 0.0 AND metal_pct <= 100.0),
    density_level  TEXT    NOT NULL DEFAULT 'THẤP'
                           CHECK (density_level IN ('THẤP', 'TRUNG BÌNH', 'CAO', 'RẤT CAO')),
    image_path     TEXT,
    image_sha256   TEXT,
    is_retained    INTEGER NOT NULL DEFAULT 0
                           CHECK (is_retained IN (0, 1)),
    FOREIGN KEY (session_id)
        REFERENCES scan_sessions(session_id)
        ON DELETE CASCADE
);

-- -----------------------------------------------------------------------------
-- 4. Bảng chi tiết vật thể AI phát hiện trong mỗi kiện (detections)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS detections (
    det_id            INTEGER PRIMARY KEY AUTOINCREMENT,
    scan_id           INTEGER NOT NULL,
    class_name        TEXT    NOT NULL,
    alert_level       TEXT    NOT NULL
                              CHECK (alert_level IN ('YELLOW', 'RED')),
    confidence        REAL    NOT NULL
                              CHECK (confidence >= 0.0 AND confidence <= 1.0),
    x1                INTEGER NOT NULL CHECK (x1 >= 0),
    y1                INTEGER NOT NULL CHECK (y1 >= 0),
    x2                INTEGER NOT NULL CHECK (x2 >= x1),
    y2                INTEGER NOT NULL CHECK (y2 >= y1),
    dominant_material TEXT    NOT NULL DEFAULT '',
    FOREIGN KEY (scan_id)
        REFERENCES scan_records(scan_id)
        ON DELETE CASCADE
);

-- -----------------------------------------------------------------------------
-- 5. Bảng quyết định xử lý của nhân viên soi chiếu (operator_decisions)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS operator_decisions (
    decision_id INTEGER PRIMARY KEY AUTOINCREMENT,
    scan_id     INTEGER NOT NULL,
    operator_id TEXT    NOT NULL,
    action      TEXT    NOT NULL
                        CHECK (action IN ('CLEARED', 'MANUAL_INSPECT', 'CONFISCATED', 'FALSE_ALARM')),
    note        TEXT    NOT NULL DEFAULT '',
    decided_at  TEXT    NOT NULL,
    FOREIGN KEY (scan_id)
        REFERENCES scan_records(scan_id)
        ON DELETE CASCADE,
    FOREIGN KEY (operator_id)
        REFERENCES operators(operator_id)
        ON DELETE RESTRICT
        ON UPDATE CASCADE
);

-- =============================================================================
-- CHỈ MỤC TỐI ƯU TRUY VẤN (INDEXES)
-- =============================================================================
CREATE INDEX IF NOT EXISTS idx_sessions_operator_started
    ON scan_sessions(operator_id, started_at DESC);

CREATE INDEX IF NOT EXISTS idx_records_session_time
    ON scan_records(session_id, scanned_at DESC);

CREATE INDEX IF NOT EXISTS idx_records_level_time
    ON scan_records(overall_level, scanned_at DESC);

CREATE INDEX IF NOT EXISTS idx_records_bag_tag
    ON scan_records(bag_tag);

CREATE INDEX IF NOT EXISTS idx_detections_scan_id
    ON detections(scan_id);

CREATE INDEX IF NOT EXISTS idx_detections_class_level
    ON detections(class_name, alert_level);

CREATE INDEX IF NOT EXISTS idx_decisions_scan_id
    ON operator_decisions(scan_id);

CREATE INDEX IF NOT EXISTS idx_decisions_action_time
    ON operator_decisions(action, decided_at DESC);
