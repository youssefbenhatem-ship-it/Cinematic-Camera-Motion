
from __future__ import annotations

from pathlib import Path
from typing import Callable, Optional

from rendering.render_engine import (
    VideoRenderEngine,
)
from rendering.ffmpeg_exporter import (
    FFmpegExporter,
)


class PipelineError(RuntimeError):
    pass


class CinematicRenderPipeline:
    """
    Connects the camera transition renderer
    to the final FFmpeg export stage.
    """

    def __init__(
        self,
        width: int = 1920,
        height: int = 1080,
        fps: int = 30,
        crf: int = 18,
        preset: str = "medium",
    ):
        self.renderer = VideoRenderEngine(
            width=width,
            height=height,
            fps=fps,
        )

        self.exporter = FFmpegExporter()
        self.crf = crf
        self.preset = preset

    def render(
        self,
        video_a: str,
        video_b: str,
        output_path: str,
        sampler: Callable,
        duration: float = 1.5,
        transition_name: str = "cinematic_transition",
        audio_source: Optional[str] = None,
    ) -> str:

        output = Path(output_path)
        output.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        temporary = output.with_name(
            output.stem + "_temporary.mp4"
        )

        try:
            self.renderer.render_transition(
                video_a=video_a,
                video_b=video_b,
                output_path=str(temporary),
                sampler=sampler,
                duration=duration,
                transition_name=transition_name,
            )

            if not self.exporter.is_available():
                raise PipelineError(
                    "FFmpeg is not installed or unavailable."
                )

            final_path = self.exporter.export_mp4(
                input_video=str(temporary),
                output_video=str(output),
                audio_source=audio_source,
                crf=self.crf,
                preset=self.preset,
            )

            return final_path

        except Exception as error:
            raise PipelineError(
                f"Render pipeline failed: {error}"
            ) from error

        finally:
            if temporary.exists():
                temporary.unlink()
