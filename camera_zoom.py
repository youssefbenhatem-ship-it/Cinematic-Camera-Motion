
import math
from dataclasses import dataclass
from typing import Literal


EASING = {
    "linear": lambda p: p,
    "smooth": lambda p: p * p * (3 - 2 * p),
    "ease_in": lambda p: p * p * p,
    "ease_out": lambda p: 1 - (1 - p) ** 3,
    "ease_in_out": lambda p: (
        4 * p ** 3 if p < 0.5
        else 1 - ((-2 * p + 2) ** 3) / 2
    ),
    "sine": lambda p: (1 - math.cos(math.pi * p)) / 2,
    "expo_out": lambda p: 1 if p == 1 else 1 - 2 ** (-10 * p),
}


@dataclass
class CameraSettings:
    width: int = 1920
    height: int = 1080
    fps: int = 30
    duration: float = 0.65

    start_zoom: float = 1.0
    end_zoom: float = 1.35

    focus_x: float = 0.5
    focus_y: float = 0.5

    pan_x: float = 0.0
    pan_y: float = 0.0

    easing: str = "ease_in_out"
    blur: bool = False


class CinematicCamera:

    MOVES = {
        "zoom_in": (1.0, 1.35, 0.0, 0.0),
        "zoom_out": (1.35, 1.0, 0.0, 0.0),
        "punch_in": (1.0, 1.65, 0.0, 0.0),
        "micro_zoom": (1.0, 1.12, 0.0, 0.0),
        "push_in": (1.0, 1.25, 0.0, 0.0),
        "pull_out": (1.25, 1.0, 0.0, 0.0),
        "pan_left": (1.15, 1.15, -0.12, 0.0),
        "pan_right": (1.15, 1.15, 0.12, 0.0),
        "tilt_up": (1.15, 1.15, 0.0, -0.10),
        "tilt_down": (1.15, 1.15, 0.0, 0.10),
    }

    def __init__(self, settings=None):
        self.settings = settings or CameraSettings()

    def progress_expression(self):
        frames = max(
            2,
            round(self.settings.duration * self.settings.fps)
        )

        p = f"min(max(on/{frames - 1},0),1)"

        expressions = {
            "linear": p,
            "smooth": f"({p})*({p})*(3-2*({p}))",
            "ease_in": f"({p})*({p})*({p})",
            "ease_out": f"1-pow(1-({p}),3)",
            "ease_in_out": (
                f"if(lt({p},0.5),"
                f"4*pow({p},3),"
                f"1-pow(-2*({p})+2,3)/2)"
            ),
            "sine": f"(1-cos(PI*({p})))/2",
            "expo_out": f"if(eq({p},1),1,1-pow(2,-10*({p})))",
        }

        if self.settings.easing not in expressions:
            raise ValueError("Unsupported easing")

        return expressions[self.settings.easing]

    def create(self, move="zoom_in"):
        if move not in self.MOVES:
            raise ValueError(f"Unknown camera move: {move}")

        s = self.settings

        if s.duration <= 0 or s.fps <= 0:
            raise ValueError("Duration and FPS must be positive")

        if s.width <= 0 or s.height <= 0:
            raise ValueError("Invalid output dimensions")

        if not 1.0 <= s.start_zoom <= 10:
            raise ValueError("Invalid starting zoom")

        if not 1.0 <= s.end_zoom <= 10:
            raise ValueError("Invalid ending zoom")

        if not 0 <= s.focus_x <= 1 or not 0 <= s.focus_y <= 1:
            raise ValueError("Focus coordinates must be between 0 and 1")

        start, end, dx, dy = self.MOVES[move]
        progress = self.progress_expression()

        zoom = (
            f"({start}+({end}-{start})*({progress}))"
        )

        focus_x = (
            f"({s.focus_x}+{dx}*({progress}))"
        )
        focus_y = (
            f"({s.focus_y}+{dy}*({progress}))"
        )

        x = f"(iw-iw/zoom)*{focus_x}"
        y = f"(ih-ih/zoom)*{focus_y}"

        frames = max(2, round(s.duration * s.fps))

        filters = [
            f"zoompan=z='{zoom}':"
            f"x='{x}':"
            f"y='{y}':"
            f"d=1:"
            f"s={s.width}x{s.height}:"
            f"fps={s.fps}"
        ]

        if s.blur:
            filters.append(
                "tmix=frames=3:weights='1 2 1'"
            )

        return ",".join(filters)


if __name__ == "__main__":

    camera = CinematicCamera(
        CameraSettings(
            duration=0.65,
            fps=30,
            easing="ease_in_out",
            blur=False
        )
    )

    for move in CinematicCamera.MOVES:
        print(f"\n{move.upper()}")
        print(camera.create(move))
