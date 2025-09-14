#!/usr/bin/env python3
import math
from typing import List, Tuple

import pytest

from src.core.t265.t265_interface import Calibration, apply_calibration, T265Async
from src.core.t265.poc import (
    DroneStateT265,
    Translation3D,
    LinearVelocity3D,
    LinearAcceleration3D,
    AngularVelocity3D,
    AngularAcceleration3D,
    QuaternionXYZW,
)


def quat_normalize(q: QuaternionXYZW) -> QuaternionXYZW:
    n = math.sqrt(q.x * q.x + q.y * q.y + q.z * q.z + q.w * q.w)
    if n == 0.0:
        return QuaternionXYZW(0.0, 0.0, 0.0, 1.0)
    inv = 1.0 / n
    return QuaternionXYZW(q.x * inv, q.y * inv, q.z * inv, q.w * inv)


def quat_conj(q: QuaternionXYZW) -> QuaternionXYZW:
    return QuaternionXYZW(-q.x, -q.y, -q.z, q.w)


def quat_mul(a: QuaternionXYZW, b: QuaternionXYZW) -> QuaternionXYZW:
    ax, ay, az, aw = a.x, a.y, a.z, a.w
    bx, by, bz, bw = b.x, b.y, b.z, b.w
    x = aw * bx + ax * bw + ay * bz - az * by
    y = aw * by - ax * bz + ay * bw + az * bx
    z = aw * bz + ax * by - ay * bx + az * bw
    w = aw * bw - ax * bx - ay * by - az * bz
    return QuaternionXYZW(x, y, z, w)


def quat_from_euler(roll: float, pitch: float, yaw: float) -> QuaternionXYZW:
    cr = math.cos(roll * 0.5)
    sr = math.sin(roll * 0.5)
    cp = math.cos(pitch * 0.5)
    sp = math.sin(pitch * 0.5)
    cy = math.cos(yaw * 0.5)
    sy = math.sin(yaw * 0.5)
    w = cr * cp * cy + sr * sp * sy
    x = sr * cp * cy - cr * sp * sy
    y = cr * sp * cy + sr * cp * sy
    z = cr * cp * sy - sr * sp * cy
    return quat_normalize(QuaternionXYZW(x, y, z, w))


def rotate_vec(v: Tuple[float, float, float], q: QuaternionXYZW) -> Tuple[float, float, float]:
    qv = QuaternionXYZW(v[0], v[1], v[2], 0.0)
    qn = quat_normalize(q)
    qc = quat_conj(qn)
    r = quat_mul(quat_mul(qn, qv), qc)
    return (r.x, r.y, r.z)


def make_state(p: Tuple[float, float, float], q: QuaternionXYZW) -> DroneStateT265:
    return DroneStateT265(
        translation=Translation3D(*p),
        velocity=LinearVelocity3D(0.0, 0.0, 0.0),
        acceleration=LinearAcceleration3D(0.0, 0.0, 0.0),
        angular_velocity=AngularVelocity3D(0.0, 0.0, 0.0),
        angular_acceleration=AngularAcceleration3D(0.0, 0.0, 0.0),
        rotation=quat_normalize(q),
    )


@pytest.mark.asyncio
async def test_get_state_equals_get_calibrated_state_for_none_and_identity(monkeypatch):
    t = T265Async()

    raw_state = make_state((1.0, 2.0, 3.0), quat_from_euler(0.1, -0.2, 0.3))

    async def fake_get_state():
        return raw_state

    # monkeypatch get_state to avoid hardware dependency
    monkeypatch.setattr(t, "get_state", fake_get_state)

    # Case 1: no calibration set -> calibrated == raw
    s_none = await t.get_calibrated_state()
    assert s_none.translation.x == pytest.approx(raw_state.translation.x)
    assert s_none.translation.y == pytest.approx(raw_state.translation.y)
    assert s_none.translation.z == pytest.approx(raw_state.translation.z)
    assert s_none.rotation.w == pytest.approx(raw_state.rotation.w)
    assert s_none.rotation.x == pytest.approx(raw_state.rotation.x)
    assert s_none.rotation.y == pytest.approx(raw_state.rotation.y)
    assert s_none.rotation.z == pytest.approx(raw_state.rotation.z)

    # Case 2: identity calibration -> calibrated == raw
    t.set_calibration(Calibration.identity())
    s_id = await t.get_calibrated_state()
    assert s_id.translation.x == pytest.approx(raw_state.translation.x)
    assert s_id.translation.y == pytest.approx(raw_state.translation.y)
    assert s_id.translation.z == pytest.approx(raw_state.translation.z)
    assert s_id.rotation.w == pytest.approx(raw_state.rotation.w)
    assert s_id.rotation.x == pytest.approx(raw_state.rotation.x)
    assert s_id.rotation.y == pytest.approx(raw_state.rotation.y)
    assert s_id.rotation.z == pytest.approx(raw_state.rotation.z)


def _fifteen_calibrations() -> List[Calibration]:
    deg = math.radians
    configs: List[Tuple[Tuple[float, float, float], Tuple[float, float, float]]] = [
        ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
        ((1.0, 0.0, 0.0), (0.0, 0.0, deg(90))),
        ((0.0, 1.0, 0.0), (0.0, deg(90), 0.0)),
        ((0.0, 0.0, 1.0), (deg(90), 0.0, 0.0)),
        ((-0.5, 2.0, 0.0), (0.0, 0.0, deg(180))),
        ((2.0, -1.0, 0.5), (0.0, deg(45), deg(45))),
        ((-1.0, -1.0, -1.0), (deg(45), 0.0, deg(45))),
        ((3.0, 0.0, -2.0), (deg(-45), deg(30), 0.0)),
        ((0.3, 0.4, 0.5), (deg(10), deg(20), deg(30))),
        ((-2.0, 4.0, 1.0), (deg(0), deg(-30), deg(120))),
        ((0.0, -3.0, 2.0), (deg(90), deg(90), 0.0)),
        ((1.5, 1.5, 1.5), (deg(0), deg(0), deg(-90))),
        ((-1.2, 0.8, -0.4), (deg(-60), deg(0), deg(60))),
        ((0.0, 0.0, -2.5), (deg(15), deg(-15), deg(15))),
        ((4.2, -3.3, 2.1), (deg(33), deg(17), deg(-21))),
    ]
    cals: List[Calibration] = []
    for pos, rpy in configs:
        q = quat_from_euler(*rpy)
        cals.append(Calibration(position_ref=Translation3D(*pos), rotation_ref=q))
    return cals


def _zero_state_like(cal: Calibration) -> DroneStateT265:
    return make_state((cal.position_ref.x, cal.position_ref.y, cal.position_ref.z), cal.rotation_ref)


def _almost_equal_quat(a: QuaternionXYZW, b: QuaternionXYZW, tol: float = 1e-6) -> bool:
    return (
        math.isclose(a.x, b.x, abs_tol=tol)
        and math.isclose(a.y, b.y, abs_tol=tol)
        and math.isclose(a.z, b.z, abs_tol=tol)
        and math.isclose(a.w, b.w, abs_tol=tol)
    )


def _almost_equal_vec3(a: Tuple[float, float, float], b: Tuple[float, float, float], tol: float = 1e-6) -> bool:
    return (
        math.isclose(a[0], b[0], abs_tol=tol)
        and math.isclose(a[1], b[1], abs_tol=tol)
        and math.isclose(a[2], b[2], abs_tol=tol)
    )


def test_apply_calibration_on_15_configs_reference_and_delta():
    cals = _fifteen_calibrations()

    # Pour chaque calibration, vérifier:
    # 1) L'état égal à la référence est mappé sur (0,0,0) et quaternion identité
    # 2) Un delta construit comme p = p_ref + R_ref * delta_p et q = q_ref ⊗ q_delta
    #    est mappé sur (delta_p, q_delta)
    delta_positions = [
        (0.0, 0.0, 0.0),
        (0.5, -0.2, 1.0),
        (-1.0, 0.3, -0.4),
    ]
    delta_orientations = [
        quat_from_euler(0.0, 0.0, 0.0),
        quat_from_euler(0.1, -0.2, 0.3),
        quat_from_euler(-0.5, 0.25, -0.1),
    ]

    for cal in cals:
        # 1) Référence
        s_ref = _zero_state_like(cal)
        s_cal = apply_calibration(s_ref, cal)
        assert s_cal.translation.x == pytest.approx(0.0, abs=1e-6)
        assert s_cal.translation.y == pytest.approx(0.0, abs=1e-6)
        assert s_cal.translation.z == pytest.approx(0.0, abs=1e-6)
        assert _almost_equal_quat(s_cal.rotation, QuaternionXYZW(0.0, 0.0, 0.0, 1.0))

        # 2) Deltas
        for dp in delta_positions:
            for qd in delta_orientations:
                # Construire un état brut à partir de la calibration + deltas
                # p = p_ref + R_ref * delta_p
                delta_rotated = rotate_vec(dp, cal.rotation_ref)
                p_world = (
                    cal.position_ref.x + delta_rotated[0],
                    cal.position_ref.y + delta_rotated[1],
                    cal.position_ref.z + delta_rotated[2],
                )
                # q = q_ref ⊗ q_delta
                q_world = quat_mul(cal.rotation_ref, qd)

                s_world = make_state(p_world, q_world)
                s_cal2 = apply_calibration(s_world, cal)

                # Attendus: delta_p et q_delta
                assert _almost_equal_vec3(
                    (s_cal2.translation.x, s_cal2.translation.y, s_cal2.translation.z), dp
                )
                assert _almost_equal_quat(s_cal2.rotation, qd)


def test_apply_calibration_identity_keeps_state_unchanged():
    cal = Calibration.identity()
    s = make_state((1.2, -0.7, 0.33), quat_from_euler(0.2, -0.1, 0.5))
    out = apply_calibration(s, cal)
    assert out.translation.x == pytest.approx(s.translation.x)
    assert out.translation.y == pytest.approx(s.translation.y)
    assert out.translation.z == pytest.approx(s.translation.z)
    assert _almost_equal_quat(out.rotation, s.rotation)


@pytest.mark.asyncio
async def test_calibrate_uses_current_state_as_reference(monkeypatch):
    t = T265Async()

    ref_state = make_state((2.0, -1.0, 0.5), quat_from_euler(0.3, -0.4, 0.2))

    async def fake_get_state():
        return ref_state

    monkeypatch.setattr(t, "get_state", fake_get_state)

    # Calibrate from this state
    _ = await t.calibrate()

    # Now calibrated state should be origin + identity
    cal_state = await t.get_calibrated_state()
    assert cal_state.translation.x == pytest.approx(0.0, abs=1e-6)
    assert cal_state.translation.y == pytest.approx(0.0, abs=1e-6)
    assert cal_state.translation.z == pytest.approx(0.0, abs=1e-6)
    assert _almost_equal_quat(cal_state.rotation, QuaternionXYZW(0.0, 0.0, 0.0, 1.0))


def test_set_calibration_type_check():
    t = T265Async()
    with pytest.raises(TypeError):
        t.set_calibration(object())  # type: ignore[arg-type]


def test_apply_calibration_rotates_linear_and_angular_vectors():
    # Choose a calibration with a rotation
    cal = Calibration(
        position_ref=Translation3D(1.0, -2.0, 0.5),
        rotation_ref=quat_from_euler(0.2, -0.1, 0.3),
    )

    # Define desired local vectors (expected after calibration)
    v_local = (0.3, -0.4, 0.7)
    a_local = (-0.2, 0.5, 0.1)
    w_local = (0.01, -0.02, 0.03)
    alpha_local = (0.04, -0.01, 0.02)

    # Build world vectors by applying rotation_ref to local
    v_world = rotate_vec(v_local, cal.rotation_ref)
    a_world = rotate_vec(a_local, cal.rotation_ref)
    w_world = rotate_vec(w_local, cal.rotation_ref)
    alpha_world = rotate_vec(alpha_local, cal.rotation_ref)

    # Position: local delta -> rotate to world and add ref
    dp_local = (0.6, -0.1, 0.2)
    dp_world = rotate_vec(dp_local, cal.rotation_ref)
    p_world = (
        cal.position_ref.x + dp_world[0],
        cal.position_ref.y + dp_world[1],
        cal.position_ref.z + dp_world[2],
    )

    # Orientation: q = q_ref ⊗ q_delta
    q_delta = quat_from_euler(-0.15, 0.25, -0.05)
    q_world = quat_mul(cal.rotation_ref, q_delta)

    s_world = DroneStateT265(
        translation=Translation3D(*p_world),
        velocity=LinearVelocity3D(*v_world),
        acceleration=LinearAcceleration3D(*a_world),
        angular_velocity=AngularVelocity3D(*w_world),
        angular_acceleration=AngularAcceleration3D(*alpha_world),
        rotation=q_world,
    )

    out = apply_calibration(s_world, cal)

    assert _almost_equal_vec3((out.translation.x, out.translation.y, out.translation.z), dp_local)
    assert _almost_equal_vec3((out.velocity.x, out.velocity.y, out.velocity.z), v_local)
    assert _almost_equal_vec3((out.acceleration.x, out.acceleration.y, out.acceleration.z), a_local)
    assert _almost_equal_vec3((out.angular_velocity.x, out.angular_velocity.y, out.angular_velocity.z), w_local)
    assert _almost_equal_vec3((out.angular_acceleration.x, out.angular_acceleration.y, out.angular_acceleration.z), alpha_local)
    assert _almost_equal_quat(out.rotation, quat_normalize(q_delta))


def test_apply_calibration_normalizes_reference_quaternion():
    # Create a non-normalized quaternion for reference
    q_ref = quat_from_euler(0.3, -0.2, 0.4)
    q_ref_scaled = QuaternionXYZW(q_ref.x * 2.0, q_ref.y * 2.0, q_ref.z * 2.0, q_ref.w * 2.0)
    cal = Calibration(position_ref=Translation3D(0.0, 0.0, 0.0), rotation_ref=q_ref_scaled)

    dp_local = (0.2, 0.3, -0.1)
    q_delta = quat_from_euler(0.05, -0.07, 0.02)

    # Build world from local using normalized q_ref
    dp_world = rotate_vec(dp_local, q_ref)
    q_world = quat_mul(q_ref, q_delta)
    s_world = make_state((dp_world[0], dp_world[1], dp_world[2]), q_world)

    out = apply_calibration(s_world, cal)
    assert _almost_equal_vec3((out.translation.x, out.translation.y, out.translation.z), dp_local)
    assert _almost_equal_quat(out.rotation, quat_normalize(q_delta))

