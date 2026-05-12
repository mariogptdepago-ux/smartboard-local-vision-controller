from __future__ import annotations

from typing import Iterable, Optional, Sequence, Tuple

import cv2
import numpy as np

Point = Tuple[float, float]


class HomographyMapper:
    """Maps camera coordinates from the calibrated quadrilateral to screen coordinates."""

    def __init__(
        self,
        screen_width: int,
        screen_height: int,
        offset_x: int = 0,
        offset_y: int = 0,
    ) -> None:
        self.screen_width = int(screen_width)
        self.screen_height = int(screen_height)
        self.offset_x = int(offset_x)
        self.offset_y = int(offset_y)
        self.matrix: Optional[np.ndarray] = None

    def compute(self, camera_points: Sequence[Tuple[int, int]]) -> bool:
        if len(camera_points) != 4:
            self.matrix = None
            return False

        src = np.array(camera_points, dtype=np.float32)
        dst = np.array(
            [
                [0, 0],
                [self.screen_width - 1, 0],
                [self.screen_width - 1, self.screen_height - 1],
                [0, self.screen_height - 1],
            ],
            dtype=np.float32,
        )
        matrix = cv2.getPerspectiveTransform(src, dst)
        if matrix is None or not np.isfinite(matrix).all():
            self.matrix = None
            return False
        self.matrix = matrix
        return True

    def is_ready(self) -> bool:
        return self.matrix is not None

    def camera_to_screen(self, point: Tuple[float, float]) -> Optional[Tuple[int, int]]:
        if self.matrix is None:
            return None
        pts = np.array([[[float(point[0]), float(point[1])]]], dtype=np.float32)
        transformed = cv2.perspectiveTransform(pts, self.matrix)[0][0]
        x = int(round(transformed[0])) + self.offset_x
        y = int(round(transformed[1])) + self.offset_y
        return x, y

    def normalized(self, point: Tuple[float, float]) -> Optional[Tuple[float, float]]:
        screen = self.camera_to_screen(point)
        if screen is None:
            return None
        x, y = screen
        x_norm = (x - self.offset_x) / max(1, self.screen_width)
        y_norm = (y - self.offset_y) / max(1, self.screen_height)
        return x_norm, y_norm
