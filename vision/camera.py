from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple
import time

import cv2


@dataclass
class CameraStatus:
    opened: bool
    width: int
    height: int
    fps_requested: int
    fps_measured: float
    message: str = ""


class CameraManager:
    """Small wrapper around OpenCV VideoCapture with safer defaults."""

    def __init__(self, index: int = 0, width: int = 1280, height: int = 720, fps: int = 30) -> None:
        self.index = index
        self.width = width
        self.height = height
        self.fps = fps
        self.capture: Optional[cv2.VideoCapture] = None
        self._last_time = time.perf_counter()
        self._fps_measured = 0.0
        self._frame_count = 0
        self._fps_window_start = time.perf_counter()

    def open(self) -> bool:
        self.capture = cv2.VideoCapture(self.index, cv2.CAP_DSHOW)
        if not self.capture.isOpened():
            # Fallback for Linux/macOS or systems where CAP_DSHOW is unavailable.
            self.capture = cv2.VideoCapture(self.index)

        if not self.capture.isOpened():
            return False

        self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        self.capture.set(cv2.CAP_PROP_FPS, self.fps)
        self.capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        return True

    def read(self) -> Tuple[bool, Optional[object]]:
        if self.capture is None or not self.capture.isOpened():
            return False, None

        ok, frame = self.capture.read()
        if ok:
            self._update_fps()
        return ok, frame

    def _update_fps(self) -> None:
        self._frame_count += 1
        now = time.perf_counter()
        elapsed = now - self._fps_window_start
        if elapsed >= 0.5:
            self._fps_measured = self._frame_count / elapsed
            self._frame_count = 0
            self._fps_window_start = now

    def release(self) -> None:
        if self.capture is not None:
            self.capture.release()
            self.capture = None

    def status(self) -> CameraStatus:
        opened = self.capture is not None and self.capture.isOpened()
        actual_width = int(self.capture.get(cv2.CAP_PROP_FRAME_WIDTH)) if opened else 0
        actual_height = int(self.capture.get(cv2.CAP_PROP_FRAME_HEIGHT)) if opened else 0
        return CameraStatus(
            opened=opened,
            width=actual_width,
            height=actual_height,
            fps_requested=self.fps,
            fps_measured=round(self._fps_measured, 2),
            message="Camera opened" if opened else "Camera not available",
        )
