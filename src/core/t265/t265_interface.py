#!/usr/bin/env python3
"""
Interface T265 asynchrone pour l'intégration Intel RealSense T265
"""

import asyncio
from typing import Optional
import pyrealsense2 as rs

from src.core.t265.poc import (
    DroneStateT265, Translation3D, LinearVelocity3D, LinearAcceleration3D,
    AngularVelocity3D, AngularAcceleration3D, QuaternionXYZW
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
