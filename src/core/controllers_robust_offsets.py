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
from src.core.controllers import DroneController


class DroneControllerRobust(DroneController):
    """Contrôleur robuste avec estimation/compensation d'offset d'angles."""

    def __init__(self, mass=1.0, enable_offset_estimation=True):
        super().__init__(mass)
        self.enable_offset_estimation = enable_offset_estimation
        self.estimated_angle_offset = np.zeros(3)  # [roll, pitch, yaw] (rad)
        self.offset_filter_alpha = 0.95
        self.offset_history = []
        self.max_offset_history = 100

        # Robustify a bit
        self._setup_robust_controllers()

    def _setup_robust_controllers(self):
        self.pos_x_controller.kp *= 0.8
        self.pos_y_controller.kp *= 0.8
        self.pos_z_controller.kp *= 0.9

        self.roll_controller.kp  *= 1.2
        self.pitch_controller.kp *= 1.2
        self.yaw_controller.kp   *= 1.1

    def reset(self):
        super().reset()
        self.estimated_angle_offset = np.zeros(3)
        self.offset_history.clear()

    def estimate_angle_offset(self, perceived_angles: np.ndarray, real_angles: np.ndarray | None, dt: float):
        if not self.enable_offset_estimation:
            return
        if real_angles is not None:
            current_offset = perceived_angles - real_angles
        else:
            # fallback: use moving average of recent offsets if available
            if len(self.offset_history) > 10:
                current_offset = np.mean(np.array(self.offset_history[-10:]), axis=0)
            else:
                current_offset = np.zeros(3)

        # low-pass
        self.estimated_angle_offset = (
            self.offset_filter_alpha * self.estimated_angle_offset +
            (1.0 - self.offset_filter_alpha) * current_offset
        )

        self.offset_history.append(self.estimated_angle_offset.copy())
        if len(self.offset_history) > self.max_offset_history:
            self.offset_history.pop(0)

    def compute_control(self, current_state, target_position, target_yaw=0.0, dt=0.01):
        pos, vel, perceived_angles = self._extract_state(current_state)

        # Compensate angle offset
        compensated_angles = perceived_angles - self.estimated_angle_offset

        # Position -> velocity setpoints
        pos_error = np.asarray(target_position, dtype=float) - pos
        vel_x_desired = self.pos_x_controller.update(pos_error[0], dt)
        vel_y_desired = self.pos_y_controller.update(pos_error[1], dt)
        vel_z_desired = self.pos_z_controller.update(pos_error[2], dt)

        # Velocity -> acceleration setpoints
        vel_error = np.array([vel_x_desired, vel_y_desired, vel_z_desired]) - vel
        acc_x_desired = self.vel_x_controller.update(vel_error[0], dt)
        acc_y_desired = self.vel_y_controller.update(vel_error[1], dt)
        acc_z_desired = self.vel_z_controller.update(vel_error[2], dt)

        # Thrust + desired attitude
        thrust = self.mass * (self.g + acc_z_desired)
        thrust = float(np.clip(thrust, 0.1 * self.mass * self.g, 2.0 * self.mass * self.g))

        roll_desired  = float(np.clip(acc_y_desired / self.g, -0.25, 0.25))
        pitch_desired = float(np.clip(-acc_x_desired / self.g, -0.25, 0.25))

        # Attitude errors (with compensated angles)
        roll_error  = roll_desired  - compensated_angles[0]
        pitch_error = pitch_desired - compensated_angles[1]
        yaw_error   = target_yaw    - compensated_angles[2]
        yaw_error   = math.atan2(math.sin(yaw_error), math.cos(yaw_error))

        torque_x = self.roll_controller.update(roll_error, dt)
        torque_y = self.pitch_controller.update(pitch_error, dt)
        torque_z = self.yaw_controller.update(yaw_error, dt)

        return thrust, np.array([torque_x, torque_y, torque_z], dtype=float)

    def _calculate_offset_effect(self, perceived_angles, estimated_offset):
        compensated_pitch = perceived_angles[1] - estimated_offset[1]
        compensated_roll  = perceived_angles[0] - estimated_offset[0]
        pitch_effect_x = compensated_pitch * 0.5
        roll_effect_y  = compensated_roll  * 0.5
        z_effect = 0.0
        return np.array([pitch_effect_x, roll_effect_y, z_effect], dtype=float)

    def get_controller_info(self):
        info = super().get_controller_info()
        info.update({
            'estimated_angle_offset_deg': np.degrees(self.estimated_angle_offset),
            'offset_estimation_enabled': self.enable_offset_estimation,
            'offset_history_length': len(self.offset_history),
        })
        return info

    def set_estimated_offset(self, roll_offset=0.0, pitch_offset=0.0, yaw_offset=0.0):
        self.estimated_angle_offset = np.array([roll_offset, pitch_offset, yaw_offset], dtype=float)
        print(f"Offset estimé défini: roll={np.degrees(roll_offset):.2f}°, "
              f"pitch={np.degrees(pitch_offset):.2f}°, yaw={np.degrees(yaw_offset):.2f}°")

    def get_estimated_offset(self):
        return self.estimated_angle_offset.copy()
