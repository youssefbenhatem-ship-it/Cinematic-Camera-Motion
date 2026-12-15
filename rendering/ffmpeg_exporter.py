
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Optional


class FFmpegExportError(RuntimeError):
    pass


class FFmpegExporter:
    """
    Professional FFmpeg export layer.

    Handles:
    - H.264 MP4 export
    - Audio preservation
    - Quality-controlled encoding
    - Fast-start MP4 metadata
    """

    def __init__(self, ffmpeg_path: Optional[str] = None):
        self.ffmpeg = (
            ffmpeg_path
            or shutil.which("ffmpeg")
            or "ffmpeg"
        )

    def is_available(self) -> bool:
        try:
            result = subprocess.run(
                [self.ffmpeg, "-version"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            return result.returncode == 0
        except (OSError, subprocess.SubprocessError):
            return False

    def export_mp4(
        self,
        input_video: str,
        output_video: str,
        audio_source: Optional[str] = None,
        crf: int = 18,
        preset: str = "medium",
        keep_audio: bool = True,
    ) -> str:

        source = Path(input_video)
        destination = Path(output_video)

        if not source.is_file():
            raise FileNotFoundError(
                f"Input video not found: {source}"
            )

        destination.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        if not 0 <= crf <= 51:
            raise ValueError("CRF must be between 0 and 51.")

        allowed_presets = {
            "ultrafast", "superfast", "veryfast",
            "faster", "fast", "medium", "slow",
            "slower", "veryslow"
        }

        if preset not in allowed_presets:
            raise ValueError("Unsupported encoding preset.")

        command = [
            self.ffmpeg,
            "-y",
            "-i", str(source),
        ]

        if audio_source:
            audio = Path(audio_source)

            if not audio.is_file():
                raise FileNotFoundError(
                    f"Audio source not found: {audio}"
                )

            command += ["-i", str(audio)]

        command += [
            "-map", "0:v:0",
        ]

        if audio_source:
            command += ["-map", "1:a:0?"]
        elif keep_audio:
            command += ["-map", "0:a?"]

        command += [
            "-c:v", "libx264",
            "-preset", preset,
            "-crf", str(crf),
            "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
        ]

        if audio_source or keep_audio:
            command += [
                "-c:a", "aac",
                "-b:a", "192k",
            ]
        else:
            command += ["-an"]

        command.append(str(destination))

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=3600,
            )

            if result.returncode != 0:
                raise FFmpegExportError(
                    result.stderr[-4000:]
                )

        except subprocess.TimeoutExpired as error:
            raise FFmpegExportError(
                "Export timed out."
            ) from error

        if not destination.is_file():
            raise FFmpegExportError(
                "FFmpeg did not create the output file."
            )

        return str(destination)
