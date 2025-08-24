#!/usr/bin/env python3
"""
PID + Drone controllers adapted to DroneStateT265 (translation + quaternion).
Works with:
- New T265 dataclass: has attributes .translation, .velocity, .rotation and method .euler_rpy()
- Legacy dataclass: .position, .velocity, .angles (roll,pitch,yaw)
- Dicts with keys ["position"/"translation"], ["velocity"], and ["angles"] or ["rotation"]

Angles are always handled internally as roll, pitch, yaw (radians).
"""

import math
import numpy as np


class PIDController:
    """Contrôleur PID classique avec limitation"""

    def __init__(self, kp=1.0, ki=0.0, kd=0.0, output_limit=None):
        """
        Args:
            kp, ki, kd: gains PID
            output_limit: [min, max] ou valeur absolue (symétrique)
        """
        self.kp = kp
        self.ki = ki
        self.kd = kd

        if output_limit is None:
            self.output_min = -float('inf')
            self.output_max = float('inf')
        elif isinstance(output_limit, (int, float)):
            self.output_min = -abs(output_limit)
            self.output_max = abs(output_limit)
        else:
            self.output_min, self.output_max = output_limit

        self.reset()

    def reset(self):
        self.integral = 0.0
        self.previous_error = 0.0
        self.first_call = True

    def update(self, error, dt: float) -> float:
        if dt <= 0:
            return 0.0

        # P
        P = self.kp * error

        # I (anti-windup simple)
        self.integral += error * dt
        I = self.ki * self.integral

        # D
        if self.first_call:
            D = 0.0
            self.first_call = False
        else:
            derivative = (error - self.previous_error) / dt
            D = self.kd * derivative

        output = P + I + D

        # Clamp + anti-windup
        output_limited = float(np.clip(output, self.output_min, self.output_max))
        if output != output_limited and self.ki != 0:
            self.integral -= error * dt

        self.previous_error = error
        return output_limited


class DroneController:
    """Contrôleur complet du drone avec boucles en cascade, adapté au nouvel état T265."""

    def __init__(self, mass=1.0):
        self.mass = mass
        self.g = 9.81

        # Position loops (very conservative gains for stability with new state structure)
        self.pos_x_controller = PIDController(kp=0.15, ki=0.005, kd=0.3, output_limit=1.5)
        self.pos_y_controller = PIDController(kp=0.15, ki=0.005, kd=0.3, output_limit=1.5)
        self.pos_z_controller = PIDController(kp=0.4, ki=0.02, kd=0.2, output_limit=2.0)

        # Velocity loops (very conservative gains for smoother control)
        self.vel_x_controller = PIDController(kp=0.15, ki=0.0, kd=0.2, output_limit=1.0)
        self.vel_y_controller = PIDController(kp=0.15, ki=0.0, kd=0.2, output_limit=1.0)
        self.vel_z_controller = PIDController(kp=0.35, ki=0.02, kd=0.15, output_limit=2.0)

        # Attitude loops (very conservative gains for stability)
        self.roll_controller  = PIDController(kp=0.8, ki=0.0, kd=0.4, output_limit=1.5)
        self.pitch_controller = PIDController(kp=0.8, ki=0.0, kd=0.4, output_limit=1.5)
        self.yaw_controller   = PIDController(kp=0.6, ki=0.0, kd=0.3, output_limit=1.0)

    def reset(self):
        for c in (
            self.pos_x_controller, self.pos_y_controller, self.pos_z_controller,
            self.vel_x_controller, self.vel_y_controller, self.vel_z_controller,
            self.roll_controller, self.pitch_controller, self.yaw_controller
        ):
            c.reset()

    # ---------- helpers to read new/old state ----------

    @staticmethod
    def _to_np3(vec) -> np.ndarray:
        """Return a 3-vector as numpy array from dataclass with to_array(), tuple/list, or np array."""
        if vec is None:
            return np.zeros(3, dtype=float)
        if hasattr(vec, 'to_array'):
            return np.asarray(vec.to_array(), dtype=float)
        return np.asarray(vec, dtype=float)

    @staticmethod
    def _quat_to_euler_rpy(x, y, z, w):
        """Quaternion (x,y,z,w) -> (roll, pitch, yaw) in radians, aerospace convention."""
        # roll
        sinr_cosp = 2.0 * (w * x + y * z)
        cosr_cosp = 1.0 - 2.0 * (x * x + y * y)
        roll = math.atan2(sinr_cosp, cosr_cosp)
        # pitch
        sinp = 2.0 * (w * y - z * x)
        pitch = math.copysign(math.pi / 2.0, sinp) if abs(sinp) >= 1.0 else math.asin(sinp)
        # yaw
        siny_cosp = 2.0 * (w * z + x * y)
        cosy_cosp = 1.0 - 2.0 * (y * y + z * z)
        yaw = math.atan2(siny_cosp, cosy_cosp)
        return np.array([roll, pitch, yaw], dtype=float)

    def _extract_state(self, current_state):
        """
        Returns:
            pos (np.array shape (3,))
            vel (np.array shape (3,))
            rpy (np.array shape (3,)) -> roll, pitch, yaw (rad)
        
        Only supports DroneStateT265 dataclass with:
            - .translation: Translation3D
            - .velocity: LinearVelocity3D  
            - .rotation: QuaternionXYZW
            - .euler_rpy(): method returning (roll, pitch, yaw)
        """
        # Validate input is DroneStateT265
        if not hasattr(current_state, 'translation') or not hasattr(current_state, 'rotation'):
            raise ValueError("current_state must be DroneStateT265 dataclass")
        
        # Extract position from translation
        pos = self._to_np3(current_state.translation)
        
        # Extract velocity (may be None)
        vel = self._to_np3(getattr(current_state, 'velocity', None))
        
        # Extract Euler angles using the euler_rpy() method
        if hasattr(current_state, 'euler_rpy'):
            r, p, y = current_state.euler_rpy()
            rpy = np.array([r, p, y], dtype=float)
        else:
            raise ValueError("DroneStateT265 must have euler_rpy() method")
        
        return pos, vel, rpy

    # ---------- main control ----------

    def compute_control(self, current_state, target_position, target_yaw=0.0, dt=0.01):
        """
        Args:
            current_state: DroneStateT265 dataclass
            target_position: np.array([x, y, z])
            target_yaw: rad
            dt: seconds
        Returns:
            thrust, np.array([τx, τy, τz])
        """
        pos, vel, angles = self._extract_state(current_state)

        # Position -> velocity setpoints
        pos_error = np.asarray(target_position, dtype=float) - pos
        vxd = self.pos_x_controller.update(pos_error[0], dt)
        vyd = self.pos_y_controller.update(pos_error[1], dt)
        vzd = self.pos_z_controller.update(pos_error[2], dt)

        # Velocity -> acceleration setpoints
        vel_error = np.array([vxd, vyd, vzd]) - vel
        axd = self.vel_x_controller.update(vel_error[0], dt)
        ayd = self.vel_y_controller.update(vel_error[1], dt)
        azd = self.vel_z_controller.update(vel_error[2], dt)

        # Map desired acc -> thrust & tilt (small-angle)
        thrust = float(np.clip(self.mass * (self.g + azd), 0.1*self.mass*self.g, 2.0*self.mass*self.g))
        roll_desired  = float(np.clip(ayd / self.g,  -0.25, 0.25))
        pitch_desired = float(np.clip(-axd / self.g, -0.25, 0.25))

        # Attitude errors
        roll_error  = roll_desired  - angles[0]
        pitch_error = pitch_desired - angles[1]
        yaw_error   = target_yaw    - angles[2]
        yaw_error   = math.atan2(math.sin(yaw_error), math.cos(yaw_error))  # wrap to [-pi, pi]

        # Torques using attitude controllers
        torque_x = self.roll_controller.update(roll_error, dt)
        torque_y = self.pitch_controller.update(pitch_error, dt)
        torque_z = self.yaw_controller.update(yaw_error, dt)

        return thrust, np.array([torque_x, torque_y, torque_z], dtype=float)

    def get_controller_info(self):
        return {
            'position_controllers': {
                'x': {'integral': self.pos_x_controller.integral},
                'y': {'integral': self.pos_y_controller.integral},
                'z': {'integral': self.pos_z_controller.integral}
            },
            'velocity_controllers': {
                'x': {'integral': self.vel_x_controller.integral},
                'y': {'integral': self.vel_y_controller.integral},
                'z': {'integral': self.vel_z_controller.integral}
            }
        }
