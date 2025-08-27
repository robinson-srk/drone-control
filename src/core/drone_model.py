#!/usr/bin/env python3
"""
Modèle physique du drone avec simulation des capteurs
"""

import numpy as np
import math
from dataclasses import dataclass, field
from numpy.typing import NDArray
import time
from typing import List, Dict, Any, Optional


# -------- Elementary types (each with x,y,z like the T265) --------

@dataclass
class Translation3D:
    """Translation [m]"""
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    def to_array(self) -> NDArray[np.float64]: return np.array([self.x, self.y, self.z], dtype=np.float64)
    @classmethod
    def from_array(cls, a: NDArray[np.float64]) -> "Translation3D": return cls(x=float(a[0]), y=float(a[1]), z=float(a[2]))

@dataclass
class LinearVelocity3D:
    """Linear velocity [m/s]"""
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    def to_array(self) -> NDArray[np.float64]: return np.array([self.x, self.y, self.z], dtype=np.float64)
    @classmethod
    def from_array(cls, a: NDArray[np.float64]) -> "LinearVelocity3D": return cls(x=float(a[0]), y=float(a[1]), z=float(a[2]))

@dataclass
class LinearAcceleration3D:
    """Linear acceleration [m/s^2]"""
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    def to_array(self) -> NDArray[np.float64]: return np.array([self.x, self.y, self.z], dtype=np.float64)
    @classmethod
    def from_array(cls, a: NDArray[np.float64]) -> "LinearAcceleration3D": return cls(x=float(a[0]), y=float(a[1]), z=float(a[2]))

@dataclass
class AngularVelocity3D:
    """Angular velocity [rad/s]"""
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    def to_array(self) -> NDArray[np.float64]: return np.array([self.x, self.y, self.z], dtype=np.float64)
    @classmethod
    def from_array(cls, a: NDArray[np.float64]) -> "AngularVelocity3D": return cls(x=float(a[0]), y=float(a[1]), z=float(a[2]))

@dataclass
class AngularAcceleration3D:
    """Angular acceleration [rad/s^2]"""
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    def to_array(self) -> NDArray[np.float64]: return np.array([self.x, self.y, self.z], dtype=np.float64)
    @classmethod
    def from_array(cls, a: NDArray[np.float64]) -> "AngularAcceleration3D": return cls(x=float(a[0]), y=float(a[1]), z=float(a[2]))

@dataclass
class QuaternionXYZW:
    """Rotation as quaternion (x,y,z,w)"""
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    w: float = 1.0
    def to_array(self) -> NDArray[np.float64]: return np.array([self.x, self.y, self.z, self.w], dtype=np.float64)
    @classmethod
    def from_array(cls, a: NDArray[np.float64]) -> "QuaternionXYZW": return cls(x=float(a[0]), y=float(a[1]), z=float(a[2]), w=float(a[3]))
    def to_euler_rpy(self) -> tuple[float, float, float]:
        """
        Convert quaternion (x,y,z,w) to Euler angles (roll, pitch, yaw) in radians.
        Convention: aerospace Tait-Bryan angles (X=roll, Y=pitch, Z=yaw).
        """
        x, y, z, w = self.x, self.y, self.z, self.w

        # roll (X)
        sinr_cosp = 2.0 * (w * x + y * z)
        cosr_cosp = 1.0 - 2.0 * (x * x + y * y)
        roll = math.atan2(sinr_cosp, cosr_cosp)

        # pitch (Y)
        sinp = 2.0 * (w * y - z * x)
        if abs(sinp) >= 1.0:
            pitch = math.copysign(math.pi / 2.0, sinp)  # clamp at 90°
        else:
            pitch = math.asin(sinp)

        # yaw (Z)
        siny_cosp = 2.0 * (w * z + x * y)
        cosy_cosp = 1.0 - 2.0 * (y * y + z * z)
        yaw = math.atan2(siny_cosp, cosy_cosp)

        return roll, pitch, yaw

@dataclass
class AngularRates3D:
    """Vitesses angulaires corps [rad/s] : p(roll), q(pitch), r(yaw)."""
    p: float = 0.0
    q: float = 0.0
    r: float = 0.0
    def to_array(self) -> np.ndarray:
        return np.array([self.p, self.q, self.r], dtype=np.float64)

# -------- T265 state (exact field names from rs.pose_data) --------

@dataclass
class DroneStateT265:
    """
    Matches librealsense T265 pose_data fields exactly.
    All values are relative to the origin at startup (T265 frame).
    """
    translation: Translation3D = field(default_factory=Translation3D)                 # [m]
    velocity: LinearVelocity3D = field(default_factory=LinearVelocity3D)             # [m/s]
    acceleration: LinearAcceleration3D = field(default_factory=LinearAcceleration3D) # [m/s^2]
    angular_velocity: AngularVelocity3D = field(default_factory=AngularVelocity3D)   # [rad/s]
    angular_acceleration: AngularAcceleration3D = field(default_factory=AngularAcceleration3D) # [rad/s^2]
    rotation: QuaternionXYZW = field(default_factory=QuaternionXYZW)                 # quaternion (x,y,z,w)

    def euler_rpy(self) -> tuple[float, float, float]:
        """Convenience: returns (roll, pitch, yaw) in radians derived from `rotation`."""
        return self.rotation.to_euler_rpy()


class DroneModel:
    """
    Modèle physique du drone avec simulation des capteurs
    """
    
    def __init__(self, mass=0.390, dt=0.01, enable_sensor_noise=True, enable_sensor_latency=True, thrust_error=0.8):
        """
        Initialise le modèle du drone
        
        Args:
            mass: Masse du drone en kg
            dt: Pas de temps de simulation en secondes
            enable_sensor_noise: Active le bruit des capteurs
            enable_sensor_latency: Active la latence des capteurs
            thrust_error: Facteur d'erreur sur la poussée (thrust_réel = thrust_commandé * thrust_error)
        """
        # Paramètres physiques
        self.mass = mass
        self.dt = dt
        self.g = 9.81  # Accélération gravitationnelle
        
        # Erreur sur la poussée (facteur multiplicatif)
        self.thrust_error = thrust_error
        
        # Limites de poussée
        self.min_thrust = 0.0      # Poussée minimale en N
        self.max_thrust = 25.38    # Poussée maximale en N (quad: 2 588 g ≈ 25.38 N)
        
        # Inertie (simplifiée - matrice diagonale)
        self.inertia = np.array([0.01, 0.01, 0.02])  # [Ixx, Iyy, Izz] en kg⋅m²
        
        # État actuel
        self.translation = np.zeros(3)  # Position [x, y, z] en m
        self.velocity = np.zeros(3)     # Vitesse [vx, vy, vz] en m/s
        self.acceleration = np.zeros(3) # Accélération [ax, ay, az] en m/s²
        
        # Orientation (quaternion)
        self.quaternion = np.array([0.0, 0.0, 0.0, 1.0])  # [x, y, z, w]
        
        # Vitesses angulaires
        self.angular_velocity = np.zeros(3)      # [ωx, ωy, ωz] en rad/s
        self.angular_acceleration = np.zeros(3)  # [αx, αy, αz] en rad/s²
        
        # Paramètres des capteurs
        self.enable_sensor_noise = enable_sensor_noise
        self.enable_sensor_latency = enable_sensor_latency
        
        # Bruit des capteurs (écart-type)
        self.position_noise_std = 0.01    # 1 cm
        self.velocity_noise_std = 0.05    # 5 cm/s
        self.acceleration_noise_std = 0.1  # 0.1 m/s²
        self.angular_noise_std = 0.01     # 0.01 rad ≈ 0.57°
        self.angular_velocity_noise_std = 0.05  # 0.05 rad/s
        
        # Latence des capteurs
        self.sensor_latency = 0.02  # 20 ms
        self.state_history = []
        self.max_history_length = int(self.sensor_latency / self.dt) + 1
        
        # Offsets d'angles des capteurs (roll, pitch, yaw) en radians
        self.angle_offsets = np.zeros(3)  # [roll_offset, pitch_offset, yaw_offset]
        
        # Temps de la dernière mesure
        self.last_measurement_time = 0.0
        
        # Niveaux de bruit actuels
        self.current_noise_levels = {
            'position': 0.0,
            'velocity': 0.0,
            'acceleration': 0.0,
            'angular': 0.0,
            'angular_velocity': 0.0
        }
        
        # Limites et dynamique des rates
        self.max_rate_rp  = 6.0     # [rad/s]
        self.max_rate_yaw = 4.5     # [rad/s]
        self.rate_tau     = 0.035   # réponse 1er ordre : ω_dot = (ω_cmd - ω)/tau
    
    def reset(self):
        """Remet à zéro l'état du drone"""
        self.translation = np.zeros(3)
        self.velocity = np.zeros(3)
        self.acceleration = np.zeros(3)
        self.quaternion = np.array([0.0, 0.0, 0.0, 1.0])
        self.angular_velocity = np.zeros(3)
        self.angular_acceleration = np.zeros(3)
        self.state_history.clear()
        self.last_measurement_time = 0.0
    
    def set_angle_offsets(self, roll_offset=0.0, pitch_offset=0.0, yaw_offset=0.0):
        """
        Définit les offsets d'angles des capteurs
        
        Args:
            roll_offset: Offset de roll en radians
            pitch_offset: Offset de pitch en radians
            yaw_offset: Offset de yaw en radians
        """
        self.angle_offsets = np.array([roll_offset, pitch_offset, yaw_offset], dtype=float)
    
    def set_thrust_error(self, thrust_error):
        """
        Définit l'erreur de poussée
        
        Args:
            thrust_error: Facteur d'erreur sur la poussée (thrust_réel = thrust_commandé * thrust_error)
        """
        self.thrust_error = thrust_error
    
    def get_thrust_error(self):
        """
        Retourne l'erreur de poussée actuelle
        
        Returns:
            float: Facteur d'erreur sur la poussée
        """
        return self.thrust_error
    
    def get_angle_offsets(self):
        """
        Retourne les offsets d'angles actuels
        
        Returns:
            np.ndarray: [roll_offset, pitch_offset, yaw_offset] en radians
        """
        return self.angle_offsets.copy()
    
    def set_state(self, position=None, velocity=None, angles=None, quaternion=None):
        """
        Définit l'état du drone
        
        Args:
            position: Position [x, y, z] en m
            velocity: Vitesse [vx, vy, vz] en m/s
            angles: Angles d'Euler [roll, pitch, yaw] en rad
            quaternion: Quaternion [x, y, z, w]
        """
        if position is not None:
            self.translation = np.array(position, dtype=float)
        
        if velocity is not None:
            self.velocity = np.array(velocity, dtype=float)
        
        if quaternion is not None:
            self.quaternion = np.array(quaternion, dtype=float)
        elif angles is not None:
            # Convertir les angles d'Euler en quaternion
            roll, pitch, yaw = angles
            self.quaternion = self._euler_to_quaternion(roll, pitch, yaw)
    
    def _euler_to_quaternion(self, roll, pitch, yaw):
        """Convertit les angles d'Euler en quaternion"""
        cy = np.cos(yaw * 0.5)
        sy = np.sin(yaw * 0.5)
        cp = np.cos(pitch * 0.5)
        sp = np.sin(pitch * 0.5)
        cr = np.cos(roll * 0.5)
        sr = np.sin(roll * 0.5)
        
        w = cr * cp * cy + sr * sp * sy
        x = sr * cp * cy - cr * sp * sy
        y = cr * sp * cy + sr * cp * sy
        z = cr * cp * sy - sr * sp * cy
        
        return np.array([x, y, z, w])
    
    def _quaternion_to_euler(self, q):
        """Convertit le quaternion en angles d'Euler"""
        x, y, z, w = q
        
        # Roll (X)
        sinr_cosp = 2.0 * (w * x + y * z)
        cosr_cosp = 1.0 - 2.0 * (x * x + y * y)
        roll = np.arctan2(sinr_cosp, cosr_cosp)
        
        # Pitch (Y)
        sinp = 2.0 * (w * y - z * x)
        if abs(sinp) >= 1.0:
            pitch = np.copysign(np.pi / 2.0, sinp)
        else:
            pitch = np.arcsin(sinp)
        
        # Yaw (Z)
        siny_cosp = 2.0 * (w * z + x * y)
        cosy_cosp = 1.0 - 2.0 * (y * y + z * z)
        yaw = np.arctan2(siny_cosp, cosy_cosp)
        
        return np.array([roll, pitch, yaw])
    
    def step(self, thrust, rates):
        """
        Fait évoluer le drone d'un pas de temps

        Args:
            thrust: Poussée en N
            rates:  np.array([p, q, r]) ou AngularRates3D — vitesses angulaires corps [rad/s]
        """
        # Clipper la poussée entre min_thrust et max_thrust
        thrust = np.clip(thrust, self.min_thrust, self.max_thrust)
        
        # Appliquer l'erreur de poussée (thrust_réel = thrust_commandé * thrust_error)
        thrust_real = thrust * self.thrust_error
        
        # Stocker l'état actuel dans l'historique
        current_state = {
            'translation': self.translation.copy(),
            'velocity': self.velocity.copy(),
            'acceleration': self.acceleration.copy(),
            'quaternion': self.quaternion.copy(),
            'angular_velocity': self.angular_velocity.copy(),
            'angular_acceleration': self.angular_acceleration.copy(),
            'time': time.time()
        }
        
        self.state_history.append(current_state)
        if len(self.state_history) > self.max_history_length:
            self.state_history.pop(0)
        
        # Calculer l'accélération linéaire
        # La poussée est dans la direction Z du drone
        # On doit la projeter dans le repère monde
        q = self.quaternion
        # Matrice de rotation du quaternion
        R = np.array([
            [1-2*q[1]**2-2*q[2]**2, 2*(q[0]*q[1]-q[2]*q[3]), 2*(q[0]*q[2]+q[1]*q[3])],
            [2*(q[0]*q[1]+q[2]*q[3]), 1-2*q[0]**2-2*q[2]**2, 2*(q[1]*q[2]-q[0]*q[3])],
            [2*(q[0]*q[2]-q[1]*q[3]), 2*(q[1]*q[2]+q[0]*q[3]), 1-2*q[0]**2-2*q[1]**2]
        ])
        
        # Force dans le repère monde (utiliser la poussée réelle)
        force_world = R @ np.array([0, 0, thrust_real])
        
        # Accélération (incluant la gravité)
        self.acceleration = (force_world / self.mass) - np.array([0, 0, self.g])
        
        # Mettre à jour la vitesse et la position
        self.velocity += self.acceleration * self.dt
        self.translation += self.velocity * self.dt
        
        # ----- NOUVEAU : dynamique des rates (plus de couples) -----
        if hasattr(rates, "to_array"):
            rates_cmd = rates.to_array()
        else:
            rates_cmd = np.asarray(rates, dtype=float)

        # Clamp des rates commandés
        rates_cmd[0] = np.clip(rates_cmd[0], -self.max_rate_rp,  self.max_rate_rp)
        rates_cmd[1] = np.clip(rates_cmd[1], -self.max_rate_rp,  self.max_rate_rp)
        rates_cmd[2] = np.clip(rates_cmd[2], -self.max_rate_yaw, self.max_rate_yaw)

        # Modèle 1er ordre : ω_dot = (ω_cmd - ω)/tau
        self.angular_acceleration = (rates_cmd - self.angular_velocity) / max(self.rate_tau, 1e-6)
        self.angular_velocity += self.angular_acceleration * self.dt
        
        # Mettre à jour l'orientation (quaternion)
        # Approximation pour petits pas de temps
        omega_norm = np.linalg.norm(self.angular_velocity)
        if omega_norm > 1e-6:
            omega_unit = self.angular_velocity / omega_norm
            angle = omega_norm * self.dt
            
            # Quaternion de rotation
            dq = np.array([
                omega_unit[0] * np.sin(angle/2),
                omega_unit[1] * np.sin(angle/2),
                omega_unit[2] * np.sin(angle/2),
                np.cos(angle/2)
            ])
            
            # Multiplication de quaternions
            self.quaternion = self._multiply_quaternions(self.quaternion, dq)
            self.quaternion = self.quaternion / np.linalg.norm(self.quaternion)  # Normaliser
    
    def _multiply_quaternions(self, q1, q2):
        """Multiplie deux quaternions"""
        x1, y1, z1, w1 = q1
        x2, y2, z2, w2 = q2
        
        x = w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2
        y = w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2
        z = w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2
        w = w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2
        
        return np.array([x, y, z, w])
    
    def get_state(self):
        """
        Retourne l'état réel du drone
        
        Returns:
            DroneStateT265: État complet du drone
        """
        # Obtenir les angles d'Euler à partir du quaternion
        euler_angles = self._quaternion_to_euler(self.quaternion)
        
        # Créer l'état avec les nouvelles structures
        state = DroneStateT265(
            translation=Translation3D.from_array(self.translation),
            velocity=LinearVelocity3D.from_array(self.velocity),
            acceleration=LinearAcceleration3D.from_array(self.acceleration),
            angular_velocity=AngularVelocity3D.from_array(self.angular_velocity),
            angular_acceleration=AngularAcceleration3D.from_array(self.angular_acceleration),
            rotation=QuaternionXYZW.from_array(self.quaternion)
        )
        
        return state
    
    def get_perceived_state(self):
        """
        Retourne l'état perçu par les capteurs (avec bruit et latence)
        
        Returns:
            DroneStateT265: État perçu par les capteurs
        """
        # Utiliser l'état réel comme base
        real_state = self.get_state()
        
        # Appliquer la latence des capteurs
        if self.enable_sensor_latency and len(self.state_history) > 0:
            # Prendre l'état d'il y a sensor_latency secondes
            target_time = time.time() - self.sensor_latency
            closest_state = None
            min_time_diff = float('inf')
            
            for state in self.state_history:
                time_diff = abs(state['time'] - target_time)
                if time_diff < min_time_diff:
                    min_time_diff = time_diff
                    closest_state = state
            
            if closest_state is not None:
                # Utiliser l'état historique le plus proche
                real_state = DroneStateT265(
                    translation=Translation3D.from_array(closest_state['translation']),
                    velocity=LinearVelocity3D.from_array(closest_state['velocity']),
                    acceleration=LinearAcceleration3D.from_array(closest_state['acceleration']),
                    angular_velocity=AngularVelocity3D.from_array(closest_state['angular_velocity']),
                    angular_acceleration=AngularAcceleration3D.from_array(closest_state['angular_acceleration']),
                    rotation=QuaternionXYZW.from_array(closest_state['quaternion'])
                )
        
        # Appliquer les offsets d'angles en premier (si présents)
        working_state = real_state
        if np.any(self.angle_offsets != 0):
            # Convertir le quaternion en angles d'Euler
            euler_angles = real_state.rotation.to_euler_rpy()
            
            # Appliquer les offsets
            offset_euler_angles = euler_angles + self.angle_offsets
            
            # Convertir les angles d'Euler avec offsets en quaternion
            offset_quaternion = self._euler_to_quaternion(offset_euler_angles[0], offset_euler_angles[1], offset_euler_angles[2])
            
            # Créer l'état avec offsets d'angles
            working_state = DroneStateT265(
                translation=real_state.translation,
                velocity=real_state.velocity,
                acceleration=real_state.acceleration,
                angular_velocity=real_state.angular_velocity,
                angular_acceleration=real_state.angular_acceleration,
                rotation=QuaternionXYZW.from_array(offset_quaternion)
            )
        
        # Appliquer le bruit des capteurs (après les offsets)
        if self.enable_sensor_noise:
            # Générer de nouveaux niveaux de bruit
            self.current_noise_levels = {
                'position': np.random.normal(0, self.position_noise_std),
                'velocity': np.random.normal(0, self.velocity_noise_std),
                'acceleration': np.random.normal(0, self.acceleration_noise_std),
                'angular': np.random.normal(0, self.angular_noise_std),
                'angular_velocity': np.random.normal(0, self.angular_velocity_noise_std)
            }
            
            # Appliquer le bruit
            noisy_translation = working_state.translation.to_array() + np.random.normal(0, self.position_noise_std, 3)
            noisy_velocity = working_state.velocity.to_array() + np.random.normal(0, self.velocity_noise_std, 3)
            noisy_acceleration = working_state.acceleration.to_array() + np.random.normal(0, self.acceleration_noise_std, 3)
            noisy_angular_velocity = working_state.angular_velocity.to_array() + np.random.normal(0, self.angular_velocity_noise_std, 3)
            
            # Bruit sur le quaternion (plus subtil pour éviter l'invalidité)
            quat_noise = np.random.normal(0, self.angular_noise_std, 3)
            noisy_quaternion = working_state.rotation.to_array()[:3] + quat_noise
            noisy_quaternion = np.append(noisy_quaternion, working_state.rotation.to_array()[3])  # Garder w
            noisy_quaternion = noisy_quaternion / np.linalg.norm(noisy_quaternion)  # Normaliser
            
            # Créer l'état bruité
            perceived_state = DroneStateT265(
                translation=Translation3D.from_array(noisy_translation),
                velocity=LinearVelocity3D.from_array(noisy_velocity),
                acceleration=LinearAcceleration3D.from_array(noisy_acceleration),
                angular_velocity=AngularVelocity3D.from_array(noisy_angular_velocity),
                angular_acceleration=working_state.angular_acceleration,  # Pas de bruit sur l'accélération angulaire
                rotation=QuaternionXYZW.from_array(noisy_quaternion)
            )
            
            return perceived_state
        
        # Retourner l'état avec offsets mais sans bruit
        return working_state
        
        return real_state
    
    def get_measurement_time(self):
        """
        Retourne le temps de la dernière mesure
        
        Returns:
            float: Temps de la dernière mesure en secondes
        """
        return self.last_measurement_time
    
    def get_noise_levels(self):
        """
        Retourne les niveaux de bruit actuels des capteurs
        
        Returns:
            dict: Niveaux de bruit actuels
        """
        return self.current_noise_levels.copy()
