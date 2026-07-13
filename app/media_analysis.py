import base64
import binascii
from pathlib import Path
from uuid import uuid4

from app.config import settings
from app.models import CrowdObservation


class MediaAnalysisError(Exception):
    """Raised when media analysis cannot be completed."""


def _lazy_cv2():
    try:
        import cv2  # type: ignore
        import numpy as np  # type: ignore
    except ImportError as exc:  # pragma: no cover - depends on optional runtime deps
        raise MediaAnalysisError(
            "OpenCV dependencies are not installed. Install requirements.txt before using webcam or video analysis."
        ) from exc
    return cv2, np


def _ensure_upload_dir() -> Path:
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    return upload_dir


def save_base64_frame(frame_data: str, suffix: str = ".jpg") -> Path:
    upload_dir = _ensure_upload_dir()
    payload = frame_data.split(",", 1)[1] if "," in frame_data else frame_data

    try:
        raw = base64.b64decode(payload)
    except (binascii.Error, ValueError) as exc:
        raise MediaAnalysisError("Invalid webcam frame payload.") from exc

    path = upload_dir / f"webcam-{uuid4().hex[:10]}{suffix}"
    path.write_bytes(raw)
    return path


def save_upload_bytes(filename: str, content: bytes) -> Path:
    upload_dir = _ensure_upload_dir()
    safe_name = Path(filename).name or f"upload-{uuid4().hex[:10]}.bin"
    path = upload_dir / safe_name
    path.write_bytes(content)
    return path


def analyze_image_file(path: Path, location: str, source_camera: str) -> CrowdObservation:
    cv2, np = _lazy_cv2()

    image = cv2.imread(str(path))
    if image is None:
        raise MediaAnalysisError("Unable to read the webcam image.")

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (9, 9), 0)
    edges = cv2.Canny(blurred, 60, 150)
    edge_ratio = float(np.count_nonzero(edges)) / float(edges.size)
    brightness = float(np.mean(gray)) / 255.0
    contrast = float(np.std(gray)) / 255.0

    estimated_people = max(5, min(180, int(edge_ratio * 700)))
    density = min(1.0, max(0.08, edge_ratio * 2.6))
    stationary_ratio = min(1.0, max(0.12, 0.72 - contrast))
    direction_variance = min(1.0, max(0.1, contrast * 1.8))

    return CrowdObservation(
        location=location,
        source_camera=source_camera,
        snapshot_path=str(path),
        people_count=estimated_people,
        density=density,
        avg_speed=max(0.2, contrast * 2.4),
        speed_spike=max(0.05, edge_ratio * 1.2),
        direction_variance=direction_variance,
        stationary_ratio=stationary_ratio,
        aggression_score=min(1.0, max(0.02, contrast * 0.9)),
        collapse_count=1 if brightness < 0.18 and contrast > 0.32 else 0,
        restricted_zone_ratio=0.0,
        exit_blockage_score=min(1.0, density * 0.7),
        wrong_way_ratio=min(1.0, direction_variance * 0.35),
        metadata={"analysis_mode": "webcam-image-heuristic"},
    )


def analyze_video_file(path: Path, location: str, source_camera: str) -> CrowdObservation:
    cv2, np = _lazy_cv2()

    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        raise MediaAnalysisError("Unable to open uploaded video.")

    frames_checked = 0
    motion_values: list[float] = []
    occupancy_values: list[float] = []
    brightness_values: list[float] = []
    prev_gray = None
    first_frame_path: Path | None = None

    while frames_checked < 48:
        ok, frame = capture.read()
        if not ok:
            break

        frames_checked += 1

        if first_frame_path is None:
            first_frame_path = path.with_name(f"{path.stem}-preview.jpg")
            cv2.imwrite(str(first_frame_path), frame)

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (7, 7), 0)
        brightness_values.append(float(np.mean(gray)) / 255.0)

        if prev_gray is not None:
            diff = cv2.absdiff(prev_gray, gray)
            _, thresh = cv2.threshold(diff, 25, 255, cv2.THRESH_BINARY)
            motion_values.append(float(np.count_nonzero(thresh)) / float(thresh.size))
            occupancy_values.append(float(np.mean(thresh)) / 255.0)

        prev_gray = gray

    capture.release()

    if frames_checked == 0:
        raise MediaAnalysisError("Uploaded video did not contain readable frames.")

    avg_motion = sum(motion_values) / len(motion_values) if motion_values else 0.04
    motion_peak = max(motion_values) if motion_values else avg_motion
    occupancy = sum(occupancy_values) / len(occupancy_values) if occupancy_values else 0.08
    brightness = sum(brightness_values) / len(brightness_values) if brightness_values else 0.4

    people_count = max(8, min(280, int(occupancy * 420 + avg_motion * 260)))
    density = min(1.0, max(0.1, occupancy * 1.9))
    avg_speed = min(4.5, max(0.25, avg_motion * 8.5))
    speed_spike = min(1.0, max(0.02, motion_peak * 3.8))
    direction_variance = min(1.0, max(0.08, avg_motion * 2.5))
    stationary_ratio = min(1.0, max(0.04, 0.88 - avg_motion * 2.2))

    return CrowdObservation(
        location=location,
        source_camera=source_camera,
        snapshot_path=str(first_frame_path) if first_frame_path else None,
        video_clip_path=str(path),
        people_count=people_count,
        density=density,
        avg_speed=avg_speed,
        speed_spike=speed_spike,
        direction_variance=direction_variance,
        stationary_ratio=stationary_ratio,
        aggression_score=min(1.0, max(0.01, speed_spike * 0.8)),
        collapse_count=1 if brightness < 0.18 and motion_peak > 0.2 else 0,
        restricted_zone_ratio=0.0,
        exit_blockage_score=min(1.0, density * 0.85),
        wrong_way_ratio=min(1.0, direction_variance * 0.4),
        metadata={
            "analysis_mode": "uploaded-video-heuristic",
            "frames_checked": frames_checked,
            "average_motion": round(avg_motion, 4),
        },
    )
