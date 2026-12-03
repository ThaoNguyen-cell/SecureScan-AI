# -*- coding: utf-8 -*-
"""
ui/conveyor_canvas.py
Khung hiển thị ảnh X-quang và băng chuyền trượt liên tục (XRayCanvas).
Mô phỏng màn hình máy soi hành lý sân bay thực tế (Phương án A):
  - Toàn bộ vùng hiển thị là khung monitor X-quang liền mạch.
  - Các kiện hành lý nối tiếp nhau trôi mượt từ TRÁI sang PHẢI (hoặc đảo chiều khi Lùi lại).
  - Tại cùng một thời điểm có thể quan sát vali phía trước đi ra mép phải,
    vali chính ở giữa màn hình và vali tiếp theo tiến vào từ mép trái.
  - Hỗ trợ 2 chế độ:
      * 'demo' (Đối chiếu): Khung Nhãn mẫu (nét đứt xanh) + Khung Dự đoán AI (nét liền đỏ/cam).
      * 'real' (Thực tế)  : Chỉ hiển thị khung do mô hình nhận diện.
"""

import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
from PyQt5.QtWidgets import QWidget, QSizePolicy
from PyQt5.QtCore import Qt, QTimer, QElapsedTimer, QRect, QPoint, pyqtSignal
from PyQt5.QtGui import (
    QColor, QPixmap, QPainter, QPen, QLinearGradient, QPainterPath
)

from ui.config import (
    BELT_TICK_MS, BELT_SPEED_PX_PER_SEC, BELT_BAG_GAP_RATIO, BELT_BAG_WIDTH_RATIO,
    DATASET_CLASS_NAMES, get_vn_name, px_font
)
from ui.detection_engine import AlertLevel, ScanResult
from ui.material_analyzer import MaterialAnalyzer
from ui.passenger_tv_window import HeldBaggageItem, get_baggage_tag_info


# Màu nền monitor khớp với nền ảnh X-quang sau khi qua từng bộ lọc màu vật liệu
# giúp xóa ranh giới khung ảnh chữ nhật, tạo dải soi chiếu X-quang liền mạch.
_MONITOR_BG_BY_FILTER: Dict[str, str] = {
    "original":        "#FFFFFF",
    "organic_strip":   "#F7F7F7",
    "inorganic_strip": "#F7F7F7",
    "metal_strip":     "#F7F7F7",
    "zeff_heatmap":    "#F2F2F2",
    "high_pen":        "#FFFFFF",
}

_MAX_RETAINED_BAGS = 50   # Giữ tối đa 50 kiện gần nhất để hỗ trợ đảo chiều mượt & tiết kiệm RAM
_BELT_HEIGHT_PX    = 40   # Chiều cao thanh băng chuyền đồng bộ ở đáy màn hình
_TAG_STRIP_H_PX    = 30   # Khoảng trống phía dưới mỗi vali để gắn thẻ mã hành lý nhỏ gọn
_TOP_SAFE_MARGIN_PX = 38  # Lề trên tránh thẻ trạng thái góc trên trái đè lên vali cao


@dataclass
class BeltBag:
    """Biểu diễn một kiện hành lý đang di chuyển trên băng chuyền X-quang."""
    uid: int
    queue_idx: int
    path: str
    bag_info: HeldBaggageItem
    belt_x: float
    w: int
    h: int
    orig_w: int
    orig_h: int
    raw_bgr: Optional[np.ndarray] = None
    pix: Optional[QPixmap] = None
    pix_filter_mode: str = "original"
    gt_boxes: List[dict] = field(default_factory=list)
    result: Optional[ScanResult] = None
    inference_requested: bool = False
    inspected: bool = False
    red_handled: bool = False
    scan_id: Optional[int] = None
    decision: Optional[str] = None  # None | 'MANUAL_INSPECT' | 'CLEARED'


class XRayCanvas(QWidget):
    """
    Màn hình soi chiếu X-quang băng chuyền trượt liên tục (Trái → Phải).
    """

    # Yêu cầu chạy nhận diện AI ngầm cho một kiện hành lý mới nạp trước trên băng chuyền
    bag_needs_inference = pyqtSignal(int, str)
    # Thông báo khi kiện hành lý đang được chọn/trọng tâm (ở giữa hoặc vừa click) thay đổi
    active_bag_changed = pyqtSignal(object)
    # Thông báo ĐÚNG 1 LẦN khi một kiện đi qua vùng soi chiếu trung tâm và đã có kết quả AI
    bag_inspected = pyqtSignal(object)
    # Thông báo khi băng chuyền lùi về tới điểm giới hạn đầu băng chuyền và tự dừng
    reverse_limit_reached = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(420)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMouseTracking(True)

        self._queue: List[str] = []
        self._next_queue_idx: int = 0
        self._next_uid: int = 1
        self._first_uid: Optional[int] = None

        self._bags: List[BeltBag] = []
        self._bags_by_uid: Dict[int, BeltBag] = {}

        self._filter_mode: str = "original"
        self._display_mode: str = "demo"
        self._speed_mult: float = 1.0

        # Trạng thái chuyển động băng chuyền: +1 (Trái->Phải), -1 (Lùi Phải->Trái), 0 (Dừng)
        self._direction: int = 0
        self._scroll_x: float = 0.0
        self._emergency_stopped: bool = False

        self._active_bag_uid: Optional[int] = None
        self._manual_focus_uid: Optional[int] = None
        self._last_size: Tuple[int, int] = (self.width(), self.height())

        # Bộ đếm thời gian mượt theo delta-time (~60 FPS)
        self._elapsed = QElapsedTimer()
        self._anim_timer = QTimer(self)
        self._anim_timer.setInterval(BELT_TICK_MS)
        self._anim_timer.timeout.connect(self._tick)

    # ─────────────────────────────────────────────────────────
    # Thuộc tính & hàm điều khiển công khai
    # ─────────────────────────────────────────────────────────

    @property
    def display_mode(self) -> str:
        return self._display_mode

    @property
    def direction(self) -> int:
        return self._direction

    @property
    def is_running(self) -> bool:
        return self._direction != 0

    def get_active_bag(self) -> Optional[BeltBag]:
        if self._active_bag_uid is None:
            return None
        return self._bags_by_uid.get(self._active_bag_uid)

    def get_visible_and_buffered_bags(self) -> List[BeltBag]:
        """Trả về danh sách các kiện đang có mặt trong vùng màn hình và bộ đệm nạp trước."""
        W = max(self.width(), 680)
        slot_w, _, gap = self._layout_metrics()
        left_lim = -(slot_w * 2 + gap * 2)
        right_lim = W + slot_w
        out = []
        for bag in self._bags:
            sx = bag.belt_x + self._scroll_x
            if sx + bag.w >= left_lim and sx <= right_lim:
                out.append(bag)
        return out

    def set_speed(self, mult: float):
        """Cập nhật hệ số tốc độ băng chuyền (0.5x, 1x, 2x)."""
        self._speed_mult = max(0.2, float(mult))

    def set_filter_mode(self, mode: str):
        """Đổi bộ lọc màu vật liệu áp dụng đồng thời lên toàn bộ vali đang hiển thị."""
        if mode == self._filter_mode:
            return
        self._filter_mode = mode
        for bag in self._bags:
            if bag.raw_bgr is not None:
                self._rebuild_bag_pixmap(bag)
        self.update()

    def set_display_mode(self, mode: str):
        """Đổi giữa chế độ 'demo' (Đối chiếu 2 khung) và 'real' (Thực tế 1 khung)."""
        if mode in ("demo", "real"):
            self._display_mode = mode
            self.update()

    def set_image_queue(self, paths: List[str]):
        """Nạp danh sách ảnh mới vào băng chuyền và đặt lại trạng thái ban đầu."""
        self.pause(emergency=False)
        self._queue = list(paths)
        self._next_queue_idx = 0
        self._first_uid = None
        self._bags.clear()
        self._bags_by_uid.clear()
        self._scroll_x = 0.0
        self._active_bag_uid = None
        self._manual_focus_uid = None
        self._emergency_stopped = False
        self.active_bag_changed.emit(None)
        self.update()

    def clear(self):
        """Xóa toàn bộ ảnh trên băng chuyền."""
        self.set_image_queue([])

    def start_forward(self):
        """Khởi động / tiếp tục băng chuyền chạy từ TRÁI sang PHẢI."""
        if not self._queue:
            return

        self._emergency_stopped = False
        self._manual_focus_uid = None

        if not self._bags:
            self._spawn_initial_bags()
        else:
            self._ensure_lookahead_bags()

        self._direction = 1
        self._elapsed.start()
        if not self._anim_timer.isActive():
            self._anim_timer.start()
        self.update()

    def start_reverse(self) -> bool:
        """Đảo chiều băng chuyền chạy ngược từ PHẢI sang TRÁI để xem lại hành lý vừa qua."""
        if not self._bags:
            return False

        self._emergency_stopped = False
        self._manual_focus_uid = None

        # Nếu đã ở sát đầu băng chuyền rồi thì không cần lùi tiếp
        min_scroll = self._compute_min_scroll_x()
        if self._scroll_x <= min_scroll + 1.0:
            self.update()
            return False

        self._direction = -1
        self._elapsed.start()
        if not self._anim_timer.isActive():
            self._anim_timer.start()
        self.update()
        return True

    def pause(self, emergency: bool = False):
        """Tạm dừng băng chuyền tại đúng vị trí hiện tại."""
        self._direction = 0
        self._emergency_stopped = emergency
        self._anim_timer.stop()
        self.update()

    def mark_bag_decision(self, uid: int, decision: str):
        """Gắn trạng thái quyết định của nhân viên lên kiện hành lý trên băng chuyền."""
        bag = self._bags_by_uid.get(uid)
        if bag is None:
            return
        bag.decision = decision
        if bag.result is not None and bag.result.overall_level == AlertLevel.RED:
            bag.red_handled = True
        self.update()

    def apply_inference_result(self, uid: int, result: ScanResult):
        """Cập nhật kết quả nhận diện AI (từ luồng nền) cho đúng kiện hành lý."""
        bag = self._bags_by_uid.get(uid)
        if bag is None:
            return

        bag.result = result

        # Nếu đây là kiện đang được chọn/focus thì cập nhật ngay cột phải
        if self._active_bag_uid == uid:
            self.active_bag_changed.emit(bag)

        # Trường hợp AI trả về trễ hơn lúc vali đã qua tâm màn hình nhưng vẫn còn trong khung:
        # vẫn kích hoạt ghi nhận/cảnh báo ngay lập tức để không bỏ sót vật phẩm cấm.
        W = max(self.width(), 680)
        cx_screen = bag.belt_x + self._scroll_x + bag.w / 2.0
        if (
            self._direction > 0
            and not bag.inspected
            and (W * 0.50) <= cx_screen <= (W * 0.92)
        ):
            self._set_active_bag(bag, manual=False)
            self._trigger_inspection(bag)

        self.update()

    def refresh_bag_result(self, uid: int, result: ScanResult):
        """Cập nhật lại kết quả khi người dùng đổi mô hình AI ngay trên màn hình."""
        bag = self._bags_by_uid.get(uid)
        if bag is None:
            return
        bag.result = result
        if self._active_bag_uid == uid:
            self.active_bag_changed.emit(bag)
        self.update()

    # ─────────────────────────────────────────────────────────
    # Tính toán bố cục & nạp/giải phóng kiện hành lý
    # ─────────────────────────────────────────────────────────

    def _layout_metrics(self) -> Tuple[int, int, int]:
        """
        Tính kích thước khe tối đa (slot_w, slot_h) cho mỗi vali và khoảng cách (gap)
        sao cho trong khung monitor luôn thấy 1 vali trọn ở giữa + 2 phần vali ở mép trái/phải.
        """
        W = max(self.width(), 680)
        view_h = max(self.height() - _BELT_HEIGHT_PX, 320)
        slot_w = max(320, min(int(W * BELT_BAG_WIDTH_RATIO), 760))
        slot_h = max(220, int((view_h - _TAG_STRIP_H_PX - _TOP_SAFE_MARGIN_PX - 14) * 0.92))
        gap = max(68, int(W * BELT_BAG_GAP_RATIO))
        return slot_w, slot_h, gap

    def _fit_dimensions(self, orig_w: int, orig_h: int, slot_w: int, slot_h: int) -> Tuple[int, int]:
        ow = max(orig_w, 1)
        oh = max(orig_h, 1)
        scale = min(slot_w / float(ow), slot_h / float(oh))
        return max(60, int(round(ow * scale))), max(60, int(round(oh * scale)))

    def _create_bag(self, path: str, queue_idx: int, belt_x_right_edge: Optional[float] = None) -> BeltBag:
        """Đọc ảnh, tính kích thước hiển thị và tạo một BeltBag mới."""
        slot_w, slot_h, _ = self._layout_metrics()
        bgr = cv2.imread(path)
        pix: Optional[QPixmap] = None
        if bgr is not None:
            orig_h, orig_w = bgr.shape[:2]
            w, h = self._fit_dimensions(orig_w, orig_h, slot_w, slot_h)
        else:
            raw_pix = QPixmap(path)
            if not raw_pix.isNull():
                orig_w = max(raw_pix.width(), 1)
                orig_h = max(raw_pix.height(), 1)
                w, h = self._fit_dimensions(orig_w, orig_h, slot_w, slot_h)
                pix = raw_pix.scaled(w, h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            else:
                orig_w, orig_h = 640, 480
                w, h = self._fit_dimensions(orig_w, orig_h, slot_w, slot_h)

        if belt_x_right_edge is None:
            # Kiện đầu tiên bắt đầu mớm nhẹ vào mép trái để ngay khi bấm Bắt đầu sẽ thấy trượt vào luôn
            belt_x = -float(w) + 28.0
        else:
            belt_x = belt_x_right_edge - float(w)

        uid = self._next_uid
        self._next_uid += 1
        if self._first_uid is None:
            self._first_uid = uid

        bag = BeltBag(
            uid=uid,
            queue_idx=queue_idx,
            path=path,
            bag_info=get_baggage_tag_info(path),
            belt_x=belt_x,
            w=w,
            h=h,
            orig_w=orig_w,
            orig_h=orig_h,
            raw_bgr=bgr,
            pix=pix,
            pix_filter_mode=self._filter_mode,
            gt_boxes=self._load_ground_truth(path, orig_w, orig_h),
        )
        if bgr is not None:
            self._rebuild_bag_pixmap(bag)
        return bag

    def _spawn_initial_bags(self):
        """Nạp kiện đầu tiên và vùng đệm nạp trước ngay khi bắt đầu băng chuyền."""
        if not self._queue:
            return
        self._scroll_x = 0.0
        path = self._queue[self._next_queue_idx % len(self._queue)]
        q_idx = self._next_queue_idx % len(self._queue)
        self._next_queue_idx = (self._next_queue_idx + 1) % len(self._queue)

        first = self._create_bag(path, q_idx, belt_x_right_edge=None)
        self._bags.append(first)
        self._bags_by_uid[first.uid] = first
        self._request_inference_if_needed(first)

        self._ensure_lookahead_bags()
        self._set_active_bag(first, manual=False)

    def _ensure_lookahead_bags(self):
        """Luôn đảm bảo có sẵn 2 kiện nạp trước ở phía ngoài mép trái để chạy mượt & AI chạy trước."""
        if not self._queue or not self._bags:
            return
        slot_w, _, gap = self._layout_metrics()
        lookahead_left = -(slot_w * 2 + gap * 2)

        while True:
            leftmost = self._bags[-1]
            leftmost_screen_x = leftmost.belt_x + self._scroll_x
            if leftmost_screen_x <= lookahead_left:
                break
            q_idx = self._next_queue_idx % len(self._queue)
            path = self._queue[q_idx]
            self._next_queue_idx = (self._next_queue_idx + 1) % len(self._queue)

            next_right_edge = leftmost.belt_x - float(gap)
            bag = self._create_bag(path, q_idx, belt_x_right_edge=next_right_edge)
            self._bags.append(bag)
            self._bags_by_uid[bag.uid] = bag
            self._request_inference_if_needed(bag)

    def _request_inference_if_needed(self, bag: BeltBag):
        if not bag.inference_requested:
            bag.inference_requested = True
            self.bag_needs_inference.emit(bag.uid, bag.path)

    def _manage_bag_memory(self):
        """
        Giải phóng bộ nhớ ảnh (raw_bgr/QPixmap) của các kiện đã trôi xa màn hình,
        tự động nạp lại khi người dùng bấm Lùi lại kéo kiện cũ quay trở vào khung hình.
        """
        W = max(self.width(), 680)
        slot_w, _, gap = self._layout_metrics()
        keep_left = -(slot_w * 2.5 + gap * 2)
        keep_right = W + slot_w * 1.8

        for bag in self._bags:
            sx = bag.belt_x + self._scroll_x
            near_view = (sx + bag.w >= keep_left) and (sx <= keep_right)
            if near_view:
                if bag.pix is None:
                    self._reload_bag_graphics(bag)
            else:
                if bag.raw_bgr is not None or bag.pix is not None:
                    bag.raw_bgr = None
                    bag.pix = None

        # Cắt bớt lịch sử quá cũ ở đầu danh sách (đã trôi rất xa bên phải)
        while len(self._bags) > _MAX_RETAINED_BAGS:
            oldest = self._bags[0]
            if oldest.belt_x + self._scroll_x <= W + slot_w * 2:
                break
            if oldest.uid == self._active_bag_uid:
                break
            self._bags.pop(0)
            self._bags_by_uid.pop(oldest.uid, None)

    def _reload_bag_graphics(self, bag: BeltBag):
        """Nạp lại ảnh từ đĩa khi kiện cũ được kéo lùi trở lại màn hình."""
        bgr = cv2.imread(bag.path)
        if bgr is not None:
            bag.raw_bgr = bgr
            self._rebuild_bag_pixmap(bag)
        else:
            raw_pix = QPixmap(bag.path)
            if not raw_pix.isNull():
                bag.pix = raw_pix.scaled(bag.w, bag.h, Qt.KeepAspectRatio, Qt.SmoothTransformation)

    def _rebuild_bag_pixmap(self, bag: BeltBag):
        if bag.raw_bgr is None:
            return
        filtered_bgr = MaterialAnalyzer.apply_filter(bag.raw_bgr, self._filter_mode)
        qpix = MaterialAnalyzer.bgr_to_qpixmap(filtered_bgr)
        bag.pix = qpix.scaled(bag.w, bag.h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        bag.pix_filter_mode = self._filter_mode

    def _compute_min_scroll_x(self) -> float:
        """Tính giới hạn lùi nhỏ nhất để không cuộn lố qua kiện cũ nhất đang lưu."""
        if not self._bags:
            return 0.0
        oldest = self._bags[0]
        if oldest.uid == self._first_uid:
            return 0.0
        W = max(self.width(), 680)
        return (W / 2.0) - (oldest.belt_x + oldest.w / 2.0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        new_w, new_h = self.width(), self.height()
        old_w, old_h = self._last_size
        self._last_size = (new_w, new_h)

        if not self._bags or old_w <= 0 or new_w <= 0:
            return

        # Giữ nguyên vị trí tương đối của kiện trọng tâm khi người dùng thay đổi kích thước cửa sổ
        anchor = self.get_active_bag()
        if anchor is None:
            anchor = self._find_center_bag(old_w) or self._bags[0]
        old_rel_center = (anchor.belt_x + self._scroll_x + anchor.w / 2.0) / float(old_w)

        slot_w, slot_h, gap = self._layout_metrics()
        for bag in self._bags:
            nw, nh = self._fit_dimensions(bag.orig_w, bag.orig_h, slot_w, slot_h)
            bag.w, bag.h = nw, nh
            if bag.raw_bgr is not None:
                self._rebuild_bag_pixmap(bag)
            elif bag.pix is not None:
                self._reload_bag_graphics(bag)

        # Sắp lại tọa độ belt_x liên tục theo khoảng cách mới
        self._bags[0].belt_x = -float(self._bags[0].w) + 28.0
        for i in range(1, len(self._bags)):
            prev = self._bags[i - 1]
            cur = self._bags[i]
            cur.belt_x = prev.belt_x - float(gap) - float(cur.w)

        self._scroll_x = old_rel_center * float(new_w) - (anchor.belt_x + anchor.w / 2.0)
        self._ensure_lookahead_bags()
        self._manage_bag_memory()
        self.update()

    # ─────────────────────────────────────────────────────────
    # Vòng lặp chuyển động & kiểm tra vùng trung tâm
    # ─────────────────────────────────────────────────────────

    def _tick(self):
        if self._direction == 0 or not self._bags:
            return

        dt = self._elapsed.restart() / 1000.0
        if dt <= 0.0:
            return
        dt = min(dt, 0.05)  # Tránh bước nhảy lớn nếu hệ điều hành gián đoạn tạm thời

        delta = float(self._direction) * BELT_SPEED_PX_PER_SEC * self._speed_mult * dt
        W = max(self.width(), 680)
        cx_monitor = W / 2.0

        if self._direction > 0:
            # Kiểm tra xem có kiện RED chưa qua soi chiếu sắp đi ngang qua chính giữa màn hình không
            stop_red_bag: Optional[BeltBag] = None
            stop_delta = delta

            for bag in self._bags:
                if (
                    not bag.inspected
                    and bag.result is not None
                    and bag.result.overall_level == AlertLevel.RED
                    and not bag.red_handled
                ):
                    old_cx = bag.belt_x + self._scroll_x + bag.w / 2.0
                    new_cx = old_cx + delta
                    if old_cx <= cx_monitor <= new_cx:
                        # Canh dừng chính xác từng pixel ngay tại chính giữa monitor
                        needed = cx_monitor - old_cx
                        if stop_red_bag is None or needed < stop_delta:
                            stop_delta = needed
                            stop_red_bag = bag
                    elif cx_monitor < old_cx <= W * 0.90:
                        stop_delta = 0.0
                        stop_red_bag = bag
                        break

            if stop_red_bag is not None:
                self._scroll_x += max(0.0, stop_delta)
                self._ensure_lookahead_bags()
                self._manage_bag_memory()
                self._set_active_bag(stop_red_bag, manual=False)
                self._trigger_inspection(stop_red_bag)
                self.update()
                return

            self._scroll_x += delta
            self._ensure_lookahead_bags()
            self._manage_bag_memory()

            # Kích hoạt ghi nhận kết quả cho các kiện GREEN / YELLOW khi tâm đi qua chính giữa monitor
            for bag in self._bags:
                if not bag.inspected and bag.result is not None:
                    bag_cx = bag.belt_x + self._scroll_x + bag.w / 2.0
                    if bag_cx >= cx_monitor:
                        self._set_active_bag(bag, manual=False)
                        self._trigger_inspection(bag)

            self._update_auto_active_bag(W)
        else:
            # Đảo chiều (Phải -> Trái)
            min_scroll = self._compute_min_scroll_x()
            next_scroll = self._scroll_x + delta
            if next_scroll <= min_scroll:
                self._scroll_x = min_scroll
                self._manage_bag_memory()
                self._update_auto_active_bag(W)
                self.pause(emergency=False)
                self.reverse_limit_reached.emit()
                return

            self._scroll_x = next_scroll
            self._manage_bag_memory()
            self._update_auto_active_bag(W)

        self.update()

    def _trigger_inspection(self, bag: BeltBag):
        if bag.inspected:
            return
        bag.inspected = True
        self.bag_inspected.emit(bag)

    def _find_center_bag(self, width: Optional[int] = None) -> Optional[BeltBag]:
        W = max(width if width is not None else self.width(), 680)
        cx = W / 2.0
        best_bag: Optional[BeltBag] = None
        best_dist = float("inf")
        for bag in self._bags:
            sx = bag.belt_x + self._scroll_x
            if sx + bag.w <= 0 or sx >= W:
                continue
            dist = abs((sx + bag.w / 2.0) - cx)
            if dist < best_dist:
                best_dist = dist
                best_bag = bag
        return best_bag

    def _update_auto_active_bag(self, width: int):
        # Nếu người dùng đã click chọn một kiện cụ thể và kiện đó vẫn còn trong màn hình thì giữ focus
        if self._manual_focus_uid is not None:
            mb = self._bags_by_uid.get(self._manual_focus_uid)
            if mb is not None:
                sx = mb.belt_x + self._scroll_x
                if sx + mb.w > 0 and sx < width:
                    return
            self._manual_focus_uid = None

        center_bag = self._find_center_bag(width)
        if center_bag is not None:
            self._set_active_bag(center_bag, manual=False)

    def _set_active_bag(self, bag: Optional[BeltBag], manual: bool):
        new_uid = bag.uid if bag is not None else None
        if manual:
            self._manual_focus_uid = new_uid
        if new_uid != self._active_bag_uid:
            self._active_bag_uid = new_uid
            self.active_bag_changed.emit(bag)

    # ─────────────────────────────────────────────────────────
    # Tương tác chuột: Click chọn bất kỳ vali nào đang hiện trên màn hình
    # ─────────────────────────────────────────────────────────

    def _bag_screen_rect(self, bag: BeltBag) -> Tuple[QRect, QRect]:
        view_h = max(self.height() - _BELT_HEIGHT_PX, 100)
        dx = int(round(bag.belt_x + self._scroll_x))
        usable_h = view_h - _TAG_STRIP_H_PX
        # Căn đáy tất cả hành lý nằm trên cùng một mặt phẳng băng chuyền (tránh túi nhỏ bị lơ lửng)
        dy = max(_TOP_SAFE_MARGIN_PX, usable_h - bag.h - 14)
        img_rect = QRect(dx, dy, bag.w, bag.h)
        pill_rect = QRect(dx, view_h - _TAG_STRIP_H_PX + 2, bag.w, _TAG_STRIP_H_PX - 6)
        return img_rect, pill_rect

    def _bag_at_pos(self, pos: QPoint) -> Optional[BeltBag]:
        W = self.width()
        view_h = self.height() - _BELT_HEIGHT_PX
        if pos.y() < 0 or pos.y() >= view_h:
            return None
        for bag in self._bags:
            sx = bag.belt_x + self._scroll_x
            if sx + bag.w < 0 or sx > W:
                continue
            img_rect, pill_rect = self._bag_screen_rect(bag)
            if img_rect.contains(pos) or pill_rect.contains(pos):
                return bag
        return None

    def mouseMoveEvent(self, event):
        hit = self._bag_at_pos(event.pos())
        self.setCursor(Qt.PointingHandCursor if hit is not None else Qt.ArrowCursor)
        super().mouseMoveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            hit = self._bag_at_pos(event.pos())
            if hit is not None:
                self._set_active_bag(hit, manual=True)
                self.update()
                return
        super().mousePressEvent(event)

    # ─────────────────────────────────────────────────────────
    # Hỗ trợ Ground Truth & IoU (Chế độ Đối chiếu / Demo)
    # ─────────────────────────────────────────────────────────

    @staticmethod
    def _load_ground_truth(image_path: str, orig_w: int, orig_h: int) -> List[dict]:
        """Đọc tọa độ nhãn mẫu (.txt) tương ứng với ảnh để phục vụ chế độ Đối chiếu (Demo)."""
        gt_list: List[dict] = []
        norm_p = os.path.normpath(image_path)
        img_token = os.sep + 'images' + os.sep
        lbl_token = os.sep + 'labels' + os.sep
        if img_token in norm_p:
            label_path = os.path.splitext(norm_p.replace(img_token, lbl_token))[0] + '.txt'
        else:
            label_path = os.path.splitext(norm_p)[0] + '.txt'

        if not os.path.exists(label_path):
            return gt_list

        try:
            with open(label_path, 'r', encoding='utf-8') as f:
                for line in f:
                    parts = line.strip().split()
                    if len(parts) >= 5:
                        cls_id = int(parts[0])
                        xc, yc, w, h = map(float, parts[1:5])
                        x1 = int((xc - w / 2.0) * orig_w)
                        y1 = int((yc - h / 2.0) * orig_h)
                        x2 = int((xc + w / 2.0) * orig_w)
                        y2 = int((yc + h / 2.0) * orig_h)
                        raw_label = DATASET_CLASS_NAMES.get(cls_id, f'Lớp {cls_id}')
                        gt_list.append({
                            'cls_id': cls_id,
                            'label': get_vn_name(raw_label),
                            'bbox': (x1, y1, x2, y2),
                        })
        except Exception:
            pass
        return gt_list

    @staticmethod
    def _compute_iou(bA, bB) -> float:
        """Tính tỷ lệ trùng khớp (IoU) giữa khung dự đoán và khung nhãn mẫu."""
        xA, yA = max(bA[0], bB[0]), max(bA[1], bB[1])
        xB, yB = min(bA[2], bB[2]), min(bA[3], bB[3])
        inter = max(0, xB - xA) * max(0, yB - yA)
        if inter == 0:
            return 0.0
        areaA = max(0, bA[2] - bA[0]) * max(0, bA[3] - bA[1])
        areaB = max(0, bB[2] - bB[0]) * max(0, bB[3] - bB[1])
        union = areaA + areaB - inter
        return inter / float(union) if union > 0 else 0.0

    # ─────────────────────────────────────────────────────────
    # Vẽ giao diện Monitor X-quang & Băng chuyền đồng bộ
    # ─────────────────────────────────────────────────────────

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)

        W, H = self.width(), self.height()
        belt_y = H - _BELT_HEIGHT_PX
        view_h = belt_y

        # 1. Nền màn hình monitor X-quang liền mạch (khớp màu nền của ảnh X-quang)
        bg_hex = _MONITOR_BG_BY_FILTER.get(self._filter_mode, "#FFFFFF")
        painter.fillRect(0, 0, W, view_h, QColor(bg_hex))

        # 2. Nếu chưa chạy băng chuyền và chưa có kiện nào trên băng chuyền
        if not self._bags:
            painter.setPen(QColor('#64748B'))
            painter.setFont(px_font('Segoe UI', 14, False))
            if self._queue:
                msg = "Băng chuyền đã sẵn sàng — Nhấn 'Bắt đầu' (hoặc phím Space) để soi chiếu"
            else:
                msg = "Nhấn 'Chọn thư mục' ở góc trên để bắt đầu"
            painter.drawText(QRect(0, 0, W, view_h), Qt.AlignCenter, msg)
        else:
            # Vùng hiển thị của monitor: mọi vali và khung bao đều được cắt mượt tại 2 mép trái/phải
            painter.save()
            painter.setClipRect(QRect(0, 0, W, view_h))

            # Vạch mốc mảnh đánh dấu trục soi chiếu trung tâm ở mép trên & dưới
            self._paint_center_markers(painter, W, view_h)

            # Vẽ lần lượt tất cả các vali đang nằm trong (hoặc mớm vào) khung monitor
            for bag in self._bags:
                sx = bag.belt_x + self._scroll_x
                if sx + bag.w < -10 or sx > W + 10:
                    continue
                self._paint_bag(painter, bag, view_h)

            # Bóng rèm chì mờ rất nhẹ ở 2 mép vào/ra của buồng soi X-quang
            self._paint_tunnel_edges(painter, W, view_h)

            # Nhãn trạng thái băng chuyền nhỏ gọn ở góc trên bên trái
            self._paint_status_badge(painter)

            painter.restore()

        # 3. Vẽ thanh băng chuyền thực đồng bộ 100% với vận tốc & chiều chuyển động của vali
        self._paint_belt(painter, 0, belt_y, W, _BELT_HEIGHT_PX)

        painter.end()

    def _paint_center_markers(self, painter: QPainter, W: int, view_h: int):
        """Vẽ dấu mốc mảnh tại trục tâm monitor để hỗ trợ căn chỉnh vali."""
        cx = W // 2
        pen = QPen(QColor(148, 163, 184, 75), 1, Qt.DotLine)
        painter.setPen(pen)
        painter.drawLine(cx, 10, cx, view_h - _TAG_STRIP_H_PX - 4)

        # Tam giác nhỏ chỉ trục tâm ở mép trên
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(37, 99, 235, 130))
        top_tri = QPainterPath()
        top_tri.moveTo(cx - 5, 0)
        top_tri.lineTo(cx + 5, 0)
        top_tri.lineTo(cx, 7)
        top_tri.closeSubpath()
        painter.drawPath(top_tri)

    def _paint_tunnel_edges(self, painter: QPainter, W: int, view_h: int):
        """Bóng mờ mảnh tại 2 mép trái/phải tạo cảm giác vali trượt ra vào rèm chì máy soi."""
        edge_w = 18
        left_grad = QLinearGradient(0, 0, edge_w, 0)
        left_grad.setColorAt(0.0, QColor(15, 23, 42, 42))
        left_grad.setColorAt(1.0, QColor(15, 23, 42, 0))
        painter.fillRect(0, 0, edge_w, view_h, left_grad)

        right_grad = QLinearGradient(W - edge_w, 0, W, 0)
        right_grad.setColorAt(0.0, QColor(15, 23, 42, 0))
        right_grad.setColorAt(1.0, QColor(15, 23, 42, 42))
        painter.fillRect(W - edge_w, 0, edge_w, view_h, right_grad)

    def _paint_status_badge(self, painter: QPainter):
        """Hiển thị thẻ trạng thái băng chuyền nhỏ gọn ở góc trên bên trái."""
        if self._emergency_stopped:
            text = "DỪNG KHẨN CẤP · PHÁT HIỆN NGUY HIỂM"
            bg = QColor(185, 28, 28, 225)
            fg = QColor('#FFFFFF')
        elif self._direction > 0:
            text = f"BĂNG CHUYỀN  ▸  {self._speed_mult:g}x"
            bg = QColor(15, 23, 42, 175)
            fg = QColor('#F8FAFC')
        elif self._direction < 0:
            text = f"◂  ĐANG LÙI BĂNG CHUYỀN  {self._speed_mult:g}x"
            bg = QColor(180, 83, 9, 215)
            fg = QColor('#FFFFFF')
        else:
            text = "ĐÃ TẠM DỪNG"
            bg = QColor(71, 85, 105, 195)
            fg = QColor('#FFFFFF')

        painter.setFont(px_font('Segoe UI', 11, True))
        fm = painter.fontMetrics()
        tw = fm.horizontalAdvance(text) + 18
        rect = QRect(12, 10, tw, 24)
        painter.setPen(Qt.NoPen)
        painter.setBrush(bg)
        painter.drawRoundedRect(rect, 4, 4)
        painter.setPen(fg)
        painter.drawText(rect, Qt.AlignCenter, text)

    def _paint_bag(self, painter: QPainter, bag: BeltBag, view_h: int):
        """Vẽ ảnh X-quang của 1 kiện hành lý, khung phát hiện gắn chặt vào ảnh và thẻ mã bên dưới."""
        img_rect, _ = self._bag_screen_rect(bag)
        dx, dy, pw, ph = img_rect.x(), img_rect.y(), img_rect.width(), img_rect.height()
        is_active = (bag.uid == self._active_bag_uid)

        # Vẽ ảnh X-quang (không vẽ viền khung ảnh để liền mạch như màn hình máy soi thật)
        if bag.pix is not None:
            painter.drawPixmap(img_rect, bag.pix)

        # Chỉ vẽ khung Nhãn mẫu & Khung Dự đoán cho duy nhất kiện hành lý hiện hành để tránh phân tâm
        if is_active:
            self._paint_boxes(painter, bag, dx, dy, pw, ph)

        # Vẽ thẻ mã hành lý + chỉ báo trạng thái nhỏ gọn ngay dưới chân vali
        self._paint_bag_tag_pill(painter, bag, dx, pw, view_h, is_active)

    def _paint_bag_tag_pill(
        self, painter: QPainter, bag: BeltBag, dx: int, pw: int, view_h: int, is_active: bool
    ):
        # Xác định màu chấm trạng thái
        if bag.result is None:
            dot_col = QColor('#94A3B8')
            status_suffix = " · Đang quét"
        elif bag.result.overall_level == AlertLevel.RED:
            dot_col = QColor('#DC2626')
            status_suffix = ""
        elif bag.result.overall_level == AlertLevel.YELLOW:
            dot_col = QColor('#D97706')
            status_suffix = ""
        else:
            dot_col = QColor('#16A34A')
            status_suffix = ""

        if bag.decision == "MANUAL_INSPECT":
            status_suffix = " · ĐÃ GIỮ LẠI"
        elif bag.decision == "CLEARED":
            status_suffix = " · CHO QUA"

        label_txt = f"{bag.bag_info.bag_tag}{status_suffix}"

        painter.setFont(px_font('Segoe UI', 11, is_active))
        fm = painter.fontMetrics()
        pill_w = min(max(fm.horizontalAdvance(label_txt) + 28, 108), max(pw, 120))
        pill_h = 22
        pill_x = dx + (pw - pill_w) // 2
        pill_y = view_h - pill_h - 4
        pill_rect = QRect(pill_x, pill_y, pill_w, pill_h)

        # Thanh gạch mảnh chỉ báo kiện đang được hiển thị ở bảng bên phải
        if is_active:
            bar_col = (
                QColor('#DC2626')
                if (bag.result is not None and bag.result.overall_level == AlertLevel.RED)
                else QColor('#2563EB')
            )
            painter.setPen(Qt.NoPen)
            painter.setBrush(bar_col)
            painter.drawRect(dx + 12, view_h - 2, max(pw - 24, 20), 2)

            bg_col = QColor('#FEF2F2') if bar_col == QColor('#DC2626') else QColor('#EFF6FF')
            border_pen = QPen(bar_col, 1.5)
            txt_col = QColor('#0F172A')
        else:
            bg_col = QColor(248, 250, 252, 225)
            border_pen = QPen(QColor('#CBD5E1'), 1)
            txt_col = QColor('#475569')

        painter.setPen(border_pen)
        painter.setBrush(bg_col)
        painter.drawRoundedRect(pill_rect, 11, 11)

        # Chấm tròn trạng thái
        painter.setPen(Qt.NoPen)
        painter.setBrush(dot_col)
        painter.drawEllipse(pill_x + 8, pill_y + 7, 8, 8)

        # Mã thẻ hành lý
        painter.setPen(txt_col)
        text_rect = QRect(pill_x + 20, pill_y, pill_w - 24, pill_h)
        painter.drawText(text_rect, Qt.AlignVCenter | Qt.AlignLeft, label_txt)

    def _paint_boxes(self, painter: QPainter, bag: BeltBag, dx: int, dy: int, pw: int, ph: int):
        """
        Vẽ các khung bao rõ ràng gắn liền với kiện hành lý:
          - Chế độ 'demo': Vẽ cả khung Nhãn mẫu (nét đứt xanh) và khung Dự đoán (nét liền đỏ/cam).
          - Chế độ 'real': Chỉ vẽ khung Dự đoán của mô hình.
        """
        sx = pw / float(max(bag.orig_w, 1))
        sy = ph / float(max(bag.orig_h, 1))
        painter.setFont(px_font('Segoe UI', 11, True))
        fm = painter.fontMetrics()

        # 1. Khung Nhãn mẫu (chỉ vẽ ở chế độ Đối chiếu / Demo)
        if self._display_mode == "demo" and bag.gt_boxes:
            gt_col = QColor('#16A34A')
            for gt in bag.gt_boxes:
                gx1, gy1, gx2, gy2 = gt['bbox']
                bx1 = dx + int(gx1 * sx)
                by1 = dy + int(gy1 * sy)
                bx2 = dx + int(gx2 * sx)
                by2 = dy + int(gy2 * sy)
                bw = bx2 - bx1
                bh = by2 - by1

                painter.setPen(QPen(gt_col, 2, Qt.DashLine))
                painter.setBrush(Qt.NoBrush)
                painter.drawRect(bx1, by1, bw, bh)

                tag = f"Mẫu: {gt['label']}"
                tw = max(fm.horizontalAdvance(tag) + 12, 65)
                tr = QRect(bx1, min(dy + ph - 19, by2 + 2), tw, 18)
                painter.fillRect(tr, QColor(22, 163, 74, 225))
                painter.setPen(Qt.white)
                painter.drawText(tr, Qt.AlignCenter, tag)

        # 2. Khung Dự đoán thực tế từ mô hình AI
        if bag.result is not None and bag.result.detections:
            for det in bag.result.detections:
                x1, y1, x2, y2 = det.bbox
                bx1 = dx + int(x1 * sx)
                by1 = dy + int(y1 * sy)
                bx2 = dx + int(x2 * sx)
                by2 = dy + int(y2 * sy)
                bw = bx2 - bx1
                bh = by2 - by1

                if det.alert_level == AlertLevel.RED:
                    col = QColor('#DC2626')
                elif det.alert_level == AlertLevel.YELLOW:
                    col = QColor('#D97706')
                else:
                    col = QColor('#16A34A')

                painter.setPen(QPen(col, 2))
                painter.setBrush(Qt.NoBrush)
                painter.drawRect(bx1, by1, bw, bh)

                vn_name = get_vn_name(det.label)
                if self._display_mode == "demo":
                    best_iou = 0.0
                    for gt in bag.gt_boxes:
                        iou = self._compute_iou(det.bbox, gt['bbox'])
                        if iou > best_iou:
                            best_iou = iou
                    if best_iou >= 0.1:
                        tag = f"{vn_name} ({det.confidence:.0%} · Khớp {best_iou:.0%})"
                    else:
                        tag = f"{vn_name} ({det.confidence:.0%})"
                else:
                    tag = f"{vn_name} ({det.confidence:.0%})"

                tw = max(fm.horizontalAdvance(tag) + 14, 70)
                tr = QRect(bx1, max(dy + 2, by1 - 20), tw, 19)
                painter.fillRect(tr, col)
                painter.setPen(Qt.white)
                painter.drawText(tr, Qt.AlignCenter, tag)

    def _paint_belt(self, p: QPainter, x: int, y: int, w: int, h: int):
        """Vẽ dải băng chuyền công nghiệp đồng bộ chính xác từng pixel với chuyển động vali."""
        # Thanh ray kim loại trên
        p.fillRect(x, y, w, 3, QColor('#64748B'))

        # Mặt băng chuyền cao su
        bg = QLinearGradient(0, y + 3, 0, y + h - 3)
        bg.setColorAt(0.0, QColor('#475569'))
        bg.setColorAt(0.5, QColor('#334155'))
        bg.setColorAt(1.0, QColor('#1E293B'))
        p.fillRect(x, y + 3, w, h - 6, bg)

        # Thanh ray kim loại dưới
        p.fillRect(x, y + h - 3, w, 3, QColor('#0F172A'))

        # Các nan băng chuyền chuyển động đúng bằng _scroll_x (đứng yên hoàn toàn khi tạm dừng)
        slat_w = 24
        slat_gap = 40
        stride = slat_w + slat_gap
        offset = int(round(self._scroll_x)) % stride

        p.save()
        p.setClipRect(QRect(x, y + 3, w, h - 6))
        p.setPen(Qt.NoPen)

        for sx in range(-stride + offset, w + stride, stride):
            p.setBrush(QColor(255, 255, 255, 34))
            p.drawRoundedRect(sx, y + 7, slat_w, h - 14, 2, 2)

            # Mũi tên chỉ hướng rất nhẹ nằm giữa khoảng trống nan băng chuyền
            if self._direction != 0:
                ax = sx + slat_w + slat_gap // 2
                ay = y + h // 2
                p.setPen(QPen(QColor(226, 232, 240, 115), 1.6))
                if self._direction > 0:
                    # Mũi tên hướng Trái -> Phải
                    p.drawLine(ax - 3, ay - 5, ax + 3, ay)
                    p.drawLine(ax + 3, ay, ax - 3, ay + 5)
                else:
                    # Mũi tên hướng Phải -> Trái (khi Lùi lại)
                    p.drawLine(ax + 3, ay - 5, ax - 3, ay)
                    p.drawLine(ax - 3, ay, ax + 3, ay + 5)
                p.setPen(Qt.NoPen)

        p.restore()
