#!/usr/bin/env python3
# t265_poc.py
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Tuple
import numpy as np

# --- Intel RealSense ---
import pyrealsense2 as rs

# =========================
# Tes dataclasses (inchangées)
# =========================

from numpy.typing import NDArray

@dataclass
class Translation3D:
    x: float = 0.0; y: float = 0.0; z: float = 0.0
    def to_array(self) -> NDArray[np.float64]: return np.array([self.x, self.y, self.z], dtype=np.float64)
    @classmethod
    def from_array(cls, a: NDArray[np.float64]) -> "Translation3D": return cls(x=float(a[0]), y=float(a[1]), z=float(a[2]))

@dataclass
class LinearVelocity3D:
    x: float = 0.0; y: float = 0.0; z: float = 0.0
    def to_array(self) -> NDArray[np.float64]: return np.array([self.x, self.y, self.z], dtype=np.float64)
    @classmethod
    def from_array(cls, a: NDArray[np.float64]) -> "LinearVelocity3D": return cls(x=float(a[0]), y=float(a[1]), z=float(a[2]))

@dataclass
class LinearAcceleration3D:
    x: float = 0.0; y: float = 0.0; z: float = 0.0
    def to_array(self) -> NDArray[np.float64]: return np.array([self.x, self.y, self.z], dtype=np.float64)
    @classmethod
    def from_array(cls, a: NDArray[np.float64]) -> "LinearAcceleration3D": return cls(x=float(a[0]), y=float(a[1]), z=float(a[2]))

@dataclass
class AngularVelocity3D:
    x: float = 0.0; y: float = 0.0; z: float = 0.0
    def to_array(self) -> NDArray[np.float64]: return np.array([self.x, self.y, self.z], dtype=np.float64)
    @classmethod
    def from_array(cls, a: NDArray[np.float64]) -> "AngularVelocity3D": return cls(x=float(a[0]), y=float(a[1]), z=float(a[2]))

@dataclass
class AngularAcceleration3D:
    x: float = 0.0; y: float = 0.0; z: float = 0.0
    def to_array(self) -> NDArray[np.float64]: return np.array([self.x, self.y, self.z], dtype=np.float64)
    @classmethod
    def from_array(cls, a: NDArray[np.float64]) -> "AngularAcceleration3D": return cls(x=float(a[0]), y=float(a[1]), z=float(a[2]))

@dataclass
class QuaternionXYZW:
    x: float = 0.0; y: float = 0.0; z: float = 0.0; w: float = 1.0
    def to_array(self) -> NDArray[np.float64]: return np.array([self.x, self.y, self.z, self.w], dtype=np.float64)
    @classmethod
    def from_array(cls, a: NDArray[np.float64]) -> "QuaternionXYZW": return cls(x=float(a[0]), y=float(a[1]), z=float(a[2]), w=float(a[3]))
    def to_euler_rpy(self) -> tuple[float, float, float]:
        x, y, z, w = self.x, self.y, self.z, self.w
        sinr_cosp = 2.0 * (w * x + y * z)
        cosr_cosp = 1.0 - 2.0 * (x * x + y * y)
        roll = math.atan2(sinr_cosp, cosr_cosp)
        sinp = 2.0 * (w * y - z * x)
        pitch = math.copysign(math.pi / 2.0, sinp) if abs(sinp) >= 1.0 else math.asin(sinp)
        siny_cosp = 2.0 * (w * z + x * y)
        cosy_cosp = 1.0 - 2.0 * (y * y + z * z)
        yaw = math.atan2(siny_cosp, cosy_cosp)
        return roll, pitch, yaw

@dataclass
class AngularRates3D:
    p: float = 0.0; q: float = 0.0; r: float = 0.0
    def to_array(self) -> np.ndarray: return np.array([self.p, self.q, self.r], dtype=np.float64)

@dataclass
class DroneStateT265:
    translation: Translation3D = field(default_factory=Translation3D)                 # [m]
    velocity: LinearVelocity3D = field(default_factory=LinearVelocity3D)             # [m/s]
    acceleration: LinearAcceleration3D = field(default_factory=LinearAcceleration3D) # [m/s^2]
    angular_velocity: AngularVelocity3D = field(default_factory=AngularVelocity3D)   # [rad/s]
    angular_acceleration: AngularAcceleration3D = field(default_factory=AngularAcceleration3D) # [rad/s^2]
    rotation: QuaternionXYZW = field(default_factory=QuaternionXYZW)                 # (x,y,z,w)
    def euler_rpy(self) -> tuple[float, float, float]: return self.rotation.to_euler_rpy()

# =========================
# Helpers
# =========================

def drone_state_from_rs_pose(p: rs.pose) -> DroneStateT265:
    """Convertit rs.pose_data -> DroneStateT265 (unités T265 natives)."""
    t = Translation3D(p.translation.x, p.translation.y, p.translation.z)
    v = LinearVelocity3D(p.velocity.x, p.velocity.y, p.velocity.z)
    a = LinearAcceleration3D(p.acceleration.x, p.acceleration.y, p.acceleration.z)
    w = AngularVelocity3D(p.angular_velocity.x, p.angular_velocity.y, p.angular_velocity.z)           # [rad/s]
    alpha = AngularAcceleration3D(p.angular_acceleration.x, p.angular_acceleration.y, p.angular_acceleration.z)  # [rad/s^2]
    q = QuaternionXYZW(p.rotation.x, p.rotation.y, p.rotation.z, p.rotation.w)
    return DroneStateT265(t, v, a, w, alpha, q)


def format_state(s: DroneStateT265) -> str:
    r, p, y = s.euler_rpy()
    return (
        f"pos[m]=({s.translation.x:+.3f},{s.translation.y:+.3f},{s.translation.z:+.3f})  "
        f"vel[m/s]=({s.velocity.x:+.3f},{s.velocity.y:+.3f},{s.velocity.z:+.3f})  "
        f"angVel[rad/s]=({s.angular_velocity.x:+.3f},{s.angular_velocity.y:+.3f},{s.angular_velocity.z:+.3f})  "
        f"rpy[deg]=({math.degrees(r):+.1f},{math.degrees(p):+.1f},{math.degrees(y):+.1f})  "
        f"conf(trk,rel)=({int(pose_data.tracker_confidence)},{int(pose_data.mapper_confidence)})"
    )

# =========================
# Main loop
# =========================

if __name__ == "__main__":
    pipeline = rs.pipeline()
    cfg = rs.config()
    cfg.enable_stream(rs.stream.pose)  # T265 pose stream

    try:
        profile = pipeline.start(cfg)
        print("✅ T265 initialisé. Ctrl+C pour quitter.")
        # Optionnel: fixer la fréquence d'affichage
        while True:
            frames = pipeline.wait_for_frames()
            pose_frame = frames.get_pose_frame()
            if not pose_frame:
                continue

            pose_data = pose_frame.get_pose_data()  # rs.pose
            state = drone_state_from_rs_pose(pose_data)

            # Affichage compact
            r, p, y = state.euler_rpy()
            print(
                f"pos[m]=({state.translation.x:+.3f},{state.translation.y:+.3f},{state.translation.z:+.3f}) "
                f"vel[m/s]=({state.velocity.x:+.3f},{state.velocity.y:+.3f},{state.velocity.z:+.3f}) "
                f"angVel[rad/s]=({state.angular_velocity.x:+.3f},{state.angular_velocity.y:+.3f},{state.angular_velocity.z:+.3f}) "
                f"rpy[deg]=({math.degrees(r):+.1f},{math.degrees(p):+.1f},{math.degrees(y):+.1f}) "
                f"conf(trk,rel)=({pose_data.tracker_confidence},{pose_data.mapper_confidence})"
            )
            # petite pause pour ne pas spammer la console
            time.sleep(0.02)

    except KeyboardInterrupt:
        print("\n⏹️  Arrêt demandé par l'utilisateur.")
    except rs.error as e:
        print(f"❌ RealSense error: {e}")
    finally:
        try:
            pipeline.stop()
        except Exception:
            pass
