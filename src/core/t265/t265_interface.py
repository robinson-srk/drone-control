#!/usr/bin/env python3
"""
Interface T265 asynchrone pour l'intégration Intel RealSense T265
"""

import asyncio
from typing import Optional
import pyrealsense2 as rs
from dataclasses import dataclass
import math

from src.core.t265.poc import (
    DroneStateT265, Translation3D, LinearVelocity3D, LinearAcceleration3D,
    AngularVelocity3D, AngularAcceleration3D, QuaternionXYZW
)


# ========= Calibration (interfaces uniquement) =========

@dataclass
class Calibration:
    position_ref: Translation3D
    rotation_ref: QuaternionXYZW

    @staticmethod
    def identity() -> "Calibration":
        return Calibration(
            position_ref=Translation3D(0.0, 0.0, 0.0),
            rotation_ref=QuaternionXYZW(0.0, 0.0, 0.0, 1.0),
        )


def apply_calibration(state: DroneStateT265, calibration: Calibration) -> DroneStateT265:
    """
    Applique la calibration (position_ref, rotation_ref) pour exprimer l'état
    dans le repère calibré où la pose de référence devient origine+identité.

    p_cal = q_ref^{-1} * (p - p_ref)
    q_cal = q_ref^{-1} ⊗ q
    (même rotation appliquée aux vitesses linéaires et angulaires)
    """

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

    def rotate_vec(v: Translation3D, q: QuaternionXYZW) -> Translation3D:
        # v' = q * v * q_conj (avec v comme quaternion [x,y,z,0])
        qn = quat_normalize(q)
        qc = quat_conj(qn)
        vx = QuaternionXYZW(v.x, v.y, v.z, 0.0)
        t = quat_mul(qn, vx)
        r = quat_mul(t, qc)
        return Translation3D(r.x, r.y, r.z)

    # Inverse de la rotation de référence
    q_ref_inv = quat_conj(quat_normalize(calibration.rotation_ref))

    # Position calibrée
    p = state.translation
    p_ref = calibration.position_ref
    p_delta = Translation3D(p.x - p_ref.x, p.y - p_ref.y, p.z - p_ref.z)
    p_cal = rotate_vec(p_delta, q_ref_inv)

    # Orientation calibrée
    q_cal = quat_mul(q_ref_inv, quat_normalize(state.rotation))
    q_cal = quat_normalize(q_cal)

    # Vitesse/accélération linéaires
    v_cal_v = rotate_vec(state.velocity, q_ref_inv)
    a_cal_v = rotate_vec(state.acceleration, q_ref_inv)

    # Vitesse/accélération angulaires
    w_cal_v = rotate_vec(state.angular_velocity, q_ref_inv)
    alpha_cal_v = rotate_vec(state.angular_acceleration, q_ref_inv)

    return DroneStateT265(
        translation=p_cal,
        velocity=LinearVelocity3D(v_cal_v.x, v_cal_v.y, v_cal_v.z),
        acceleration=LinearAcceleration3D(a_cal_v.x, a_cal_v.y, a_cal_v.z),
        angular_velocity=AngularVelocity3D(w_cal_v.x, w_cal_v.y, w_cal_v.z),
        angular_acceleration=AngularAcceleration3D(alpha_cal_v.x, alpha_cal_v.y, alpha_cal_v.z),
        rotation=q_cal,
    )

# ========= Conversion =========

def _state_from_pose(pose: rs.pose) -> DroneStateT265:
    """Convertit rs.pose_data -> DroneStateT265 (unités T265 natives)."""
    t = Translation3D(pose.translation.x, pose.translation.y, pose.translation.z)
    v = LinearVelocity3D(pose.velocity.x, pose.velocity.y, pose.velocity.z)
    a = LinearAcceleration3D(pose.acceleration.x, pose.acceleration.y, pose.acceleration.z)
    w = AngularVelocity3D(pose.angular_velocity.x, pose.angular_velocity.y, pose.angular_velocity.z)
    alpha = AngularAcceleration3D(
        pose.angular_acceleration.x, pose.angular_acceleration.y, pose.angular_acceleration.z
    )
    q = QuaternionXYZW(pose.rotation.x, pose.rotation.y, pose.rotation.z, pose.rotation.w)
    return DroneStateT265(t, v, a, w, alpha, q)


# ========= Client asynchrone =========

class T265Async:
    """
    Client asynchrone minimal pour la T265.

    - Initialisation paresseuse au premier appel de `get_state()`.
    - Une tâche d'acquisition met à jour l'état le plus récent.
    - `stop()` arrête l'acquisition et la caméra.
    """

    def __init__(self) -> None:
        self._pipeline: Optional[rs.pipeline] = None
        self._config: Optional[rs.config] = None
        self._task: Optional[asyncio.Task] = None
        self._running: bool = False

        self._latest: Optional[DroneStateT265] = None
        self._first_frame_ready: asyncio.Event = asyncio.Event()
        # Timeout d'attente de la première frame (sécurité si aucune caméra ou pas de flux)
        self._first_frame_timeout_s: float = 10.0

        # Calibration (optionnelle, persistance à venir)
        self._calibration: Optional[Calibration] = None

    # --- API publique ---

    async def get_state(self) -> DroneStateT265:
        """Retourne le dernier état disponible (initialise si besoin)."""
        await self._ensure_running()
        if self._latest is None:
            # Attente bornée: si pas de frame dans le délai, on lève une erreur explicite
            try:
                await asyncio.wait_for(self._first_frame_ready.wait(), timeout=self._first_frame_timeout_s)
            except asyncio.TimeoutError as exc:
                raise RuntimeError("T265: aucune frame de pose reçue dans le délai imparti") from exc
        return self._latest  # type: ignore[return-value]

    # alias demandé
    async def get_t265_state(self) -> DroneStateT265:
        return await self.get_state()

    async def get_calibrated_state(self) -> DroneStateT265:
        raw = await self.get_state()
        if self._calibration is None:
            return raw
        return apply_calibration(raw, self._calibration)

    async def calibrate(self) -> Calibration:
        raw = await self.get_state()
        self._calibration = Calibration(position_ref=raw.translation, rotation_ref=raw.rotation)
        return self._calibration

    def set_calibration(self, calibration: Calibration) -> None:
        if not isinstance(calibration, Calibration):
            raise TypeError("calibration doit être une instance de Calibration")
        self._calibration = calibration

    async def stop(self) -> None:
        """Arrête la tâche et coupe le pipeline."""
        if self._running:
            self._running = False
        if self._pipeline is not None:
            # arrêter la caméra avant d'attendre la fin de la tâche
            self._pipeline.stop()
        if self._task is not None:
            # laisser l'event loop réagir à l'arrêt
            await asyncio.sleep(0)
            self._task = None
        self._pipeline = None
        self._config = None
        self._first_frame_ready.clear()
        self._latest = None

    # --- Interne ---

    async def _ensure_running(self) -> None:
        if self._pipeline is None:
            # Vérifier explicitement la présence d'une T265 avant de démarrer
            ctx = rs.context()
            devices = ctx.query_devices()
            if len(devices) == 0:
                raise RuntimeError("T265 non détectée: aucune caméra RealSense connectée")
            t265_present = any(d.get_info(rs.camera_info.product_line) == 'T200' for d in devices)
            if not t265_present:
                raise RuntimeError("T265 non détectée: aucun device avec product_line 'T200'")

            self._pipeline = rs.pipeline()
            self._config = rs.config()
            self._config.enable_stream(rs.stream.pose)
            self._pipeline.start(self._config)
            self._running = True
            self._task = asyncio.create_task(self._acquisition_loop())

    async def _acquisition_loop(self) -> None:
        # boucle d'acquisition (bloquante) déportée via to_thread
        while self._running and self._pipeline is not None:
            frames = await asyncio.to_thread(self._pipeline.wait_for_frames)
            pose_frame = frames.get_pose_frame()
            if pose_frame:
                pose = pose_frame.get_pose_data()
                self._latest = _state_from_pose(pose)
                if not self._first_frame_ready.is_set():
                    self._first_frame_ready.set()


# ========= Exemple d'utilisation =========

async def example_usage():
    """Exemple d'utilisation de T265Async."""
    t265 = T265Async()
    
    try:
        # Obtenir l'état (initialise automatiquement)
        state = await t265.get_state()
        print(f"Position: {state.translation.x:.3f}, {state.translation.y:.3f}, {state.translation.z:.3f}")
        
        # Continuer à lire pendant quelques secondes
        for _ in range(50):  # ~5 secondes à 10Hz
            state = await t265.get_state()
            r, p, y = state.euler_rpy()
            print(f"RPY: {r:.2f}, {p:.2f}, {y:.2f}")
            await asyncio.sleep(0.1)
            
    finally:
        await t265.stop()


if __name__ == "__main__":
    asyncio.run(example_usage())
