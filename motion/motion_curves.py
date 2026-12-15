
from __future__ import annotations

import math
from typing import Callable


# ============================================================
# BASIC UTILITIES
# ============================================================

def clamp(t: float) -> float:
    return max(0.0, min(1.0, float(t)))


def lerp(start: float, end: float, t: float) -> float:
    return start + (end - start) * t


def smootherstep(t: float) -> float:
    t = clamp(t)
    return t * t * t * (t * (t * 6 - 15) + 10)


# ============================================================
# EASING CURVES
# ============================================================

def linear(t):
    return clamp(t)


def ease_in_quad(t):
    t = clamp(t)
    return t * t


def ease_out_quad(t):
    t = clamp(t)
    return 1 - (1 - t) ** 2


def ease_in_out_quad(t):
    t = clamp(t)
    return 2 * t * t if t < 0.5 else 1 - ((-2 * t + 2) ** 2) / 2


def ease_in_cubic(t):
    return clamp(t) ** 3


def ease_out_cubic(t):
    return 1 - (1 - clamp(t)) ** 3


def ease_in_out_cubic(t):
    t = clamp(t)
    if t < 0.5:
        return 4 * t ** 3
    return 1 - ((-2 * t + 2) ** 3) / 2


def ease_in_quart(t):
    return clamp(t) ** 4


def ease_out_quart(t):
    return 1 - (1 - clamp(t)) ** 4


def ease_in_out_quart(t):
    t = clamp(t)
    if t < 0.5:
        return 8 * t ** 4
    return 1 - ((-2 * t + 2) ** 4) / 2


def ease_in_expo(t):
    t = clamp(t)
    return 0 if t == 0 else 2 ** (10 * t - 10)


def ease_out_expo(t):
    t = clamp(t)
    return 1 if t == 1 else 1 - 2 ** (-10 * t)


def ease_in_out_expo(t):
    t = clamp(t)
    if t == 0 or t == 1:
        return t
    if t < 0.5:
        return 2 ** (20 * t - 10) / 2
    return (2 - 2 ** (-20 * t + 10)) / 2


def ease_in_circ(t):
    t = clamp(t)
    return 1 - math.sqrt(max(0, 1 - t * t))


def ease_out_circ(t):
    t = clamp(t)
    return math.sqrt(max(0, 1 - (t - 1) ** 2))


def ease_in_out_circ(t):
    t = clamp(t)
    if t < 0.5:
        return (1 - math.sqrt(1 - (2 * t) ** 2)) / 2
    return (math.sqrt(1 - (-2 * t + 2) ** 2) + 1) / 2


def ease_in_back(t, overshoot=1.70158):
    t = clamp(t)
    return (overshoot + 1) * t ** 3 - overshoot * t ** 2


def ease_out_back(t, overshoot=1.70158):
    t = clamp(t) - 1
    return 1 + (overshoot + 1) * t ** 3 + overshoot * t ** 2


def ease_in_out_back(t, overshoot=1.70158):
    t = clamp(t)
    c = overshoot * 1.525

    if t < 0.5:
        return ((2 * t) ** 2 * ((c + 1) * 2 * t - c)) / 2

    return (
        ((2 * t - 2) ** 2 *
         ((c + 1) * (t * 2 - 2) + c) + 2) / 2
    )


def ease_out_elastic(t, amplitude=1.0, period=0.3):
    t = clamp(t)

    if t == 0 or t == 1:
        return t

    s = period / (2 * math.pi) * math.asin(
        1 / amplitude
    ) if amplitude >= 1 else period / 4

    return (
        amplitude *
        2 ** (-10 * t) *
        math.sin((t - s) * 2 * math.pi / period)
        + 1
    )


def ease_out_bounce(t):
    t = clamp(t)
    n = 7.5625
    d = 2.75

    if t < 1 / d:
        return n * t * t

    if t < 2 / d:
        t -= 1.5 / d
        return n * t * t + 0.75

    if t < 2.5 / d:
        t -= 2.25 / d
        return n * t * t + 0.9375

    t -= 2.625 / d
    return n * t * t + 0.984375


# ============================================================
# CINEMATIC CURVE REGISTRY
# ============================================================

CURVES: dict[str, Callable] = {
    "linear": linear,
    "smooth": smootherstep,
    "ease_in_quad": ease_in_quad,
    "ease_out_quad": ease_out_quad,
    "ease_in_out_quad": ease_in_out_quad,
    "ease_in_cubic": ease_in_cubic,
    "ease_out_cubic": ease_out_cubic,
    "ease_in_out_cubic": ease_in_out_cubic,
    "ease_in_quart": ease_in_quart,
    "ease_out_quart": ease_out_quart,
    "ease_in_out_quart": ease_in_out_quart,
    "ease_in_expo": ease_in_expo,
    "ease_out_expo": ease_out_expo,
    "ease_in_out_expo": ease_in_out_expo,
    "ease_in_circ": ease_in_circ,
    "ease_out_circ": ease_out_circ,
    "ease_in_out_circ": ease_in_out_circ,
    "ease_in_back": ease_in_back,
    "ease_out_back": ease_out_back,
    "ease_in_out_back": ease_in_out_back,
    "ease_out_elastic": ease_out_elastic,
    "ease_out_bounce": ease_out_bounce,
}


# ============================================================
# MOTION CURVE ENGINE
# ============================================================

class MotionCurveEngine:

    def __init__(self, default_curve="smooth"):
        if default_curve not in CURVES:
            raise ValueError(
                f"Unknown curve: {default_curve}"
            )

        self.default_curve = default_curve

    def names(self):
        return list(CURVES.keys())

    def evaluate(self, name, progress):
        if name not in CURVES:
            raise KeyError(
                f"Unknown curve: {name}"
            )

        if not math.isfinite(float(progress)):
            raise ValueError("Progress must be finite.")

        return CURVES[name](clamp(progress))

    def map(
        self,
        start,
        end,
        progress,
        curve=None,
    ):
        curve = curve or self.default_curve

        t = self.evaluate(curve, progress)

        return lerp(start, end, t)

    def velocity(
        self,
        name,
        progress,
        epsilon=0.001,
    ):
        a = max(0.0, progress - epsilon)
        b = min(1.0, progress + epsilon)

        if a == b:
            return 0.0

        return (
            self.evaluate(name, b) -
            self.evaluate(name, a)
        ) / (b - a)

    def sample(
        self,
        name,
        frame_count=60,
    ):
        if frame_count < 2:
            raise ValueError(
                "frame_count must be at least 2."
            )

        return [
            self.evaluate(
                name,
                i / (frame_count - 1),
            )
            for i in range(frame_count)
        ]


# ============================================================
# MOTION BLENDING
# ============================================================

def blend_curves(
    curve_a,
    curve_b,
    progress,
    blend=0.5,
):
    blend = clamp(blend)

    a = CURVES[curve_a](progress)
    b = CURVES[curve_b](progress)

    return lerp(a, b, blend)


# ============================================================
# SPEED RAMP
# ============================================================

def speed_ramp(
    progress,
    acceleration=2.0,
    deceleration=2.0,
):
    t = clamp(progress)

    accel = max(0.1, acceleration)
    decel = max(0.1, deceleration)

    start = t ** accel
    end = 1 - (1 - t) ** decel

    return lerp(start, end, 0.5)


# ============================================================
# TEST
# ============================================================

def self_test():
    engine = MotionCurveEngine()

    for name in engine.names():
        values = engine.sample(name, 101)

        assert len(values) == 101
        assert all(
            math.isfinite(value)
            for value in values
        )

        assert abs(values[0]) < 1e-9
        assert abs(values[-1] - 1.0) < 1e-9

    return {
        "status": "success",
        "curves": len(engine.names()),
        "tested": True,
    }


if __name__ == "__main__":
    print(self_test())
