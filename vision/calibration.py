from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple
import json

import cv2
import numpy as np

Point = Tuple[int, int]


@dataclass
class CalibrationStatus:
    calibrated: bool
    calibrating: bool
    points: List[Point]
    message: str


class CalibrationManager:
    """Manual 4-point calibration for the projected board/screen area."""

    POINT_LABELS = ["top-left", "top-right", "bottom-right", "bottom-left"]

    def __init__(self, settings_path: Path, settings: Dict[str, Any]) -> None:
        self.settings_path = settings_path
        self.settings = settings
        self.points: List[Point] = []
        self.calibrating = False
        self.message = "Calibration not started"
        self.load_from_settings(settings)

    def load_from_settings(self, settings: Dict[str, Any]) -> None:
        raw_points = settings.get("calibration_points")
        if raw_points and len(raw_points) == 4:
            self.points = [(int(p[0]), int(p[1])) for p in raw_points]
            if self.validate_points(self.points):
                self.message = "Calibration loaded"
            else:
                self.points = []
                self.message = "Stored calibration is invalid"
        else:
            self.points = []
            self.message = "No calibration stored"

    def start_manual(self) -> None:
        self.points = []
        self.calibrating = True
        self.message = "Click the top-left corner"

    def reset(self) -> None:
        self.points = []
        self.calibrating = False
        self.settings["calibration_points"] = None
        self._save_settings()
        self.message = "Calibration reset"

    def is_ready(self) -> bool:
        return len(self.points) == 4 and self.validate_points(self.points)

    def handle_mouse_event(self, event: int, x: int, y: int, flags: int, param: Any) -> None:
        if not self.calibrating:
            return
        if event != cv2.EVENT_LBUTTONDOWN:
            return

        self.points.append((int(x), int(y)))
        if len(self.points) < 4:
            next_label = self.POINT_LABELS[len(self.points)]
            self.message = f"Click the {next_label} corner"
            return

        self.calibrating = False
        if self.validate_points(self.points):
            self.settings["calibration_points"] = [[int(px), int(py)] for px, py in self.points]
            self._save_settings()
            self.message = "Calibration saved"
        else:
            self.message = "Invalid quadrilateral. Recalibrate."
            self.points = []

    def validate_points(self, points: Sequence[Point]) -> bool:
        if len(points) != 4:
            return False
        pts = np.array(points, dtype=np.float32)
        area = abs(cv2.contourArea(pts))
        if area < 1000:
            return False
        # Ensure all points are unique and the polygon is convex enough.
        if len({tuple(map(int, p)) for p in points}) != 4:
            return False
        return bool(cv2.isContourConvex(pts.astype(np.int32)))

    def draw(self, frame: np.ndarray) -> np.ndarray:
        output = frame.copy()
        for i, p in enumerate(self.points):
            cv2.circle(output, p, 7, (0, 255, 255), -1)
            label = self.POINT_LABELS[i] if i < len(self.POINT_LABELS) else str(i + 1)
            cv2.putText(output, label, (p[0] + 8, p[1] - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 2)

        if len(self.points) >= 2:
            for a, b in zip(self.points[:-1], self.points[1:]):
                cv2.line(output, a, b, (0, 255, 255), 2)
        if self.is_ready():
            pts = np.array(self.points, dtype=np.int32).reshape((-1, 1, 2))
            cv2.polylines(output, [pts], True, (0, 220, 0), 3)
        return output

    def mask_polygon(self, frame_shape: Tuple[int, int, int]) -> Optional[np.ndarray]:
        if not self.is_ready():
            return None
        mask = np.zeros(frame_shape[:2], dtype=np.uint8)
        pts = np.array(self.points, dtype=np.int32)
        cv2.fillPoly(mask, [pts], 255)
        return mask

    def status(self) -> CalibrationStatus:
        return CalibrationStatus(
            calibrated=self.is_ready(),
            calibrating=self.calibrating,
            points=list(self.points),
            message=self.message,
        )

    def _save_settings(self) -> None:
        self.settings_path.parent.mkdir(parents=True, exist_ok=True)
        self.settings_path.write_text(json.dumps(self.settings, indent=2), encoding="utf-8")
