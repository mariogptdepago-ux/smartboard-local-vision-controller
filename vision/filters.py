from __future__ import annotations

from typing import Optional, Tuple
import math


class ExponentialSmoother:
    """Simple exponential smoother for cursor coordinates with optional jump rejection."""

    def __init__(self, alpha: float = 0.35, max_jump_pixels: float = 350.0) -> None:
        self.alpha = float(alpha)
        self.max_jump_pixels = float(max_jump_pixels)
        self._last: Optional[Tuple[float, float]] = None

    def update_params(self, alpha: float, max_jump_pixels: float) -> None:
        self.alpha = max(0.01, min(1.0, float(alpha)))
        self.max_jump_pixels = max(0.0, float(max_jump_pixels))

    def reset(self) -> None:
        self._last = None

    def update(self, point: Tuple[float, float]) -> Tuple[int, int]:
        x, y = float(point[0]), float(point[1])
        if self._last is None:
            self._last = (x, y)
            return int(round(x)), int(round(y))

        lx, ly = self._last
        dist = math.hypot(x - lx, y - ly)
        if self.max_jump_pixels > 0 and dist > self.max_jump_pixels:
            # Reject abrupt teleport-like jumps. Keep previous point.
            return int(round(lx)), int(round(ly))

        sx = self.alpha * x + (1.0 - self.alpha) * lx
        sy = self.alpha * y + (1.0 - self.alpha) * ly
        self._last = (sx, sy)
        return int(round(sx)), int(round(sy))
