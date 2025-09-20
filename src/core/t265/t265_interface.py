#!/usr/bin/env python3
"""
Interface T265 asynchrone pour l'intégration Intel RealSense T265
"""

import asyncio
from typing import Optional, Tuple
import pyrealsense2 as rs
from dataclasses import dataclass
import math

from src.core.t265.poc import (
    DroneStateT265, Translation3D, LinearVelocity3D, LinearAcceleration3D,
    AngularVelocity3D, AngularAcceleration3D, QuaternionXYZW
)


def rpy_from_R_rel_project(R: list[list[float]], *,
                           swap_pitch_roll: bool = True,
                           pitch_forward_negative: bool = True) -> Tuple[float, float, float]:
    """
    Extrait (roll, pitch, yaw) en degrés à partir d'une matrice de rotation relative R_rel,
    dans le repère PROJET (x=avant, y=gauche, z=haut).

    Convention d'extraction:
      - On utilise la factorisation ZYX (intrinsic) standard:
            R_rel = Rz(yaw) @ Ry(pitch) @ Rx(roll)
        → formules robustes:
            roll  = atan2(R[2,1], R[2,2])
            pitch = asin(-R[2,0])
            yaw   = atan2(R[1,0], R[0,0])

    Options:
      - swap_pitch_roll: si True, on échange les deux angles avant application de signe.
      - pitch_forward_negative: si True, on renverse le signe du pitch (nez vers l'avant -> pitch < 0).
    """
    r20, r21, r22 = R[2][0], R[2][1], R[2][2]
    r10, r00 = R[1][0], R[0][0]

    roll_rad  = math.atan2(r21, r22)      # rotation autour de x (bank)
    pitch_rad = math.asin(-r20)           # rotation autour de y (nose up/down)
    yaw_rad   = math.atan2(r10, r00)      # rotation autour de z (heading)

    # Converti en degrés
    roll_deg  = math.degrees(roll_rad)
    pitch_deg = math.degrees(pitch_rad)
    yaw_deg   = math.degrees(yaw_rad)

    # Si ton montage (ou l'historique du code) a interverti les rôles
    if swap_pitch_roll:
        roll_deg, pitch_deg = pitch_deg, roll_deg

    # Convention projet: "incliner vers l'avant (nez vers le bas) → pitch < 0"
    if pitch_forward_negative:
        pitch_deg = -pitch_deg

    return roll_deg, pitch_deg, yaw_deg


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
    Calibration en 2 étages (matriciel, numpy) :

    Repères :
      m = repère 'map/world' T265 natif  (x droite, y bas, z avant)  [d'Intel]
      p = repère 'projet' voulu          (x avant,  y gauche, z haut)

    Objectifs :
      - Position/vitesse/accél (linéaires) exprimées en p **fixe** (gravity-up),
        donc: Δp_p = R_pm * (p_m - p_m_ref)  (pas de rotation par la ref).
        => "Je monte la caméra" => z_p augmente, quel que soit t₀.
      - Orientation relative à t₀ mais en p :
        R_cal = (R_pm R_ref_m)ᵀ (R_pm R_cur_m)  = R_ref_pᵀ R_cur_p

    Hypothèses usuelles T265 :
      - translation, velocity, acceleration sont fournis en 'map/world' (m)
      - angular_velocity, angular_acceleration sont en 'body' (cam) OU m :
        → ici on les exprime en p en supposant 'm'. Si besoin, adapte selon tes mesures.
    """
    import numpy as np
    import math

    AXIS_SIGNS_TRANSLIN = (-1.0, 1.0, 1.0) 

    # ---------- helpers quat/mat ----------
    def quat_normalize(q: QuaternionXYZW) -> QuaternionXYZW:
        n = math.sqrt(q.x*q.x + q.y*q.y + q.z*q.z + q.w*q.w) or 1.0
        return QuaternionXYZW(q.x/n, q.y/n, q.z/n, q.w/n)

    def quat_to_R(q: QuaternionXYZW) -> np.ndarray:
        # rotation 'from body to world' standard (x,y,z,w)
        x, y, z, w = q.x, q.y, q.z, q.w
        xx, yy, zz = x*x, y*y, z*z
        xy, xz, yz = x*y, x*z, y*z
        wx, wy, wz = w*x, w*y, w*z
        return np.array([
            [1 - 2*(yy+zz),     2*(xy - wz),     2*(xz + wy)],
            [    2*(xy + wz), 1 - 2*(xx+zz),     2*(yz - wx)],
            [    2*(xz - wy),     2*(yz + wx), 1 - 2*(xx+yy)],
        ], dtype=float)

    def R_to_quat(R: np.ndarray) -> QuaternionXYZW:
        m00, m01, m02 = R[0,0], R[0,1], R[0,2]
        m10, m11, m12 = R[1,0], R[1,1], R[1,2]
        m20, m21, m22 = R[2,0], R[2,1], R[2,2]
        tr = m00 + m11 + m22
        if tr > 0:
            S = math.sqrt(tr + 1.0) * 2.0
            w = 0.25 * S
            x = (m21 - m12) / S
            y = (m02 - m20) / S
            z = (m10 - m01) / S
        elif (m00 > m11) and (m00 > m22):
            S = math.sqrt(1.0 + m00 - m11 - m22) * 2.0
            w = (m21 - m12) / S
            x = 0.25 * S
            y = (m01 + m10) / S
            z = (m02 + m20) / S
        elif m11 > m22:
            S = math.sqrt(1.0 + m11 - m00 - m22) * 2.0
            w = (m02 - m20) / S
            x = (m01 + m10) / S
            y = 0.25 * S
            z = (m12 + m21) / S
        else:
            S = math.sqrt(1.0 + m22 - m00 - m11) * 2.0
            w = (m10 - m01) / S
            x = (m02 + m20) / S
            y = (m12 + m21) / S
            z = 0.25 * S
        # normalise
        n = math.sqrt(x*x + y*y + z*z + w*w) or 1.0
        return QuaternionXYZW(x/n, y/n, z/n, w/n)

    def v3_to_np(t: Translation3D) -> np.ndarray:
        return np.array([t.x, t.y, t.z], dtype=float)

    def np_to_v3(a: np.ndarray) -> Translation3D:
        return Translation3D(float(a[0]), float(a[1]), float(a[2]))

    # ---------- 1) Matrice fixe R_pm : map(m)->projet(p) ----------
    # m: (x right, y up, z forward)  ->  p: (x forward, y left, z up)
    # => [xp, yp, zp]^T = R_pm [xm, ym, zm]^T
    # xp <-  z_m   (avant)
    # yp <- -x_m   (gauche)
    # zp <-  y_m   (haut)
    R_pm = np.array([
        [ 0.0,  0.0, -1.0],   # xp = -z_m   (avant)
        [1.0,  0.0,  0.0],   # yp = -x_m   (gauche)
        [ 0.0,  1.0,  0.0],   # zp =  y_m   (haut)
    ], dtype=float)

    # ---------- 2) Récup état courant & ref ----------
    q_cur_m  = quat_normalize(state.rotation)
    q_ref_m  = quat_normalize(calibration.rotation_ref)

    R_cur_m  = quat_to_R(q_cur_m)   # body->map (convention standard RealSense)
    R_ref_m  = quat_to_R(q_ref_m)

    p_cur_m  = v3_to_np(state.translation)
    p_ref_m  = v3_to_np(calibration.position_ref)

    v_cur_m  = v3_to_np(state.velocity)
    a_cur_m  = v3_to_np(state.acceleration)

    w_cur_m  = v3_to_np(state.angular_velocity)        # hypothèse: déjà en m
    alpha_cur_m = v3_to_np(state.angular_acceleration) # idem

    # ---------- 3) Position/linéaires en p (repère fixe) ----------
    dp_m = p_cur_m - p_ref_m            # delta en map
    dp_p = R_pm @ dp_m                  # delta en projet (z=haut monde)

    v_p  = R_pm @ v_cur_m               # vitesses monde->projet
    a_p  = R_pm @ a_cur_m

    # ---------- 3b) Aligner X/Y sur le YAW de la référence (t0) ----------
    # Matrice ref en projet
    R_ref_p = R_pm @ R_ref_m

    # Yaw de la référence (ZYX)
    yaw_ref = math.atan2(R_ref_p[1,0], R_ref_p[0,0])
    cy, sy = math.cos(-yaw_ref), math.sin(-yaw_ref)
    Rz_minus_yaw = np.array([[cy, -sy, 0.0],
                             [sy,  cy, 0.0],
                             [0.0, 0.0, 1.0]], dtype=float)

    # Appliquer la correction de yaw sur les TRANSLATIONS et linéaires (Z inchangé)
    dp_p = Rz_minus_yaw @ dp_p
    v_p  = Rz_minus_yaw @ v_p
    a_p  = Rz_minus_yaw @ a_p

    # ---------- 3c) Flip optionnel des axes de translation ----------
    sx, sy, sz = AXIS_SIGNS_TRANSLIN
    S = np.diag([sx, sy, sz])
    dp_p = S @ dp_p
    v_p  = S @ v_p
    a_p  = S @ a_p

    # ---------- 4) Orientation relative en p ----------
    # R_cur_p = R_pm R_cur_m ; R_ref_p = R_pm R_ref_m
    R_cur_p = R_pm @ R_cur_m
    R_ref_p = R_pm @ R_ref_m
    # Orientation relative "réf -> courant" autour des axes de t0 (intrinsic X-Y-Z)
    R_rel = R_cur_p @ R_ref_p.T       # <<--- clé: ordre corrigé
    q_cal = R_to_quat(R_rel)

    # ---------- 5) Angulaires en p (si angulaires sont en m) ----------
    w_p     = R_pm @ w_cur_m
    alpha_p = R_pm @ alpha_cur_m

    return DroneStateT265(
        translation=np_to_v3(dp_p),
        velocity=LinearVelocity3D(*map(float, v_p)),
        acceleration=LinearAcceleration3D(*map(float, a_p)),
        angular_velocity=AngularVelocity3D(*map(float, w_p)),
        angular_acceleration=AngularAcceleration3D(*map(float, alpha_p)),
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
            # Même sans calibration, appliquer le remap T265->Projet
            identity_cal = Calibration.identity()
            return apply_calibration(raw, identity_cal)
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
