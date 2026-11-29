# -*- coding: utf-8 -*-
"""
Core detection engine - wraps YOLO model for airport security screening
Handles both real model inference and demo/simulation mode
"""

import os
import time
import random
import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from enum import Enum

import torch
from PyQt5.QtCore import QObject, pyqtSignal, QThread
from ui.material_analyzer import MaterialAnalyzer, MaterialProfile


class AlertLevel(Enum):
    GREEN = "green"
    YELLOW = "yellow"
    RED = "red"


THREAT_ITEMS = {
    # Red level - immediate alarm
    'Gun':          {'level': AlertLevel.RED,    'label_en': 'Firearm (Gun)',  'emoji': ''},
    'Knife':        {'level': AlertLevel.RED,    'label_en': 'Blade (Knife)',  'emoji': ''},
    'Explosive':    {'level': AlertLevel.RED,    'label_en': 'Explosive',      'emoji': ''},
    'Bullet':       {'level': AlertLevel.RED,    'label_en': 'Ammunition',     'emoji': ''},
    'Baton':        {'level': AlertLevel.RED,    'label_en': 'Baton',          'emoji': ''},
    'Handcuffs':    {'level': AlertLevel.YELLOW, 'label_en': 'Handcuffs',      'emoji': ''},
    # Yellow level - caution
    'Scissors':     {'level': AlertLevel.YELLOW, 'label_en': 'Scissors',       'emoji': ''},
    'Wrench':       {'level': AlertLevel.YELLOW, 'label_en': 'Wrench',         'emoji': ''},
    'Lighter':      {'level': AlertLevel.YELLOW, 'label_en': 'Lighter',        'emoji': ''},
    'PowerBank':    {'level': AlertLevel.YELLOW, 'label_en': 'Power Bank',     'emoji': ''},
    'Pliers':       {'level': AlertLevel.YELLOW, 'label_en': 'Pliers',         'emoji': ''},
    'Hammer':       {'level': AlertLevel.YELLOW, 'label_en': 'Hammer',         'emoji': ''},
}


@dataclass
class Detection:
    label: str
    label_en: str
    confidence: float
    bbox: Tuple[int, int, int, int]   # x1, y1, x2, y2
    alert_level: AlertLevel
    emoji: str = ''
    material: Optional[MaterialProfile] = None


@dataclass
class ScanResult:
    image_path: str
    detections: List[Detection] = field(default_factory=list)
    overall_level: AlertLevel = AlertLevel.GREEN
    inference_time_ms: float = 0.0
    timestamp: float = field(default_factory=time.time)
    baggage_material: Optional[MaterialProfile] = None

    @property
    def has_threat(self) -> bool:
        return len(self.detections) > 0

    @property
    def primary_label(self) -> str:
        if not self.detections:
            return "Clear"
        red = [d for d in self.detections if d.alert_level == AlertLevel.RED]
        if red:
            return f"Anomaly — {red[0].label_en}"
        return f"Anomaly — {self.detections[0].label_en}"


class DetectionEngine(QObject):
    """Wraps YOLO model; falls back to simulation if model not available."""

    result_ready = pyqtSignal(object)   # ScanResult
    error_occurred = pyqtSignal(str)
    progress_updated = pyqtSignal(int)

    def __init__(self, model_path: Optional[str] = None,
                 confidence_threshold: float = 0.35,
                 iou_threshold: float = 0.45):
        super().__init__()
        self.model_path = model_path
        self.confidence_threshold = confidence_threshold
        self.iou_threshold = iou_threshold
        self.class_thresholds: Optional[Dict[str, float]] = None
        self.model = None
        self._simulation_mode = True
        self._model_loaded = False
        self.model_name = "Demo Mode"

    def set_class_thresholds(self, thresholds: Optional[Dict[str, float]]):
        """Thiết lập bộ ngưỡng tin cậy riêng theo từng lớp (None = dùng ngưỡng đồng nhất)."""
        self.class_thresholds = dict(thresholds) if thresholds else None

    def load_model(self, model_path: str) -> bool:
        """Attempt to load a YOLO or RT-DETR model from path."""
        try:
            import pathlib
            _orig_exists = pathlib.Path.exists
            pathlib.Path.exists = lambda s: False if '.git' in str(s) else _orig_exists(s)
            try:
                if 'rtdetr' in model_path.lower():
                    from ultralytics import RTDETR
                    self.model = RTDETR(model_path)
                else:
                    from ultralytics import YOLO
                    self.model = YOLO(model_path)
            finally:
                pathlib.Path.exists = _orig_exists
            self.model_path = model_path
            self._simulation_mode = False
            self._model_loaded = True
            self.model_name = os.path.basename(model_path)
            return True
        except ImportError:
            self.error_occurred.emit(
                "Ultralytics is not installed.\n"
                "Run: pip install ultralytics\n"
                "Running in Demo Mode."
            )
        except Exception as e:
            self.error_occurred.emit(f"Model load error: {str(e)}\nRunning in Demo Mode.")
        return False

    def infer(self, image_path: str) -> ScanResult:
        """Run inference (real or simulated)."""
        t0 = time.perf_counter()
        result = ScanResult(image_path=image_path)

        if self._simulation_mode:
            result = self._simulate_detection(image_path)
        else:
            result = self._real_inference(image_path)

        elapsed = (time.perf_counter() - t0) * 1000
        result.inference_time_ms = elapsed if result.inference_time_ms == 0 else result.inference_time_ms
        return result

    def _real_inference(self, image_path: str) -> ScanResult:
        """Real YOLO inference."""
        result = ScanResult(image_path=image_path)
        try:
            import cv2
            img = cv2.imread(image_path)
            if img is None:
                self.error_occurred.emit(f"Cannot read image: {image_path}")
                return result

            query_conf = (
                min(self.class_thresholds.values())
                if self.class_thresholds
                else self.confidence_threshold
            )

            t0 = time.perf_counter()
            results = self.model(
                img,
                conf=query_conf,
                iou=self.iou_threshold,
                verbose=False
            )
            elapsed = (time.perf_counter() - t0) * 1000
            result.inference_time_ms = elapsed

            # Phân tích thành phần vật liệu tổng thể của hành lý
            result.baggage_material = MaterialAnalyzer.analyze_region(img)

            for r in results:
                for box in r.boxes:
                    cls_id = int(box.cls[0])
                    conf = float(box.conf[0])
                    label = self.model.names[cls_id]

                    # Áp dụng ngưỡng hiệu chuẩn riêng từng lớp (nếu được kích hoạt)
                    if self.class_thresholds is not None:
                        cls_thr = self.class_thresholds.get(label, self.confidence_threshold)
                        if conf < cls_thr:
                            continue

                    x1, y1, x2, y2 = map(int, box.xyxy[0])

                    threat = THREAT_ITEMS.get(label, {
                        'level': AlertLevel.YELLOW,
                        'label_en': label,
                        'emoji': '⚠️'
                    })

                    # Phân tích vật liệu theo màu sắc trong vùng Bounding Box
                    mat_profile = MaterialAnalyzer.analyze_region(
                        img, bbox=(x1, y1, x2, y2), item_label=label
                    )

                    det = Detection(
                        label=label,
                        label_en=threat['label_en'],
                        confidence=conf,
                        bbox=(x1, y1, x2, y2),
                        alert_level=threat['level'],
                        emoji=threat.get('emoji', '⚠️'),
                        material=mat_profile
                    )
                    result.detections.append(det)

        except Exception as e:
            self.error_occurred.emit(f"Inference error: {str(e)}")

        self._compute_overall_level(result)
        return result

    def _simulate_detection(self, image_path: str) -> ScanResult:
        """Generate realistic-looking simulated detection results."""
        result = ScanResult(image_path=image_path)
        time.sleep(random.uniform(0.08, 0.25))  # Simulate processing time

        img = None
        try:
            import cv2
            img = cv2.imread(image_path)
            if img is not None:
                result.baggage_material = MaterialAnalyzer.analyze_region(img)
        except Exception:
            pass

        # Random scenario
        scenario = random.choices(
            ['clean', 'yellow_threat', 'red_threat', 'multi_threat'],
            weights=[45, 30, 18, 7]
        )[0]

        base_w, base_h = 640, 480

        if scenario == 'clean':
            pass  # no detections

        elif scenario == 'yellow_threat':
            items = random.sample(
                ['Scissors', 'Wrench', 'Lighter', 'PowerBank', 'Pliers', 'Hammer'],
                k=random.randint(1, 2)
            )
            for item in items:
                info = THREAT_ITEMS[item]
                x1 = random.randint(50, base_w - 200)
                y1 = random.randint(50, base_h - 150)
                x2 = x1 + random.randint(60, 140)
                y2 = y1 + random.randint(40, 100)
                mat = MaterialAnalyzer.analyze_region(img, (x1, y1, x2, y2), item) if img is not None else None
                result.detections.append(Detection(
                    label=item,
                    label_en=info['label_en'],
                    confidence=random.uniform(0.72, 0.97),
                    bbox=(x1, y1, x2, y2),
                    alert_level=info['level'],
                    emoji=info.get('emoji', '⚠️'),
                    material=mat
                ))

        elif scenario == 'red_threat':
            item = random.choice(['Gun', 'Knife', 'Explosive', 'Bullet'])
            info = THREAT_ITEMS[item]
            x1 = random.randint(80, base_w - 200)
            y1 = random.randint(60, base_h - 160)
            x2 = x1 + random.randint(80, 180)
            y2 = y1 + random.randint(50, 120)
            mat = MaterialAnalyzer.analyze_region(img, (x1, y1, x2, y2), item) if img is not None else None
            result.detections.append(Detection(
                label=item,
                label_en=info['label_en'],
                confidence=random.uniform(0.78, 0.99),
                bbox=(x1, y1, x2, y2),
                alert_level=info['level'],
                emoji=info.get('emoji', '⚠️'),
                material=mat
            ))

        elif scenario == 'multi_threat':
            red_item = random.choice(['Gun', 'Knife'])
            yellow_item = random.choice(['Lighter', 'Scissors'])
            for item in [red_item, yellow_item]:
                info = THREAT_ITEMS[item]
                x1 = random.randint(50, base_w - 200)
                y1 = random.randint(50, base_h - 150)
                x2 = x1 + random.randint(70, 160)
                y2 = y1 + random.randint(40, 110)
                mat = MaterialAnalyzer.analyze_region(img, (x1, y1, x2, y2), item) if img is not None else None
                result.detections.append(Detection(
                    label=item,
                    label_en=info['label_en'],
                    confidence=random.uniform(0.75, 0.98),
                    bbox=(x1, y1, x2, y2),
                    alert_level=info['level'],
                    emoji=info.get('emoji', '⚠️'),
                    material=mat
                ))

        result.inference_time_ms = random.uniform(12, 85)
        self._compute_overall_level(result)
        return result

    def _compute_overall_level(self, result: ScanResult):
        if any(d.alert_level == AlertLevel.RED for d in result.detections):
            result.overall_level = AlertLevel.RED
        elif any(d.alert_level == AlertLevel.YELLOW for d in result.detections):
            result.overall_level = AlertLevel.YELLOW
        else:
            result.overall_level = AlertLevel.GREEN


class InferenceWorker(QThread):
    """Background thread for running inference without blocking the UI."""

    result_ready = pyqtSignal(object)     # ScanResult
    error_occurred = pyqtSignal(str)
    progress_updated = pyqtSignal(int, int)  # current, total

    def __init__(self, engine: DetectionEngine, paths: List[str]):
        super().__init__()
        self.engine = engine
        self.paths = paths
        self._cancel = False

    def cancel(self):
        self._cancel = True

    def run(self):
        total = len(self.paths)
        for i, path in enumerate(self.paths):
            if self._cancel:
                break
            try:
                result = self.engine.infer(path)
                self.result_ready.emit(result)
            except Exception as e:
                self.error_occurred.emit(str(e))
            self.progress_updated.emit(i + 1, total)
