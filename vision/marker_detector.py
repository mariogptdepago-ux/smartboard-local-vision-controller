from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple

import cv2
import numpy as np


@dataclass
class MarkerDetection:
    found: bool
    center: Optional[Tuple[int, int]] = None
    area: float = 0.0
    confidence: float = 0.0
    intensity: float = 0.0
    click_candidate: bool = False
    mode: str = "led"
    message: str = ""


class MarkerDetector:
    """Detects either a bright LED point or a red marker/glove tip."""

    def __init__(self, settings: Dict[str, Any]) -> None:
        self.settings = settings

    def detect(self, frame: np.ndarray, polygon_mask: Optional[np.ndarray] = None) -> MarkerDetection:
        mode = self.settings.get("marker_mode", "led")
        if mode == "red_glove":
            return self._detect_red(frame, polygon_mask)
        return self._detect_led(frame, polygon_mask)

    def _apply_mask(self, image: np.ndarray, polygon_mask: Optional[np.ndarray]) -> np.ndarray:
        if polygon_mask is None:
            return image
        return cv2.bitwise_and(image, image, mask=polygon_mask)

    def _kernel(self) -> np.ndarray:
        k = int(self.settings.get("morph_kernel_size", 3))
        k = max(1, k)
        return np.ones((k, k), np.uint8)

    def _detect_led(self, frame: np.ndarray, polygon_mask: Optional[np.ndarray]) -> MarkerDetection:
        brightness_threshold = int(self.settings.get("brightness_threshold", 230))
        click_threshold = int(self.settings.get("click_brightness_threshold", 248))
        min_area = float(self.settings.get("min_marker_area", 8))
        max_area = float(self.settings.get("max_marker_area", 800))

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = self._apply_mask(gray, polygon_mask)
        _, binary = cv2.threshold(gray, brightness_threshold, 255, cv2.THRESH_BINARY)
        kernel = self._kernel()
        binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel, iterations=1)
        binary = cv2.dilate(binary, kernel, iterations=1)

        contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        best = None
        best_score = -1.0

        for contour in contours:
            area = cv2.contourArea(contour)
            if area < min_area or area > max_area:
                continue
            perimeter = cv2.arcLength(contour, True)
            if perimeter <= 0:
                continue
            circularity = 4 * np.pi * area / (perimeter * perimeter)
            x, y, w, h = cv2.boundingRect(contour)
            roi = gray[y : y + h, x : x + w]
            mask_roi = binary[y : y + h, x : x + w]
            mean_intensity = float(cv2.mean(roi, mask=mask_roi)[0]) if mask_roi.size else 0.0
            score = (mean_intensity / 255.0) * 0.65 + min(1.0, circularity) * 0.25 + min(1.0, area / max_area) * 0.10
            if score > best_score:
                best_score = score
                best = (contour, area, mean_intensity)

        if best is None:
            return MarkerDetection(found=False, mode="led", message="LED not found")

        contour, area, mean_intensity = best
        moments = cv2.moments(contour)
        if moments["m00"] == 0:
            return MarkerDetection(found=False, mode="led", message="Invalid LED contour")

        cx = int(moments["m10"] / moments["m00"])
        cy = int(moments["m01"] / moments["m00"])
        confidence = float(max(0.0, min(1.0, best_score)))
        return MarkerDetection(
            found=True,
            center=(cx, cy),
            area=float(area),
            confidence=confidence,
            intensity=mean_intensity,
            click_candidate=mean_intensity >= click_threshold,
            mode="led",
            message="LED found",
        )

    def _detect_red(self, frame: np.ndarray, polygon_mask: Optional[np.ndarray]) -> MarkerDetection:
        min_area = float(self.settings.get("min_marker_area", 8))
        max_area = float(self.settings.get("max_marker_area", 800))
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        lower_1 = np.array(self.settings.get("red_lower_1", [0, 100, 80]), dtype=np.uint8)
        upper_1 = np.array(self.settings.get("red_upper_1", [10, 255, 255]), dtype=np.uint8)
        lower_2 = np.array(self.settings.get("red_lower_2", [170, 100, 80]), dtype=np.uint8)
        upper_2 = np.array(self.settings.get("red_upper_2", [180, 255, 255]), dtype=np.uint8)

        mask1 = cv2.inRange(hsv, lower_1, upper_1)
        mask2 = cv2.inRange(hsv, lower_2, upper_2)
        mask = cv2.bitwise_or(mask1, mask2)
        if polygon_mask is not None:
            mask = cv2.bitwise_and(mask, polygon_mask)
        kernel = self._kernel()
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        best = None
        best_score = -1.0

        for contour in contours:
            area = cv2.contourArea(contour)
            if area < min_area or area > max_area:
                continue
            x, y, w, h = cv2.boundingRect(contour)
            aspect = min(w, h) / max(1, max(w, h))
            roi_mask = mask[y : y + h, x : x + w]
            saturation_roi = hsv[y : y + h, x : x + w, 1]
            mean_sat = float(cv2.mean(saturation_roi, mask=roi_mask)[0]) if roi_mask.size else 0.0
            score = (mean_sat / 255.0) * 0.55 + min(1.0, aspect) * 0.25 + min(1.0, area / max_area) * 0.20
            if score > best_score:
                best_score = score
                best = (contour, area, mean_sat)

        if best is None:
            return MarkerDetection(found=False, mode="red_glove", message="Red marker not found")

        contour, area, mean_sat = best
        moments = cv2.moments(contour)
        if moments["m00"] == 0:
            return MarkerDetection(found=False, mode="red_glove", message="Invalid red contour")
        cx = int(moments["m10"] / moments["m00"])
        cy = int(moments["m01"] / moments["m00"])
        confidence = float(max(0.0, min(1.0, best_score)))
        return MarkerDetection(
            found=True,
            center=(cx, cy),
            area=float(area),
            confidence=confidence,
            intensity=mean_sat,
            click_candidate=False,
            mode="red_glove",
            message="Red marker found",
        )
