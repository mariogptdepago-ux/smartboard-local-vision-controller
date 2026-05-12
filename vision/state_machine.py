from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional, Tuple
import time
import math


class InteractionState(str, Enum):
    LOST = "LOST"
    TRACKING = "TRACKING"
    HOVER = "HOVER"
    CLICK_READY = "CLICK_READY"
    CLICK = "CLICK"
    COOLDOWN = "COOLDOWN"


@dataclass
class InteractionAction:
    move: bool = False
    click: bool = False
    state: InteractionState = InteractionState.LOST
    message: str = ""


class InteractionStateMachine:
    """Prevents false clicks and unstable cursor behavior."""

    def __init__(
        self,
        confidence_threshold: float = 0.75,
        click_hold_frames: int = 4,
        click_cooldown_ms: int = 350,
        enable_dwell_click: bool = False,
        dwell_radius_px: float = 18.0,
        dwell_time_ms: int = 800,
    ) -> None:
        self.confidence_threshold = float(confidence_threshold)
        self.click_hold_frames = int(click_hold_frames)
        self.click_cooldown_ms = int(click_cooldown_ms)
        self.enable_dwell_click = bool(enable_dwell_click)
        self.dwell_radius_px = float(dwell_radius_px)
        self.dwell_time_ms = int(dwell_time_ms)
        self.state = InteractionState.LOST
        self._click_candidate_frames = 0
        self._last_click_time = 0.0
        self._hover_origin: Optional[Tuple[int, int]] = None
        self._hover_start_time = 0.0

    def update_params(
        self,
        confidence_threshold: float,
        click_hold_frames: int,
        click_cooldown_ms: int,
        enable_dwell_click: bool,
        dwell_radius_px: float,
        dwell_time_ms: int,
    ) -> None:
        self.confidence_threshold = float(confidence_threshold)
        self.click_hold_frames = int(click_hold_frames)
        self.click_cooldown_ms = int(click_cooldown_ms)
        self.enable_dwell_click = bool(enable_dwell_click)
        self.dwell_radius_px = float(dwell_radius_px)
        self.dwell_time_ms = int(dwell_time_ms)

    def reset(self) -> None:
        self.state = InteractionState.LOST
        self._click_candidate_frames = 0
        self._hover_origin = None
        self._hover_start_time = 0.0

    def update(
        self,
        found: bool,
        confidence: float,
        point: Optional[Tuple[int, int]],
        click_candidate: bool,
    ) -> InteractionAction:
        now = time.perf_counter()

        if not found or point is None or confidence < self.confidence_threshold:
            self.reset()
            return InteractionAction(False, False, self.state, "Marker lost or low confidence")

        move = True
        cooldown_s = self.click_cooldown_ms / 1000.0
        if now - self._last_click_time < cooldown_s:
            self.state = InteractionState.COOLDOWN
            return InteractionAction(move, False, self.state, "Click cooldown")

        # LED intensity based click.
        if click_candidate:
            self._click_candidate_frames += 1
            if self._click_candidate_frames >= self.click_hold_frames:
                self.state = InteractionState.CLICK
                self._last_click_time = now
                self._click_candidate_frames = 0
                self._hover_origin = None
                return InteractionAction(move, True, self.state, "Click confirmed")
            self.state = InteractionState.CLICK_READY
            return InteractionAction(move, False, self.state, "Click candidate")
        else:
            self._click_candidate_frames = 0

        # Optional dwell click.
        if self.enable_dwell_click:
            if self._hover_origin is None:
                self._hover_origin = point
                self._hover_start_time = now
                self.state = InteractionState.TRACKING
                return InteractionAction(move, False, self.state, "Tracking")

            dist = math.hypot(point[0] - self._hover_origin[0], point[1] - self._hover_origin[1])
            if dist <= self.dwell_radius_px:
                elapsed_ms = (now - self._hover_start_time) * 1000.0
                self.state = InteractionState.HOVER
                if elapsed_ms >= self.dwell_time_ms:
                    self._last_click_time = now
                    self._hover_origin = None
                    self.state = InteractionState.CLICK
                    return InteractionAction(move, True, self.state, "Dwell click confirmed")
                return InteractionAction(move, False, self.state, "Hovering")
            self._hover_origin = point
            self._hover_start_time = now

        self.state = InteractionState.TRACKING
        return InteractionAction(move, False, self.state, "Tracking")
