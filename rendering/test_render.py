
from transitions.orbit_360 import (
    Orbit360Engine,
    OrbitConfig,
)

from rendering.render_engine import VideoRenderEngine

camera_engine = Orbit360Engine(
    OrbitConfig(duration=1.5)
)

renderer = VideoRenderEngine(
    width=1920,
    height=1080,
    fps=30,
)

result = renderer.render_transition(
    video_a="input_a.mp4",
    video_b="input_b.mp4",
    output_path="output/orbit_reveal.mp4",
    sampler=lambda t: camera_engine.sample(
        "orbit_360_reveal", t
    ),
    duration=1.5,
    transition_name="orbit_360_reveal",
)

print(result)
