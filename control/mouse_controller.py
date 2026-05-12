from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

import pyautogui


@dataclass
class MouseStatus:
    enabled: bool
    safe_mode: bool
    screen_size: Tuple[int, int]
    message: str = ""


class MouseController:
    """Controls the real OS mouse through PyAutoGUI with explicit enable/disable."""

    def __init__(
        self,
        screen_width: int,
        screen_height: int,
        offset_x: int = 0,
        offset_y: int = 0,
        enabled: bool = False,
        safe_mode: bool = True,
    ) -> None:
        self.screen_width = int(screen_width)
        self.screen_height = int(screen_height)
        self.offset_x = int(offset_x)
        self.offset_y = int(offset_y)
        self.enabled = bool(enabled)
        self.safe_mode = bool(safe_mode)
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0

    def enable(self) -> None:
        self.enabled = True

    def disable(self) -> None:
        self.enabled = False

    def update_bounds(self, screen_width: int, screen_height: int, offset_x: int = 0, offset_y: int = 0) -> None:
        self.screen_width = int(screen_width)
        self.screen_height = int(screen_height)
        self.offset_x = int(offset_x)
        self.offset_y = int(offset_y)

    def _inside_bounds(self, x: int, y: int) -> bool:
        return (
            self.offset_x <= x <= self.offset_x + self.screen_width - 1
            and self.offset_y <= y <= self.offset_y + self.screen_height - 1
        )

    def move_to(self, x: int, y: int) -> bool:
        if not self.enabled:
            return False
        if self.safe_mode and not self._inside_bounds(int(x), int(y)):
            return False
        pyautogui.moveTo(int(x), int(y), duration=0)
        return True

    def click(self, x: int, y: int, button: str = "left") -> bool:
        if not self.enabled:
            return False
        if self.safe_mode and not self._inside_bounds(int(x), int(y)):
            return False
        pyautogui.click(int(x), int(y), button=button)
        return True

    def mouse_down(self, x: int, y: int, button: str = "left") -> bool:
        if not self.enabled:
            return False
        if self.safe_mode and not self._inside_bounds(int(x), int(y)):
            return False
        pyautogui.mouseDown(int(x), int(y), button=button)
        return True

    def mouse_up(self, x: int, y: int, button: str = "left") -> bool:
        if not self.enabled:
            return False
        if self.safe_mode and not self._inside_bounds(int(x), int(y)):
            return False
        pyautogui.mouseUp(int(x), int(y), button=button)
        return True

    def status(self) -> MouseStatus:
        try:
            size = pyautogui.size()
            screen_size = (int(size.width), int(size.height))
        except Exception:
            screen_size = (self.screen_width, self.screen_height)
        return MouseStatus(
            enabled=self.enabled,
            safe_mode=self.safe_mode,
            screen_size=screen_size,
            message="Mouse control enabled" if self.enabled else "Mouse control disabled",
        )
