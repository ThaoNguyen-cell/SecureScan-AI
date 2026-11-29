# -*- coding: utf-8 -*-
"""
ui/database.py
Lớp quản lý Cơ sở dữ liệu quan hệ SQLite (5 bảng chuẩn hóa 3NF) cho SecureScan-AI:
  - operators          : Tài khoản & phân quyền nhân viên soi chiếu (TSO / ADMIN)
  - scan_sessions      : Phiên / ca soi chiếu theo làn và nhân viên
  - scan_records       : Nhật ký từng kiện hành lý (metadata + đường dẫn image_path + SHA-256)
  - detections         : Chi tiết từng vật phẩm AI phát hiện (1-N với scan_records)
  - operator_decisions : Quyết định xử lý của nhân viên (Human-in-the-loop & Audit Trail)

Quy ước:
  - Dùng đúng kiểu dữ liệu SQLite (INTEGER, TEXT, REAL).
  - Tuyệt đối không lưu ảnh dạng BLOB; chỉ sao lưu ảnh ca RED/YELLOW hoặc ca bị giữ lại
    ra thư mục data/archive/YYYY-MM-DD/ và lưu đường dẫn tương đối vào cột image_path.
"""

import csv
import hashlib
import hmac
import os
import secrets
import shutil
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional, Tuple


_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_DATA_DIR = os.path.join(_PROJECT_ROOT, "data")
DEFAULT_DB_PATH = os.path.join(DEFAULT_DATA_DIR, "securescan.db")
DEFAULT_SCHEMA_PATH = os.path.join(DEFAULT_DATA_DIR, "schema.sql")
DEFAULT_ARCHIVE_DIR = os.path.join(DEFAULT_DATA_DIR, "archive")


@dataclass
class OperatorInfo:
    operator_id: str
    full_name: str
    role: str  # 'TSO' hoặc 'ADMIN'


def _now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def hash_password(password: str, salt: Optional[str] = None) -> str:
    """Băm mật khẩu bằng SHA-256 kèm salt ngẫu nhiên (định dạng salt$digest)."""
    if salt is None:
        salt = secrets.token_hex(8)
    digest = hashlib.sha256(f"{salt}:{password}".encode("utf-8")).hexdigest()
    return f"{salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Kiểm tra mật khẩu theo thời gian hằng (chống timing attack)."""
    if "$" not in stored_hash:
        return False
    salt, expected = stored_hash.split("$", 1)
    actual = hashlib.sha256(f"{salt}:{password}".encode("utf-8")).hexdigest()
    return hmac.compare_digest(actual, expected)


def compute_file_sha256(file_path: str) -> str:
    """Tính mã băm SHA-256 của tệp ảnh để kiểm tra toàn vẹn bằng chứng."""
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class DatabaseManager:
    """Quản lý kết nối và toàn bộ thao tác CRUD với CSDL SQLite SecureScan-AI."""

    def __init__(
        self,
        db_path: str = DEFAULT_DB_PATH,
        schema_path: str = DEFAULT_SCHEMA_PATH,
        archive_dir: str = DEFAULT_ARCHIVE_DIR,
    ):
        self.db_path = db_path
        self.schema_path = schema_path
        self.data_dir = os.path.dirname(os.path.abspath(db_path))
        self.archive_dir = archive_dir

        os.makedirs(self.data_dir, exist_ok=True)
        os.makedirs(self.archive_dir, exist_ok=True)

        self._init_database()
        self._seed_default_operators()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _init_database(self):
        """Khởi tạo 5 bảng và 8 chỉ mục từ schema.sql."""
        with self._connect() as conn:
            conn.execute("PRAGMA journal_mode = WAL;")
            if os.path.exists(self.schema_path):
                with open(self.schema_path, "r", encoding="utf-8") as f:
                    conn.executescript(f.read())
            else:
                raise FileNotFoundError(f"Không tìm thấy tệp cấu trúc CSDL: {self.schema_path}")

    def _seed_default_operators(self):
        """Tạo sẵn các tài khoản mẫu nếu bảng operators đang trống."""
        with self._connect() as conn:
            cnt = conn.execute("SELECT COUNT(*) FROM operators").fetchone()[0]
            if cnt == 0:
                now = _now_iso()
                defaults = [
                    ("tso01", "Nguyễn Văn An (Nhân viên soi chiếu)", "TSO", hash_password("1234"), 1, now),
                    ("tso02", "Trần Thị Bình (Nhân viên soi chiếu)", "TSO", hash_password("1234"), 1, now),
                    ("admin", "Quản trị viên An ninh", "ADMIN", hash_password("admin123"), 1, now),
                ]
                conn.executemany(
                    """INSERT INTO operators
                       (operator_id, full_name, role, password_hash, is_active, created_at)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    defaults,
                )
                conn.commit()

    # ─────────────────────────────────────────────────────────────
    # 1. Xác thực & Phiên ca trực (operators, scan_sessions)
    # ─────────────────────────────────────────────────────────────

    def authenticate(self, operator_id: str, password: str) -> Optional[OperatorInfo]:
        """Xác thực tài khoản nhân viên. Trả về OperatorInfo nếu hợp lệ, ngược lại None."""
        op_id = (operator_id or "").strip()
        if not op_id or not password:
            return None
        with self._connect() as conn:
            row = conn.execute(
                """SELECT operator_id, full_name, role, password_hash, is_active
                   FROM operators WHERE operator_id = ?""",
                (op_id,),
            ).fetchone()
            if row is None or int(row["is_active"]) != 1:
                return None
            if verify_password(password, row["password_hash"]):
                return OperatorInfo(
                    operator_id=row["operator_id"],
                    full_name=row["full_name"],
                    role=row["role"],
                )
        return None

    def start_session(self, operator_id: str, lane_code: str = "T1-L01") -> int:
        """Mở ca soi chiếu mới và trả về session_id."""
        with self._connect() as conn:
            cur = conn.execute(
                """INSERT INTO scan_sessions (operator_id, lane_code, started_at)
                   VALUES (?, ?, ?)""",
                (operator_id, lane_code, _now_iso()),
            )
            conn.commit()
            return int(cur.lastrowid)

    def end_session(self, session_id: int):
        """Đóng ca soi chiếu hiện tại bằng thời điểm kết thúc."""
        if not session_id:
            return
        with self._connect() as conn:
            conn.execute(
                "UPDATE scan_sessions SET ended_at = ? WHERE session_id = ?",
                (_now_iso(), int(session_id)),
            )
            conn.commit()

    # ─────────────────────────────────────────────────────────────
    # 2. Lưu ảnh cảnh báo (File-based Archive) & Nhật ký lượt quét
    # ─────────────────────────────────────────────────────────────

    def _archive_image(self, source_path: str, bag_tag: str = "") -> Tuple[Optional[str], Optional[str]]:
        """
        Sao lưu ảnh X-quang ra thư mục data/archive/YYYY-MM-DD/ và tính SHA-256.
        Trả về (relative_image_path, sha256_hex).
        """
        if not source_path or not os.path.isfile(source_path):
            return None, None

        day_folder = datetime.now().strftime("%Y-%m-%d")
        dst_dir = os.path.join(self.archive_dir, day_folder)
        os.makedirs(dst_dir, exist_ok=True)

        ts = datetime.now().strftime("%H%M%S_%f")[:10]
        safe_tag = "".join(ch for ch in (bag_tag or "BAG") if ch.isalnum() or ch in ("-", "_"))
        base_name = os.path.basename(source_path)
        dst_name = f"{ts}_{safe_tag}_{base_name}"
        dst_abs = os.path.join(dst_dir, dst_name)

        shutil.copy2(source_path, dst_abs)
        sha256_hex = compute_file_sha256(dst_abs)
        rel_path = os.path.relpath(dst_abs, self.data_dir).replace("\\", "/")
        return rel_path, sha256_hex

    def resolve_archive_path(self, rel_path: Optional[str]) -> Optional[str]:
        """Chuyển đường dẫn tương đối lưu trong DB sang đường dẫn tuyệt đối."""
        if not rel_path:
            return None
        if os.path.isabs(rel_path):
            return rel_path
        return os.path.join(self.data_dir, rel_path)

    def save_scan(
        self,
        session_id: int,
        scan_result,
        bag_info=None,
        model_name: str = "Unknown",
    ) -> int:
        """
        Ghi 1 lượt quét (scan_records + detections) và cập nhật thống kê ca trực.
        Chỉ sao lưu ảnh ra ổ đĩa khi overall_level là RED hoặc YELLOW.
        """
        level_str = scan_result.overall_level.value.upper()
        if level_str not in ("GREEN", "YELLOW", "RED"):
            level_str = "GREEN"

        bag_tag = getattr(bag_info, "bag_tag", "") if bag_info else ""
        flight_no = getattr(bag_info, "flight_no", "") if bag_info else ""
        img_filename = os.path.basename(scan_result.image_path) if scan_result.image_path else ""

        mat = scan_result.baggage_material
        org_pct = float(mat.organic_pct) if mat else 0.0
        ino_pct = float(mat.inorganic_pct) if mat else 0.0
        met_pct = float(mat.metal_pct) if mat else 0.0
        density = mat.density_level if (mat and mat.density_level in ("THẤP", "TRUNG BÌNH", "CAO", "RẤT CAO")) else "THẤP"

        # Chính sách lưu ảnh: chỉ sao lưu các ca RED / YELLOW (không lưu ảnh sạch GREEN)
        rel_img_path: Optional[str] = None
        img_sha256: Optional[str] = None
        if level_str in ("RED", "YELLOW"):
            rel_img_path, img_sha256 = self._archive_image(scan_result.image_path, bag_tag)

        is_retained = 1 if level_str == "RED" else 0
        infer_ms = max(0.0, round(float(scan_result.inference_time_ms), 2))

        with self._connect() as conn:
            cur = conn.execute(
                """INSERT INTO scan_records
                   (session_id, bag_tag, flight_no, image_filename, scanned_at, model_name,
                    overall_level, inference_ms, organic_pct, inorganic_pct, metal_pct,
                    density_level, image_path, image_sha256, is_retained)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    int(session_id),
                    bag_tag,
                    flight_no,
                    img_filename,
                    _now_iso(),
                    model_name,
                    level_str,
                    infer_ms,
                    max(0.0, min(100.0, org_pct)),
                    max(0.0, min(100.0, ino_pct)),
                    max(0.0, min(100.0, met_pct)),
                    density,
                    rel_img_path,
                    img_sha256,
                    is_retained,
                ),
            )
            scan_id = int(cur.lastrowid)

            # Lưu toàn bộ vật thể phát hiện vào bảng detections
            for det in (scan_result.detections or []):
                det_lvl = det.alert_level.value.upper()
                if det_lvl not in ("YELLOW", "RED"):
                    det_lvl = "YELLOW"
                x1, y1, x2, y2 = det.bbox
                x1, y1 = max(0, int(x1)), max(0, int(y1))
                x2, y2 = max(x1, int(x2)), max(y1, int(y2))
                conf = max(0.0, min(1.0, round(float(det.confidence), 4)))
                dom_mat = det.material.dominant_material if det.material else ""
                conn.execute(
                    """INSERT INTO detections
                       (scan_id, class_name, alert_level, confidence, x1, y1, x2, y2, dominant_material)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (scan_id, str(det.label), det_lvl, conf, x1, y1, x2, y2, dom_mat),
                )

            # Cập nhật thống kê tổng hợp của phiên trực
            red_inc = 1 if level_str == "RED" else 0
            yel_inc = 1 if level_str == "YELLOW" else 0
            conn.execute(
                """UPDATE scan_sessions
                   SET total_bags = total_bags + 1,
                       red_count = red_count + ?,
                       yellow_count = yellow_count + ?
                   WHERE session_id = ?""",
                (red_inc, yel_inc, int(session_id)),
            )
            conn.commit()
            return scan_id

    def ensure_image_archived(self, scan_id: int, source_path: str, bag_tag: str = "", retain: bool = True):
        """Nếu nhân viên chủ động giữ lại 1 kiện GREEN, sao lưu ảnh bổ sung và khóa lưu dài hạn."""
        if not scan_id:
            return
        with self._connect() as conn:
            row = conn.execute(
                "SELECT image_path FROM scan_records WHERE scan_id = ?",
                (int(scan_id),),
            ).fetchone()
            if row is None:
                return
            rel_path = row["image_path"]
            if not rel_path and source_path and os.path.isfile(source_path):
                rel_path, sha256_hex = self._archive_image(source_path, bag_tag)
                conn.execute(
                    """UPDATE scan_records
                       SET image_path = ?, image_sha256 = ?, is_retained = ?
                       WHERE scan_id = ?""",
                    (rel_path, sha256_hex, 1 if retain else 0, int(scan_id)),
                )
            elif retain:
                conn.execute(
                    "UPDATE scan_records SET is_retained = 1 WHERE scan_id = ?",
                    (int(scan_id),),
                )
            conn.commit()

    # ─────────────────────────────────────────────────────────────
    # 3. Quyết định xử lý của nhân viên (operator_decisions)
    # ─────────────────────────────────────────────────────────────

    def record_decision(
        self,
        scan_id: int,
        operator_id: str,
        action: str,
        note: str = "",
    ) -> int:
        """Ghi nhận quyết định xử lý của nhân viên (CLEARED / MANUAL_INSPECT / CONFISCATED / FALSE_ALARM)."""
        if action not in ("CLEARED", "MANUAL_INSPECT", "CONFISCATED", "FALSE_ALARM"):
            raise ValueError(f"Hành động không hợp lệ: {action}")
        with self._connect() as conn:
            cur = conn.execute(
                """INSERT INTO operator_decisions (scan_id, operator_id, action, note, decided_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (int(scan_id), operator_id, action, (note or "").strip(), _now_iso()),
            )
            if action in ("MANUAL_INSPECT", "CONFISCATED"):
                conn.execute(
                    "UPDATE scan_records SET is_retained = 1 WHERE scan_id = ?",
                    (int(scan_id),),
                )
            conn.commit()
            return int(cur.lastrowid)

    # ─────────────────────────────────────────────────────────────
    # 4. Truy vấn lịch sử, thống kê & xuất báo cáo CSV
    # ─────────────────────────────────────────────────────────────

    def query_records(
        self,
        level: Optional[str] = None,
        search_text: str = "",
        operator_id: Optional[str] = None,
        role: str = "TSO",
        limit: int = 300,
    ) -> List[Dict]:
        """Truy vấn danh sách lịch sử soi chiếu kèm thông tin ca trực và quyết định gần nhất."""
        where_clauses = []
        params: List = []

        if role != "ADMIN" and operator_id:
            where_clauses.append("s.operator_id = ?")
            params.append(operator_id)

        if level in ("RED", "YELLOW", "GREEN"):
            where_clauses.append("r.overall_level = ?")
            params.append(level)

        q = (search_text or "").strip()
        if q:
            like_q = f"%{q}%"
            where_clauses.append(
                "(r.bag_tag LIKE ? OR r.flight_no LIKE ? OR r.image_filename LIKE ? OR s.operator_id LIKE ?)"
            )
            params.extend([like_q, like_q, like_q, like_q])

        where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

        sql = f"""
            SELECT
                r.scan_id,
                r.session_id,
                s.operator_id,
                o.full_name AS operator_name,
                s.lane_code,
                r.bag_tag,
                r.flight_no,
                r.image_filename,
                r.scanned_at,
                r.model_name,
                r.overall_level,
                r.inference_ms,
                r.organic_pct,
                r.inorganic_pct,
                r.metal_pct,
                r.density_level,
                r.image_path,
                r.image_sha256,
                r.is_retained,
                (SELECT GROUP_CONCAT(d.class_name || ' (' || CAST(ROUND(d.confidence * 100) AS INTEGER) || '%)', ', ')
                 FROM detections d WHERE d.scan_id = r.scan_id) AS detected_summary,
                (SELECT COUNT(*) FROM detections d WHERE d.scan_id = r.scan_id) AS det_count,
                (SELECT od.action FROM operator_decisions od
                 WHERE od.scan_id = r.scan_id ORDER BY od.decision_id DESC LIMIT 1) AS latest_action,
                (SELECT od.note FROM operator_decisions od
                 WHERE od.scan_id = r.scan_id ORDER BY od.decision_id DESC LIMIT 1) AS latest_note
            FROM scan_records r
            JOIN scan_sessions s ON r.session_id = s.session_id
            JOIN operators o ON s.operator_id = o.operator_id
            {where_sql}
            ORDER BY r.scan_id DESC
            LIMIT ?
        """
        params.append(int(limit))

        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [dict(row) for row in rows]

    def get_detections(self, scan_id: int) -> List[Dict]:
        """Lấy danh sách chi tiết vật thể AI phát hiện cho 1 scan_id."""
        with self._connect() as conn:
            rows = conn.execute(
                """SELECT det_id, class_name, alert_level, confidence, x1, y1, x2, y2, dominant_material
                   FROM detections WHERE scan_id = ? ORDER BY confidence DESC""",
                (int(scan_id),),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_decisions(self, scan_id: int) -> List[Dict]:
        """Lấy lịch sử các quyết định xử lý của nhân viên cho 1 scan_id."""
        with self._connect() as conn:
            rows = conn.execute(
                """SELECT decision_id, operator_id, action, note, decided_at
                   FROM operator_decisions WHERE scan_id = ? ORDER BY decision_id DESC""",
                (int(scan_id),),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_summary_stats(self, operator_id: Optional[str] = None, role: str = "TSO") -> Dict[str, int]:
        """Thống kê tổng số kiện theo 3 mức cảnh báo."""
        where_sql = ""
        params: List = []
        if role != "ADMIN" and operator_id:
            where_sql = "WHERE s.operator_id = ?"
            params.append(operator_id)

        sql = f"""
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN r.overall_level = 'RED' THEN 1 ELSE 0 END) AS red,
                SUM(CASE WHEN r.overall_level = 'YELLOW' THEN 1 ELSE 0 END) AS yellow,
                SUM(CASE WHEN r.overall_level = 'GREEN' THEN 1 ELSE 0 END) AS green
            FROM scan_records r
            JOIN scan_sessions s ON r.session_id = s.session_id
            {where_sql}
        """
        with self._connect() as conn:
            row = conn.execute(sql, params).fetchone()
            return {
                "total": int(row["total"] or 0),
                "red": int(row["red"] or 0),
                "yellow": int(row["yellow"] or 0),
                "green": int(row["green"] or 0),
            }

    @staticmethod
    def export_to_csv(filepath: str, records: List[Dict]):
        """Xuất danh sách lịch sử soi chiếu ra tệp CSV chuẩn UTF-8 BOM (mở đẹp trên Excel)."""
        fieldnames = [
            "scan_id", "scanned_at", "lane_code", "operator_id", "bag_tag",
            "flight_no", "image_filename", "model_name", "overall_level",
            "inference_ms", "detected_summary", "organic_pct", "inorganic_pct",
            "metal_pct", "density_level", "latest_action", "latest_note",
            "image_path", "image_sha256",
        ]
        with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()
            for rec in records:
                writer.writerow(rec)
