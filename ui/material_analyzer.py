# -*- coding: utf-8 -*-
"""
Material Color Analyzer & Dual-Energy X-Ray Filter Engine
Phân tích màu sắc vật liệu trong ảnh X-quang an ninh hai mức năng lượng (Dual-Energy X-Ray)
dựa trên số nguyên tử hiệu dụng (Z_eff) và độ hấp thụ tia X.

Nguyên lý mã hóa màu Dual-Energy X-Ray (Chuẩn Smiths Detection / Rapiscan):
  - Cam / Nâu (Organic, Z_eff < 10): Chất nổ, ma túy, nhựa, chất lỏng, gỗ, vải, thực phẩm
  - Xanh lá (Inorganic / Mixed, 10 <= Z_eff < 20): Nhôm, thủy tinh, muối, gốm, pin
  - Xanh lam / Đen đậm (Heavy Metal, Z_eff >= 20): Sắt, thép, đồng, chì, vũ khí kim loại
"""

from dataclasses import dataclass
from typing import Tuple, Optional
import cv2
import numpy as np
from PyQt5.QtGui import QImage, QPixmap


# Danh sách các chế độ lọc màu (Mã nội bộ, Ký hiệu ngắn, Tên nút trên giao diện, Màu sắc, Gợi ý khi rê chuột)
FILTER_MODES = [
    ("original",        "1", "Ảnh gốc",                  "#2563EB", "Hiển thị ảnh X-quang màu gốc"),
    ("organic_strip",   "2", "Chất hữu cơ (Cam)",        "#D97706", "Giữ lại dải màu cam của nhựa, chất lỏng, thực phẩm, chất nổ"),
    ("inorganic_strip", "3", "Hợp kim nhẹ (Xanh lá)",    "#0D9488", "Giữ lại dải màu xanh lá của nhôm, thủy tinh, pin, linh kiện"),
    ("metal_strip",     "4", "Kim loại nặng (Xanh đậm)", "#1D4ED8", "Làm nổi bật các vật bằng sắt, thép, súng, dao, kim loại dày"),
    ("zeff_heatmap",    "5", "Bản đồ mật độ",            "#7C3AED", "Hiển thị mật độ dày/mỏng của vật thể dưới dạng bản đồ nhiệt"),
    ("high_pen",        "6", "Làm rõ vùng tối",          "#475569", "Tăng độ tương phản để nhìn xuyên qua các lớp vật thể chồng nhau"),
]


@dataclass
class MaterialProfile:
    """Thông số phân tích vật liệu từ màu sắc vùng ảnh X-quang (ROI hoặc toàn ảnh)."""
    organic_pct: float = 0.0        # Tỷ lệ % vật liệu hữu cơ (Màu cam/vàng)
    inorganic_pct: float = 0.0      # Tỷ lệ % vật liệu vô cơ/hỗn hợp (Màu xanh lá)
    metal_pct: float = 0.0          # Tỷ lệ % kim loại nặng/cản quang cao (Màu xanh lam/đen)
    estimated_zeff: float = 7.0     # Số nguyên tử hiệu dụng ước lượng (Z_eff)
    density_level: str = "THẤP"     # Mức độ cản quang (THẤP / TRUNG BÌNH / CAO / RẤT CAO)
    dominant_material: str = "Hữu cơ (Organic)"
    material_tag: str = "ORG"
    material_color: str = "#E65100"


class MaterialAnalyzer:
    """
    Bộ xử lý phân tích vật liệu theo màu sắc và áp dụng các bộ lọc chuyên dụng
    cho ảnh X-quang an ninh hàng không.
    """

    @staticmethod
    def _create_material_masks(bgr_img: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """
        Tạo các mặt nạ (mask) phân tách 3 nhóm vật liệu chính từ ảnh BGR X-quang:
          - fg_mask: Mặt nạ vùng vật thể (loại bỏ nền trắng sáng của ảnh X-quang)
          - organic_mask: Vật liệu hữu cơ (Cam / Vàng nâu)
          - inorganic_mask: Vật liệu vô cơ / Hỗn hợp (Xanh lá)
          - metal_mask: Kim loại nặng (Xanh dương đậm / Tím / Vùng tối cản quang mạnh)
        """
        hsv = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2HSV)
        h = hsv[:, :, 0]   # 0..179 trong OpenCV
        s = hsv[:, :, 1]   # 0..255
        v = hsv[:, :, 2]   # 0..255

        # Loại bỏ nền trắng/xám nhạt (vùng không có hành lý)
        fg_mask = ~((v > 232) & (s < 28))

        # 1. Vùng cản quang cực mạnh (Opaque / Very Dark Metal: tia X bị chặn gần hết -> đen/xám đậm)
        dark_metal_mask = fg_mask & (v < 90)

        # 2. Vùng Kim loại màu Xanh lam / Lục đậm / Tím (Hue: 62..164 hoặc vùng kim loại cản quang vừa V < 145)
        blue_metal_mask = fg_mask & (
            ((h >= 62) & (h <= 164) & (s >= 22) & (v >= 40)) |
            ((h >= 34) & (h < 62) & (s >= 110) & (v < 145))
        )
        metal_mask = dark_metal_mask | blue_metal_mask

        # 3. Vùng Hữu cơ - Màu Cam / Đỏ cam / Vàng nâu (Hue: 0..28 hoặc 165..179)
        organic_hue = ((h >= 0) & (h <= 28)) | (h >= 165)
        organic_mask = fg_mask & (~metal_mask) & organic_hue & (s >= 28) & (v >= 50)

        # 4. Vùng Vô cơ / Kim loại nhẹ - Màu Xanh lá sáng (Hue: 29..61)
        inorganic_hue = (h >= 29) & (h <= 61)
        inorganic_mask = fg_mask & (~metal_mask) & inorganic_hue & (s >= 22) & (v >= 45)

        # Các pixel vật thể còn lại (xám trung tính): phân bổ dựa theo độ tối (độ hấp thụ)
        unassigned = fg_mask & (~metal_mask) & (~organic_mask) & (~inorganic_mask)
        metal_mask = metal_mask | (unassigned & (v < 115))
        inorganic_mask = inorganic_mask | (unassigned & (v >= 115) & (v < 175))
        organic_mask = organic_mask | (unassigned & (v >= 175))

        return fg_mask, organic_mask, inorganic_mask, metal_mask

    @classmethod
    def analyze_region(cls, bgr_img: np.ndarray,
                       bbox: Optional[Tuple[int, int, int, int]] = None,
                       item_label: str = "") -> MaterialProfile:
        """
        Phân tích thành phần vật liệu trong một vùng Bounding Box (hoặc toàn bộ ảnh nếu bbox=None).
        """
        if bgr_img is None or bgr_img.size == 0:
            return MaterialProfile()

        img_h, img_w = bgr_img.shape[:2]
        if bbox is not None:
            x1, y1, x2, y2 = bbox
            x1 = max(0, min(img_w - 1, int(x1)))
            y1 = max(0, min(img_h - 1, int(y1)))
            x2 = max(x1 + 1, min(img_w, int(x2)))
            y2 = max(y1 + 1, min(img_h, int(y2)))
            roi = bgr_img[y1:y2, x1:x2]
        else:
            roi = bgr_img

        if roi.size == 0:
            return MaterialProfile()

        fg_mask, org_mask, inorg_mask, met_mask = cls._create_material_masks(roi)
        total_fg = int(np.count_nonzero(fg_mask))

        if total_fg < 10:
            return MaterialProfile(
                organic_pct=100.0, inorganic_pct=0.0, metal_pct=0.0,
                estimated_zeff=7.2, density_level="THẤP",
                dominant_material="Hữu cơ (Organic)",
                material_tag="ORG",
                material_color="#E65100"
            )

        org_count = int(np.count_nonzero(org_mask))
        inorg_count = int(np.count_nonzero(inorg_mask))
        met_count = int(np.count_nonzero(met_mask))

        total = max(org_count + inorg_count + met_count, 1)
        org_pct = round(org_count * 100.0 / total, 1)
        inorg_pct = round(inorg_count * 100.0 / total, 1)
        met_pct = round(100.0 - org_pct - inorg_pct, 1)
        met_pct = max(0.0, met_pct)

        # Ước lượng Z_eff trung bình có trọng số:
        # Organic ~ 7.5 (C, N, O), Inorganic/Al ~ 13.5, Heavy Metal (Fe/Cu) ~ 26.5
        zeff = (org_pct * 7.5 + inorg_pct * 13.5 + met_pct * 26.5) / 100.0

        # Độ hấp thụ tia X trung bình
        gray_roi = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        mean_intensity = float(np.mean(gray_roi[fg_mask])) if total_fg > 0 else 200.0
        attenuation = max(0.0, min(100.0, (255.0 - mean_intensity) / 255.0 * 100.0))

        if attenuation >= 65 or met_pct >= 55:
            density = "RẤT CAO"
        elif attenuation >= 45 or met_pct >= 35:
            density = "CAO"
        elif attenuation >= 28 or inorg_pct >= 40:
            density = "TRUNG BÌNH"
        else:
            density = "THẤP"

        metallic_classes = {'Gun', 'Knife', 'Pliers', 'Scissors', 'Wrench', 'Hammer', 'Handcuffs', 'Bullet', 'Baton'}
        if met_pct >= 28.0 or (item_label in metallic_classes and met_pct >= 15.0):
            dom = "Kim loại nặng (Sắt / Thép)"
            tag = "Kim loại"
            color = "#1D4ED8"
        elif inorg_pct >= org_pct and inorg_pct >= met_pct:
            dom = "Vô cơ / Hợp kim nhẹ"
            tag = "Hợp kim nhẹ"
            color = "#0D9488"
        else:
            dom = "Chất hữu cơ"
            tag = "Hữu cơ"
            color = "#D97706"

        return MaterialProfile(
            organic_pct=org_pct,
            inorganic_pct=inorg_pct,
            metal_pct=met_pct,
            estimated_zeff=round(zeff, 1),
            density_level=density,
            dominant_material=dom,
            material_tag=tag,
            material_color=color
        )

    @classmethod
    def apply_filter(cls, bgr_img: np.ndarray, mode: str = "original") -> np.ndarray:
        """
        Áp dụng bộ lọc màu vật liệu lên ảnh BGR X-quang và trả về ảnh BGR đã lọc.
        """
        if bgr_img is None or mode == "original":
            return bgr_img

        fg_mask, org_mask, inorg_mask, met_mask = cls._create_material_masks(bgr_img)

        gray = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2GRAY)
        faded_gray = cv2.addWeighted(gray, 0.50, np.full_like(gray, 238), 0.50, 0)
        faded_bgr = cv2.cvtColor(faded_gray, cv2.COLOR_GRAY2BGR)

        if mode == "organic_strip":
            hsv = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2HSV)
            hsv[:, :, 1] = np.clip(hsv[:, :, 1].astype(np.int32) * 1.35, 0, 255).astype(np.uint8)
            enhanced = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
            out = np.where(org_mask[:, :, None], enhanced, faded_bgr)
            return out

        elif mode == "metal_strip":
            hsv = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2HSV)
            h, s, v = cv2.split(hsv)
            dark_zone = met_mask & (v < 85)
            h = np.where(dark_zone, 112, h)
            s = np.where(met_mask, np.clip(s.astype(np.int32) + 80, 90, 255).astype(np.uint8), s)
            v = np.where(dark_zone, np.clip(v.astype(np.int32) + 35, 45, 220).astype(np.uint8), v)
            enhanced_metal = cv2.cvtColor(cv2.merge([h, s, v]), cv2.COLOR_HSV2BGR)
            out = np.where(met_mask[:, :, None], enhanced_metal, faded_bgr)
            return out

        elif mode == "inorganic_strip":
            hsv = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2HSV)
            hsv[:, :, 1] = np.clip(hsv[:, :, 1].astype(np.int32) * 1.4, 0, 255).astype(np.uint8)
            enhanced = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
            out = np.where(inorg_mask[:, :, None], enhanced, faded_bgr)
            return out

        elif mode == "zeff_heatmap":
            inv_gray = 255 - gray
            clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
            norm_density = clahe.apply(inv_gray)
            heatmap = cv2.applyColorMap(norm_density, cv2.COLORMAP_JET)
            white_bg = np.full_like(bgr_img, 242)
            out = np.where(fg_mask[:, :, None], heatmap, white_bg)
            return out

        elif mode == "high_pen":
            lab = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2LAB)
            l, a, b_ch = cv2.split(lab)
            gamma = 0.72
            lut = np.array([((i / 255.0) ** gamma) * 255 for i in np.arange(0, 256)]).astype("uint8")
            l_bright = cv2.LUT(l, lut)
            clahe = cv2.createCLAHE(clipLimit=3.2, tileGridSize=(8, 8))
            l_clahe = clahe.apply(l_bright)
            merged = cv2.cvtColor(cv2.merge([l_clahe, a, b_ch]), cv2.COLOR_LAB2BGR)
            gaussian = cv2.GaussianBlur(merged, (0, 0), 2.0)
            sharpened = cv2.addWeighted(merged, 1.35, gaussian, -0.35, 0)
            return sharpened

        return bgr_img

    @staticmethod
    def bgr_to_qpixmap(bgr_img: np.ndarray) -> QPixmap:
        """Chuyển đổi ảnh OpenCV BGR numpy array sang PyQt5 QPixmap."""
        if bgr_img is None or bgr_img.size == 0:
            return QPixmap()
        rgb = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        bytes_per_line = ch * w
        qimg = QImage(rgb.data, w, h, bytes_per_line, QImage.Format_RGB888).copy()
        return QPixmap.fromImage(qimg)
