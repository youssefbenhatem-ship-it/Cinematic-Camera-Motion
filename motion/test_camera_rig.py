
from __future__ import annotations

import math

from motion.camera_physics import (
    Vector3,
    PhysicsConfig,
    CameraPhysicsController,
)

from motion.camera_rig import (
    CameraRigConfig,
    CinematicCameraRig,
)


def test_physics_engine():

    physics = CameraPhysicsController()

    physics.add_momentum(
        Vector3(2.0, 1.0, 0.5)
    )

    physics.add_impact(1.0)

    target = Vector3(5.0, 3.0, 10.0)

    for _ in range(120):

        physics.move_to(
            target,
            1.0 / 60.0,
        )

        result = physics.update(
            1.0 / 60.0
        )

        assert result["inertia"].is_finite()
        assert result["shake"].is_finite()

        assert math.isfinite(result["impact"])

    print("[PASS] Physics Engine")


def test_camera_rig():

    rig = CinematicCameraRig()

    rig.set_position(5.0, 3.0, 10.0)

    rig.set_zoom(1.5)

    rig.set_fov(35.0)

    rig.track(Vector3(0.0, 0.0, 0.0))

    rig.add_shake(0.5)

    rig.add_momentum(
        x=0.2,
        y=0.1,
        z=0.0,
    )

    for _ in range(120):

        state = rig.update(1.0 / 60.0)

        assert state.position.is_finite()
        assert state.rotation.is_finite()

        assert math.isfinite(state.zoom)
        assert math.isfinite(state.fov)

        assert state.zoom > 0
        assert state.fov > 0

    assert state.target is not None

    print("[PASS] Camera Rig")


def test_camera_reset():

    rig = CinematicCameraRig()

    rig.set_position(5.0, 4.0, 8.0)

    for _ in range(30):
        rig.update(1.0 / 60.0)

    rig.reset(Vector3(1.0, 2.0, 3.0))

    assert rig.position == Vector3(1.0, 2.0, 3.0)

    assert rig.zoom == 1.0

    assert rig.tracking_target is None

    print("[PASS] Camera Reset")


def test_no_physics_mode():

    config = CameraRigConfig(
        enable_physics=False
    )

    rig = CinematicCameraRig(config=config)

    rig.set_position(2.0, 3.0, 4.0)

    for _ in range(120):
        state = rig.update(1.0 / 60.0)

    assert state.position.is_finite()

    print("[PASS] No Physics Mode")


def run_all_tests():

    print("\nCINEMATIC CAMERA ENGINE X")
    print("INTEGRATION TEST SUITE")
    print("=" * 40)

    tests = [
        test_physics_engine,
        test_camera_rig,
        test_camera_reset,
        test_no_physics_mode,
    ]

    passed = 0

    for test in tests:

        try:
            test()
            passed += 1

        except Exception as error:

            print(
                f"[FAIL] {test.__name__}: {error}"
            )

    print("=" * 40)

    print(
        f"RESULT: {passed}/{len(tests)} tests passed"
    )

    return passed == len(tests)


if __name__ == "__main__":

    success = run_all_tests()

    if not success:
        raise SystemExit(1)
