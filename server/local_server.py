from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock
from typing import Any, Dict, Optional
import json
import time

import cv2
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uvicorn


class SettingsPatch(BaseModel):
    values: Dict[str, Any]


@dataclass
class SharedState:
    settings: Dict[str, Any]
    settings_path: Path
    status: Dict[str, Any] = field(default_factory=dict)
    latest_frame_jpeg: Optional[bytes] = None
    start_calibration_requested: bool = False
    reset_calibration_requested: bool = False
    stop_requested: bool = False
    lock: Lock = field(default_factory=Lock)

    def get_status(self) -> Dict[str, Any]:
        with self.lock:
            payload = dict(self.status)
            payload["settings"] = dict(self.settings)
            return payload

    def update_status(self, **kwargs: Any) -> None:
        with self.lock:
            self.status.update(kwargs)
            self.status["updated_at"] = time.time()

    def update_settings(self, values: Dict[str, Any]) -> Dict[str, Any]:
        allowed = {
            "marker_mode",
            "brightness_threshold",
            "click_brightness_threshold",
            "confidence_threshold",
            "smoothing_alpha",
            "min_marker_area",
            "max_marker_area",
            "morph_kernel_size",
            "click_hold_frames",
            "click_cooldown_ms",
            "enable_dwell_click",
            "dwell_radius_px",
            "dwell_time_ms",
            "enable_mouse_control",
            "safe_mode",
            "show_binary_mask",
            "mirror_camera_preview",
            "screen_width",
            "screen_height",
            "projector_offset_x",
            "projector_offset_y",
        }
        with self.lock:
            for key, value in values.items():
                if key not in allowed:
                    continue
                self.settings[key] = value
            self.settings_path.write_text(json.dumps(self.settings, indent=2), encoding="utf-8")
            return dict(self.settings)

    def set_frame(self, frame) -> None:
        ok, encoded = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 78])
        if ok:
            with self.lock:
                self.latest_frame_jpeg = encoded.tobytes()

    def get_frame(self) -> Optional[bytes]:
        with self.lock:
            return self.latest_frame_jpeg

    def request_calibration(self) -> None:
        with self.lock:
            self.start_calibration_requested = True

    def consume_calibration_request(self) -> bool:
        with self.lock:
            if self.start_calibration_requested:
                self.start_calibration_requested = False
                return True
            return False

    def request_reset_calibration(self) -> None:
        with self.lock:
            self.reset_calibration_requested = True

    def consume_reset_calibration_request(self) -> bool:
        with self.lock:
            if self.reset_calibration_requested:
                self.reset_calibration_requested = False
                return True
            return False

    def request_stop(self) -> None:
        with self.lock:
            self.stop_requested = True

    def should_stop(self) -> bool:
        with self.lock:
            return self.stop_requested


def create_app(shared_state: SharedState, web_dir: Path) -> FastAPI:
    app = FastAPI(title="SmartBoard Local Vision Controller")

    @app.get("/api/state")
    def api_state() -> Dict[str, Any]:
        return shared_state.get_status()

    @app.get("/api/settings")
    def api_get_settings() -> Dict[str, Any]:
        with shared_state.lock:
            return dict(shared_state.settings)

    @app.post("/api/settings")
    def api_update_settings(patch: SettingsPatch) -> Dict[str, Any]:
        return shared_state.update_settings(patch.values)

    @app.post("/api/calibration/start")
    def api_start_calibration() -> Dict[str, str]:
        shared_state.request_calibration()
        return {"message": "Calibration requested. Use the OpenCV window and click the four projected corners."}

    @app.post("/api/calibration/reset")
    def api_reset_calibration() -> Dict[str, str]:
        shared_state.request_reset_calibration()
        return {"message": "Calibration reset requested."}

    @app.post("/api/control/enable")
    def api_enable_control() -> Dict[str, Any]:
        settings = shared_state.update_settings({"enable_mouse_control": True})
        return {"message": "Mouse control enabled", "settings": settings}

    @app.post("/api/control/disable")
    def api_disable_control() -> Dict[str, Any]:
        settings = shared_state.update_settings({"enable_mouse_control": False})
        return {"message": "Mouse control disabled", "settings": settings}

    @app.post("/api/stop")
    def api_stop() -> Dict[str, str]:
        shared_state.request_stop()
        return {"message": "Stop requested"}

    @app.get("/api/video_feed")
    def api_video_feed() -> StreamingResponse:
        def generate():
            while not shared_state.should_stop():
                frame = shared_state.get_frame()
                if frame is not None:
                    yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + frame + b"\r\n"
                time.sleep(0.04)
        return StreamingResponse(generate(), media_type="multipart/x-mixed-replace; boundary=frame")

    if web_dir.exists():
        app.mount("/", StaticFiles(directory=str(web_dir), html=True), name="web")
    else:
        raise HTTPException(status_code=500, detail="Web directory not found")

    return app


def run_server(shared_state: SharedState, web_dir: Path, host: str, port: int) -> None:
    app = create_app(shared_state, web_dir)
    uvicorn.run(app, host=host, port=port, log_level="warning")
