from __future__ import annotations

from pathlib import Path
from threading import Thread
from typing import Any, Dict, Optional, Tuple
import json
import signal
import sys
import time

import cv2
import numpy as np

from control.mouse_controller import MouseController
from server.local_server import SharedState, run_server
from vision.calibration import CalibrationManager
from vision.camera import CameraManager
from vision.filters import ExponentialSmoother
from vision.homography import HomographyMapper
from vision.marker_detector import MarkerDetection, MarkerDetector
from vision.state_machine import InteractionStateMachine

def get_bundle_root() -> Path:
    """Return the folder where bundled read-only resources live.

    In normal Python execution this is the project folder.
    In PyInstaller onefile mode this is the temporary _MEIPASS folder.
    """
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    return Path(__file__).resolve().parent


def get_runtime_root() -> Path:
    """Return the writable runtime folder.

    In normal Python execution this is the project folder.
    In a bundled executable this is the folder where SmartBoard.exe lives.
    """
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


BUNDLE_ROOT = get_bundle_root()
RUNTIME_ROOT = get_runtime_root()
SETTINGS_PATH = RUNTIME_ROOT / "config" / "settings.json"
DEFAULT_SETTINGS_PATH = BUNDLE_ROOT / "config" / "settings.json"
WEB_DIR = BUNDLE_ROOT / "web"
WINDOW_NAME = "SmartBoard Diagnostics"


def ensure_runtime_settings() -> None:
    """Create a writable settings.json beside the executable when needed."""
    SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    if SETTINGS_PATH.exists():
        return
    if DEFAULT_SETTINGS_PATH.exists():
        SETTINGS_PATH.write_text(DEFAULT_SETTINGS_PATH.read_text(encoding="utf-8"), encoding="utf-8")
        return
    raise FileNotFoundError(f"Default settings file not found: {DEFAULT_SETTINGS_PATH}")


def load_settings(path: Path) -> Dict[str, Any]:
    ensure_runtime_settings()
    if not path.exists():
        raise FileNotFoundError(f"Settings file not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def save_settings(path: Path, settings: Dict[str, Any]) -> None:
    path.write_text(json.dumps(settings, indent=2), encoding="utf-8")


def draw_text_panel(frame: np.ndarray, lines: list[str], x: int = 12, y: int = 26) -> None:
    for i, text in enumerate(lines):
        yy = y + i * 24
        cv2.putText(frame, text, (x + 1, yy + 1), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (0, 0, 0), 3)
        cv2.putText(frame, text, (x, yy), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (255, 255, 255), 1)


def draw_detection(frame: np.ndarray, detection: MarkerDetection, screen_point: Optional[Tuple[int, int]]) -> None:
    if detection.found and detection.center is not None:
        color = (0, 255, 0) if detection.confidence >= 0.75 else (0, 255, 255)
        cv2.circle(frame, detection.center, 12, color, 2)
        cv2.circle(frame, detection.center, 3, color, -1)
        label = f"{detection.mode}: conf={detection.confidence:.2f} area={detection.area:.1f} int={detection.intensity:.1f}"
        cv2.putText(frame, label, (detection.center[0] + 14, detection.center[1] - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
        if screen_point is not None:
            cv2.putText(frame, f"screen={screen_point}", (detection.center[0] + 14, detection.center[1] + 12), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)


def rebuild_mapper(settings: Dict[str, Any], calibration: CalibrationManager) -> HomographyMapper:
    mapper = HomographyMapper(
        screen_width=int(settings.get("screen_width", 1920)),
        screen_height=int(settings.get("screen_height", 1080)),
        offset_x=int(settings.get("projector_offset_x", 0)),
        offset_y=int(settings.get("projector_offset_y", 0)),
    )
    if calibration.is_ready():
        mapper.compute(calibration.points)
    return mapper


def main() -> int:
    settings = load_settings(SETTINGS_PATH)
    shared_state = SharedState(settings=settings, settings_path=SETTINGS_PATH)

    server_thread = Thread(
        target=run_server,
        args=(
            shared_state,
            WEB_DIR,
            str(settings.get("server_host", "127.0.0.1")),
            int(settings.get("server_port", 8000)),
        ),
        daemon=True,
    )
    server_thread.start()

    camera = CameraManager(
        index=int(settings.get("camera_index", 0)),
        width=int(settings.get("camera_width", 1280)),
        height=int(settings.get("camera_height", 720)),
        fps=int(settings.get("camera_fps", 30)),
    )
    if not camera.open():
        print("ERROR: Could not open camera. Check camera_index in config/settings.json.")
        return 1

    calibration = CalibrationManager(SETTINGS_PATH, settings)
    mapper = rebuild_mapper(settings, calibration)
    detector = MarkerDetector(settings)
    smoother = ExponentialSmoother(
        alpha=float(settings.get("smoothing_alpha", 0.35)),
        max_jump_pixels=float(settings.get("max_jump_pixels", 350)),
    )
    state_machine = InteractionStateMachine(
        confidence_threshold=float(settings.get("confidence_threshold", 0.75)),
        click_hold_frames=int(settings.get("click_hold_frames", 4)),
        click_cooldown_ms=int(settings.get("click_cooldown_ms", 350)),
        enable_dwell_click=bool(settings.get("enable_dwell_click", False)),
        dwell_radius_px=float(settings.get("dwell_radius_px", 18)),
        dwell_time_ms=int(settings.get("dwell_time_ms", 800)),
    )
    mouse = MouseController(
        screen_width=int(settings.get("screen_width", 1920)),
        screen_height=int(settings.get("screen_height", 1080)),
        offset_x=int(settings.get("projector_offset_x", 0)),
        offset_y=int(settings.get("projector_offset_y", 0)),
        enabled=bool(settings.get("enable_mouse_control", False)),
        safe_mode=bool(settings.get("safe_mode", True)),
    )

    cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)
    cv2.setMouseCallback(WINDOW_NAME, calibration.handle_mouse_event)

    running = True

    def handle_signal(signum, frame):
        nonlocal running
        running = False
        shared_state.request_stop()

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    print("SmartBoard Local Vision Controller")
    print(f"Panel local: http://{settings.get('server_host', '127.0.0.1')}:{settings.get('server_port', 8000)}")
    print("Keys: c=calibrate, r=reset calibration, m=toggle mouse, ESC/q=quit")

    last_calibrated = calibration.is_ready()
    last_settings_signature = ""

    while running and not shared_state.should_stop():
        # Apply commands requested from web UI.
        if shared_state.consume_calibration_request():
            calibration.start_manual()
            smoother.reset()
            state_machine.reset()
        if shared_state.consume_reset_calibration_request():
            calibration.reset()
            mapper = rebuild_mapper(settings, calibration)
            smoother.reset()
            state_machine.reset()

        with shared_state.lock:
            # Use the same mutable settings object but refresh toggles changed by web API.
            settings = shared_state.settings

        current_signature = json.dumps(
            {
                key: settings.get(key)
                for key in [
                    "screen_width",
                    "screen_height",
                    "projector_offset_x",
                    "projector_offset_y",
                    "smoothing_alpha",
                    "max_jump_pixels",
                    "confidence_threshold",
                    "click_hold_frames",
                    "click_cooldown_ms",
                    "enable_dwell_click",
                    "dwell_radius_px",
                    "dwell_time_ms",
                    "safe_mode",
                    "enable_mouse_control",
                ]
            },
            sort_keys=True,
        )
        if current_signature != last_settings_signature:
            mapper = rebuild_mapper(settings, calibration)
            smoother.update_params(
                alpha=float(settings.get("smoothing_alpha", 0.35)),
                max_jump_pixels=float(settings.get("max_jump_pixels", 350)),
            )
            state_machine.update_params(
                confidence_threshold=float(settings.get("confidence_threshold", 0.75)),
                click_hold_frames=int(settings.get("click_hold_frames", 4)),
                click_cooldown_ms=int(settings.get("click_cooldown_ms", 350)),
                enable_dwell_click=bool(settings.get("enable_dwell_click", False)),
                dwell_radius_px=float(settings.get("dwell_radius_px", 18)),
                dwell_time_ms=int(settings.get("dwell_time_ms", 800)),
            )
            mouse.update_bounds(
                screen_width=int(settings.get("screen_width", 1920)),
                screen_height=int(settings.get("screen_height", 1080)),
                offset_x=int(settings.get("projector_offset_x", 0)),
                offset_y=int(settings.get("projector_offset_y", 0)),
            )
            mouse.safe_mode = bool(settings.get("safe_mode", True))
            if bool(settings.get("enable_mouse_control", False)):
                mouse.enable()
            else:
                mouse.disable()
            last_settings_signature = current_signature

        ok, frame = camera.read()
        if not ok or frame is None:
            shared_state.update_status(camera={"opened": False, "message": "Frame read failed"})
            time.sleep(0.05)
            continue

        if bool(settings.get("mirror_camera_preview", False)):
            frame = cv2.flip(frame, 1)

        annotated = frame.copy()
        annotated = calibration.draw(annotated)

        if calibration.is_ready() and not mapper.is_ready():
            mapper.compute(calibration.points)

        if calibration.is_ready() != last_calibrated:
            mapper = rebuild_mapper(settings, calibration)
            last_calibrated = calibration.is_ready()

        screen_point: Optional[Tuple[int, int]] = None
        smooth_screen_point: Optional[Tuple[int, int]] = None
        action_message = "Waiting for calibration"
        detection = MarkerDetection(found=False, mode=str(settings.get("marker_mode", "led")), message="No calibration")

        if calibration.is_ready() and mapper.is_ready():
            mask = calibration.mask_polygon(frame.shape)
            detection = detector.detect(frame, mask)
            if detection.found and detection.center is not None:
                screen_point = mapper.camera_to_screen(detection.center)
                if screen_point is not None:
                    smooth_screen_point = smoother.update(screen_point)
                    action = state_machine.update(
                        found=True,
                        confidence=float(detection.confidence),
                        point=smooth_screen_point,
                        click_candidate=bool(detection.click_candidate),
                    )
                    action_message = action.message
                    if action.move and mouse.enabled:
                        mouse.move_to(smooth_screen_point[0], smooth_screen_point[1])
                    if action.click and mouse.enabled:
                        mouse.click(smooth_screen_point[0], smooth_screen_point[1])
            else:
                action = state_machine.update(False, 0.0, None, False)
                action_message = action.message
        else:
            state_machine.reset()

        draw_detection(annotated, detection, smooth_screen_point or screen_point)

        cam_status = camera.status()
        cal_status = calibration.status()
        mouse_status = mouse.status()
        lines = [
            f"FPS: {cam_status.fps_measured:.1f}",
            f"Calibration: {'OK' if cal_status.calibrated else 'NO'} | {cal_status.message}",
            f"Mode: {settings.get('marker_mode', 'led')} | Detected: {detection.found} | Conf: {detection.confidence:.2f}",
            f"Mouse: {'ON' if mouse.enabled else 'OFF'} | State: {state_machine.state.value} | {action_message}",
            "Keys: c calibrate | r reset | m mouse on/off | ESC/q quit",
        ]
        draw_text_panel(annotated, lines)

        shared_state.update_status(
            camera=cam_status.__dict__,
            calibration=cal_status.__dict__,
            detection=detection.__dict__,
            mouse=mouse_status.__dict__,
            interaction={"state": state_machine.state.value, "message": action_message},
            screen_point=smooth_screen_point or screen_point,
            panel_url=f"http://{settings.get('server_host', '127.0.0.1')}:{settings.get('server_port', 8000)}",
        )
        shared_state.set_frame(annotated)

        if bool(settings.get("diagnostic_window", True)):
            cv2.imshow(WINDOW_NAME, annotated)
            key = cv2.waitKey(1) & 0xFF
            if key in (27, ord("q")):
                running = False
                shared_state.request_stop()
            elif key == ord("c"):
                calibration.start_manual()
            elif key == ord("r"):
                calibration.reset()
                mapper = rebuild_mapper(settings, calibration)
            elif key == ord("m"):
                new_value = not bool(settings.get("enable_mouse_control", False))
                settings["enable_mouse_control"] = new_value
                with shared_state.lock:
                    shared_state.settings["enable_mouse_control"] = new_value
                save_settings(SETTINGS_PATH, settings)
                if new_value:
                    mouse.enable()
                else:
                    mouse.disable()
        else:
            time.sleep(0.001)

    mouse.disable()
    camera.release()
    cv2.destroyAllWindows()
    shared_state.request_stop()
    print("SmartBoard stopped safely.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
