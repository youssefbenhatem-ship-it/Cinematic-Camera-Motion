
from __future__ import annotations

from dataclasses import dataclass
from math import sin, cos, pi, exp
from typing import Callable


# ============================================================
# CONFIGURATION
# ============================================================

@dataclass
class VerticalConfig:
    duration: float = 1.5
    intensity: float = 1.0
    speed: float = 1.0
    amplitude: float = 1.0
    rotation: float = 360.0
    zoom_strength: float = 0.35
    motion_blur: float = 0.0


@dataclass
class CameraFrame:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    zoom: float = 1.0
    yaw: float = 0.0
    pitch: float = 0.0
    roll: float = 0.0
    blur: float = 0.0
    shake: float = 0.0
    focus: float = 0.0
    impact: float = 0.0


# ============================================================
# MATHEMATICAL HELPERS
# ============================================================

def clamp(value, minimum=0.0, maximum=1.0):
    return max(minimum, min(maximum, value))


def ease(t):
    t = clamp(t)
    return t * t * (3.0 - 2.0 * t)


def smooth_peak(t):
    return sin(pi * clamp(t)) ** 2


def smoother(t):
    t = clamp(t)
    return t * t * t * (t * (t * 6 - 15) + 10)


def _frame(
    x=0.0,
    y=0.0,
    z=0.0,
    zoom=1.0,
    yaw=0.0,
    pitch=0.0,
    roll=0.0,
    blur=0.0,
    shake=0.0,
    focus=0.0,
    impact=0.0,
):
    return CameraFrame(
        x=x,
        y=y,
        z=z,
        zoom=zoom,
        yaw=yaw,
        pitch=pitch,
        roll=roll,
        blur=blur,
        shake=shake,
        focus=focus,
        impact=impact,
    )


# ============================================================
# 01 - VERTICAL DIVE
# ============================================================

def vertical_dive(t, cfg):
    p = smoother(t)

    return _frame(
        y=1.8 * p * cfg.intensity,
        z=2.0 * p,
        zoom=1.0 + cfg.zoom_strength * p,
        pitch=-18 * p,
        blur=0.8 * smooth_peak(t),
        shake=0.04 * smooth_peak(t),
    )


# ============================================================
# 02 - VERTICAL RISE
# ============================================================

def vertical_rise(t, cfg):
    p = smoother(t)

    return _frame(
        y=-1.8 * p * cfg.intensity,
        z=-1.2 * p,
        zoom=1.0 + 0.2 * p,
        pitch=15 * p,
        blur=0.5 * smooth_peak(t),
    )


# ============================================================
# 03 - DIVE THROUGH
# ============================================================

def dive_through(t, cfg):
    p = clamp(t)
    acceleration = p ** 2.5

    return _frame(
        y=2.5 * acceleration * cfg.intensity,
        z=4.0 * acceleration,
        zoom=1.0 + 0.5 * acceleration,
        pitch=-25 * acceleration,
        blur=1.0 * p,
        shake=0.08 * smooth_peak(t),
        impact=exp(-((p - 0.85) / 0.08) ** 2),
    )


# ============================================================
# 04 - RISE REVEAL
# ============================================================

def rise_reveal(t, cfg):
    p = smoother(t)

    return _frame(
        y=-2.2 * (1.0 - p) * cfg.intensity,
        z=-1.5 * (1.0 - p),
        zoom=1.15 - 0.15 * p,
        pitch=12 * (1.0 - p),
        blur=0.6 * smooth_peak(t),
    )


# ============================================================
# 05 - DROP REVEAL
# ============================================================

def drop_reveal(t, cfg):
    p = clamp(t)
    drop = sin(p * pi / 2) ** 2

    return _frame(
        y=1.5 * drop * cfg.intensity,
        z=1.8 * drop,
        zoom=1.0 + 0.25 * drop,
        pitch=-12 * drop,
        blur=0.5 * drop,
    )


# ============================================================
# 06 - CRANE DOWN
# ============================================================

def crane_down(t, cfg):
    p = smoother(t)

    return _frame(
        y=2.0 * p * cfg.intensity,
        z=0.8 * p,
        zoom=1.0 - 0.08 * p,
        pitch=-8 * p,
        blur=0.15 * smooth_peak(t),
    )


# ============================================================
# 07 - CRANE UP
# ============================================================

def crane_up(t, cfg):
    p = smoother(t)

    return _frame(
        y=-2.0 * p * cfg.intensity,
        z=-0.8 * p,
        zoom=1.0 + 0.08 * p,
        pitch=8 * p,
        blur=0.15 * smooth_peak(t),
    )


# ============================================================
# 08 - ELEVATOR DROP
# ============================================================

def elevator_drop(t, cfg):
    p = clamp(t)
    movement = p ** 3

    return _frame(
        y=3.0 * movement * cfg.intensity,
        z=2.5 * movement,
        zoom=1.0 + 0.35 * movement,
        pitch=-5 * movement,
        blur=0.9 * smooth_peak(t),
        shake=0.05 * smooth_peak(t),
    )


# ============================================================
# 09 - ELEVATOR RISE
# ============================================================

def elevator_rise(t, cfg):
    p = clamp(t)
    movement = p ** 3

    return _frame(
        y=-3.0 * movement * cfg.intensity,
        z=-2.5 * movement,
        zoom=1.0 + 0.25 * movement,
        pitch=7 * movement,
        blur=0.7 * smooth_peak(t),
    )


# ============================================================
# 10 - SPIRAL DIVE
# ============================================================

def spiral_dive(t, cfg):
    p = clamp(t)
    angle = 2.0 * pi * p

    return _frame(
        x=0.35 * sin(angle * 2) * p,
        y=2.0 * p * cfg.intensity,
        z=2.5 * p,
        zoom=1.0 + 0.35 * p,
        roll=cfg.rotation * p,
        pitch=-18 * p,
        blur=0.9 * smooth_peak(t),
    )


# ============================================================
# 11 - CORKSCREW RISE
# ============================================================

def corkscrew_rise(t, cfg):
    p = clamp(t)
    angle = 2.0 * pi * p

    return _frame(
        x=0.4 * cos(angle * 2) * p,
        y=-2.0 * p * cfg.intensity,
        z=-2.0 * p,
        zoom=1.0 + 0.3 * p,
        roll=-cfg.rotation * p,
        pitch=15 * p,
        blur=0.7 * smooth_peak(t),
    )


# ============================================================
# 12 - TOP DOWN DIVE
# ============================================================

def top_down_dive(t, cfg):
    p = smoother(t)

    return _frame(
        y=2.8 * p * cfg.intensity,
        z=3.0 * p,
        zoom=1.0 + 0.45 * p,
        pitch=-75 * p,
        blur=0.8 * smooth_peak(t),
        focus=p,
    )


# ============================================================
# 13 - LOW ANGLE RISE
# ============================================================

def low_angle_rise(t, cfg):
    p = smoother(t)

    return _frame(
        y=-1.8 * p * cfg.intensity,
        z=-1.0 * p,
        zoom=1.0 + 0.2 * p,
        pitch=35 * p,
        blur=0.4 * smooth_peak(t),
        focus=1.0 - p,
    )


# ============================================================
# 14 - VERTICAL WHIP DOWN
# ============================================================

def vertical_whip_down(t, cfg):
    p = clamp(t)
    velocity = sin(pi * p) ** 0.5

    return _frame(
        y=3.5 * p * cfg.intensity,
        z=2.0 * p,
        zoom=1.0 + 0.3 * p,
        pitch=-20 * p,
        blur=1.5 * velocity,
        shake=0.12 * velocity,
        impact=exp(-((p - 0.9) / 0.06) ** 2),
    )


# ============================================================
# 15 - VERTICAL WHIP UP
# ============================================================

def vertical_whip_up(t, cfg):
    p = clamp(t)
    velocity = sin(pi * p) ** 0.5

    return _frame(
        y=-3.5 * p * cfg.intensity,
        z=-2.0 * p,
        zoom=1.0 + 0.3 * p,
        pitch=20 * p,
        blur=1.5 * velocity,
        shake=0.12 * velocity,
        impact=exp(-((p - 0.9) / 0.06) ** 2),
    )


# ============================================================
# TRANSITION REGISTRY
# ============================================================

TRANSITIONS = {
    "vertical_dive": vertical_dive,
    "vertical_rise": vertical_rise,
    "dive_through": dive_through,
    "rise_reveal": rise_reveal,
    "drop_reveal": drop_reveal,
    "crane_down": crane_down,
    "crane_up": crane_up,
    "elevator_drop": elevator_drop,
    "elevator_rise": elevator_rise,
    "spiral_dive": spiral_dive,
    "corkscrew_rise": corkscrew_rise,
    "top_down_dive": top_down_dive,
    "low_angle_rise": low_angle_rise,
    "vertical_whip_down": vertical_whip_down,
    "vertical_whip_up": vertical_whip_up,
}


# ============================================================
# VERTICAL DIVE ENGINE
# ============================================================

class VerticalDiveEngine:

    def __init__(self, config=None):
        self.config = config or VerticalConfig()

    def names(self):
        return list(TRANSITIONS.keys())

    def sample(self, name, t):
        if name not in TRANSITIONS:
            raise KeyError(
                f"Unknown vertical transition: {name}"
            )

        if not 0.0 <= t <= 1.0:
            raise ValueError(
                "Progress must be between 0 and 1."
            )

        return TRANSITIONS[name](t, self.config)

    def render_path(self, name, frames=60):
        if frames < 2:
            raise ValueError(
                "At least two frames are required."
            )

        return [
            self.sample(name, i / (frames - 1))
            for i in range(frames)
        ]


# ============================================================
# SELF TEST
# ============================================================

def self_test():
    engine = VerticalDiveEngine()

    for name in engine.names():
        path = engine.render_path(name, frames=30)

        assert len(path) == 30

        for frame in path:
            assert isinstance(frame, CameraFrame)
            assert frame.zoom > 0

    return {
        "status": "success",
        "engine": "VerticalDiveEngine",
        "transitions": len(engine.names()),
        "tested": True,
    }


if __name__ == "__main__":
    print(self_test())
