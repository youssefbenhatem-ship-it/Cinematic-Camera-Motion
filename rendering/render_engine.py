
"""
CINEMATIC VIDEO RENDER ENGINE
2D / 2.5D procedural transition renderer.

Dependencies:
    pip install opencv-python numpy

This renderer applies image-plane transforms.
It does not create genuine 3D depth or parallax.
"""

from __future__ import annotations

import cv2
import numpy as np

from pathlib import Path
from typing import Callable


class RenderError(RuntimeError):
    pass


class VideoRenderEngine:

    def __init__(
        self,
        width: int = 1920,
        height: int = 1080,
        fps: int = 30,
        codec: str = "mp4v",
    ):
        if width <= 0 or height <= 0 or fps <= 0:
            raise ValueError("Width, height and FPS must be positive")

        self.width = width
        self.height = height
        self.fps = fps
        self.codec = codec

    def _open_video(self, path):
        cap = cv2.VideoCapture(str(path))

        if not cap.isOpened():
            raise RenderError(f"Cannot open video: {path}")

        return cap

    def _read_frame(self, cap):
        ok, frame = cap.read()

        if not ok:
            return None

        return cv2.resize(
            frame,
            (self.width, self.height),
            interpolation=cv2.INTER_LINEAR,
        )

    def _transform(self, frame, camera):
        """
        Apply a camera transform to one image frame.

        Camera coordinates:
            x, y: normalized image displacement
            zoom: multiplicative scale, where 1.0 is neutral
            roll: rotation in degrees
            blur: Gaussian blur strength
            shake: small deterministic image displacement
        """

        h, w = frame.shape[:2]

        zoom = float(getattr(camera, "zoom", 1.0))
        zoom = max(0.05, zoom)

        x = float(getattr(camera, "x", 0.0))
        y = float(getattr(camera, "y", 0.0))

        roll = float(getattr(camera, "roll", 0.0))

        # Other modules may use rotation instead of roll.
        if roll == 0.0:
            roll = float(getattr(camera, "rotation", 0.0))

        blur = max(0.0, float(getattr(camera, "blur", 0.0)))
        shake = max(0.0, float(getattr(camera, "shake", 0.0)))

        center = (w / 2.0, h / 2.0)

        matrix = cv2.getRotationMatrix2D(
            center,
            roll,
            zoom,
        )

        # Normalize camera displacement to output dimensions.
        matrix[0, 2] += x * w * 0.5
        matrix[1, 2] += y * h * 0.5

        # Deterministic small shake pattern.
        if shake > 0:
            matrix[0, 2] += np.sin(roll + 1.0) * shake * 12.0
            matrix[1, 2] += np.cos(roll + 1.0) * shake * 12.0

        transformed = cv2.warpAffine(
            frame,
            matrix,
            (w, h),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_REFLECT_101,
        )

        if blur > 0.01:
            sigma = min(blur * 3.0, 15.0)
            kernel = max(3, int(sigma * 4) | 1)

            transformed = cv2.GaussianBlur(
                transformed,
                (kernel, kernel),
                sigmaX=sigma,
            )

        return transformed

    def render_transition(
        self,
        video_a: str,
        video_b: str,
        output_path: str,
        sampler: Callable,
        duration: float = 1.0,
        transition_name: str = "custom",
    ):
        """
        sampler(t) must return a camera frame object.
        t is normalized from 0.0 to 1.0.
        """

        if duration <= 0:
            raise ValueError("Duration must be positive")

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        cap_a = self._open_video(video_a)
        cap_b = self._open_video(video_b)

        fourcc = cv2.VideoWriter_fourcc(*self.codec)

        writer = cv2.VideoWriter(
            str(path),
            fourcc,
            self.fps,
            (self.width, self.height),
        )

        if not writer.isOpened():
            cap_a.release()
            cap_b.release()
            raise RenderError(
                "Cannot create output video. Check codec support."
            )

        total_frames = max(2, round(duration * self.fps))
        written = 0

        try:
            for index in range(total_frames):
                t = index / (total_frames - 1)

                frame_a = self._read_frame(cap_a)
                frame_b = self._read_frame(cap_b)

                if frame_a is None or frame_b is None:
                    raise RenderError(
                        "One source video ended before the transition finished."
                    )

                camera = sampler(t)

                transformed_a = self._transform(frame_a, camera)
                transformed_b = self._transform(frame_b, camera)

                # Smooth blend between outgoing and incoming shots.
                alpha = float(np.clip(t, 0.0, 1.0))
                alpha = alpha * alpha * (3.0 - 2.0 * alpha)

                result = cv2.addWeighted(
                    transformed_a,
                    1.0 - alpha,
                    transformed_b,
                    alpha,
                    0.0,
                )

                writer.write(result)
                written += 1

        finally:
            cap_a.release()
            cap_b.release()
            writer.release()

        return {
            "status": "rendered",
            "transition": transition_name,
            "output": str(path),
            "frames": written,
            "fps": self.fps,
            "resolution": f"{self.width}x{self.height}",
            "duration": written / self.fps,
        }


if __name__ == "__main__":
    print("Cinematic Video Render Engine loaded.")
    print("Import VideoRenderEngine to render transitions.")
