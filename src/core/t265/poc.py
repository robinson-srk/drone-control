#!/usr/bin/env python3
"""
Classes de données pour l'état du drone T265
"""

import numpy as np
from dataclasses import dataclass
from typing import Tuple


@dataclass
class Translation3D:
    """Position 3D en mètres"""
    x: float
    y: float
    z: float
    
    def to_array(self):
        """Convertit en numpy array"""
        return np.array([self.x, self.y, self.z], dtype=float)


@dataclass
class LinearVelocity3D:
    """Vitesse linéaire 3D en m/s"""
    x: float
    y: float
    z: float
    
    def to_array(self):
        """Convertit en numpy array"""
        return np.array([self.x, self.y, self.z], dtype=float)


@dataclass
class LinearAcceleration3D:
    """Accélération linéaire 3D en m/s²"""
    x: float
    y: float
    z: float
    
    def to_array(self):
        """Convertit en numpy array"""
        return np.array([self.x, self.y, self.z], dtype=float)


@dataclass
class AngularVelocity3D:
    """Vitesse angulaire 3D en rad/s"""
    x: float
    y: float
    z: float
    
    def to_array(self):
        """Convertit en numpy array"""
        return np.array([self.x, self.y, self.z], dtype=float)


@dataclass
class AngularAcceleration3D:
    """Accélération angulaire 3D en rad/s²"""
    x: float
    y: float
    z: float
    
    def to_array(self):
        """Convertit en numpy array"""
        return np.array([self.x, self.y, self.z], dtype=float)


@dataclass
class QuaternionXYZW:
    """Quaternion pour l'orientation (x, y, z, w)"""
    x: float
    y: float
    z: float
    w: float
    
    def to_array(self):
        """Convertit en numpy array"""
        return np.array([self.x, self.y, self.z, self.w], dtype=float)


@dataclass
class AngularRates3D:
    """Taux angulaires 3D en rad/s (roll, pitch, yaw)"""
    roll: float
    pitch: float
    yaw: float


@dataclass
class DroneStateT265:
    """État complet du drone depuis la T265"""
    translation: Translation3D
    velocity: LinearVelocity3D
    acceleration: LinearAcceleration3D
    angular_velocity: AngularVelocity3D
    angular_acceleration: AngularAcceleration3D
    rotation: QuaternionXYZW
    
    def euler_rpy(self) -> Tuple[float, float, float]:
        """Retourne les angles d'Euler (roll, pitch, yaw) en radians"""
        # Conversion simplifiée quaternion -> euler
        # Pour les tests, on retourne des valeurs par défaut
        return (0.0, 0.0, 0.0)


def drone_state_from_rs_pose(pose) -> DroneStateT265:
    """Convertit une pose RealSense en DroneStateT265"""
    # Cette fonction sera implémentée plus tard si nécessaire
    # Pour l'instant, retourne un état par défaut
    return DroneStateT265(
        translation=Translation3D(0.0, 0.0, 0.0),
        velocity=LinearVelocity3D(0.0, 0.0, 0.0),
        acceleration=LinearAcceleration3D(0.0, 0.0, 0.0),
        angular_velocity=AngularVelocity3D(0.0, 0.0, 0.0),
        angular_acceleration=AngularAcceleration3D(0.0, 0.0, 0.0),
        rotation=QuaternionXYZW(0.0, 0.0, 0.0, 1.0)
    )


def format_state(state: DroneStateT265) -> str:
    """Formate l'état du drone pour l'affichage"""
    pos = state.translation
    vel = state.velocity
    return f"Pos: ({pos.x:.3f}, {pos.y:.3f}, {pos.z:.3f}) Vel: ({vel.x:.3f}, {vel.y:.3f}, {vel.z:.3f})"
