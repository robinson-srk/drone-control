#!/usr/bin/env python3
import math
import numpy as np

class PIDController:
    """Contrôleur PID classique avec limitation"""
    def __init__(self, kp=1.0, ki=0.0, kd=0.0, output_limit=None):
        self.kp, self.ki, self.kd = kp, ki, kd
        if output_limit is None:
            self.output_min, self.output_max = -float('inf'), float('inf')
        elif isinstance(output_limit, (int, float)):
            self.output_min, self.output_max = -abs(output_limit), abs(output_limit)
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
    """Cascade pos→vel→acc + mapping (thrust, tilt), compatible T265 state."""

    def __init__(self, mass=1.0):
        self.mass = mass
        self.g = 9.81

        # --- Design limits ---
        self.max_tilt_rad = 0.3             # ~17° (increased for better maneuverability)
        self.max_lat_acc  = self.g * math.tan(self.max_tilt_rad)  # consistent with tilt limit
        self.max_vel_xy   = 2.5              # m/s: increased for better responsiveness
        self.max_vel_z    = 2.0              # m/s: increased for better vertical control

        # --- Position loops (PI) -> desired velocity ---
        # Tuned gains for better precision while maintaining stability
        self.pos_x_controller = PIDController(kp=0.8,  ki=0.04, kd=0.0, output_limit=self.max_vel_xy)
        self.pos_y_controller = PIDController(kp=0.8,  ki=0.04, kd=0.0, output_limit=self.max_vel_xy)
        self.pos_z_controller = PIDController(kp=1.0,  ki=0.06, kd=0.0, output_limit=self.max_vel_z)

        # --- Velocity loops (PD/PI) -> desired acceleration ---
        # Tuned gains for better responsiveness and precision
        self.vel_x_controller = PIDController(kp=1.2,  ki=0.08, kd=0.2, output_limit=self.max_lat_acc * 0.95)
        self.vel_y_controller = PIDController(kp=1.2,  ki=0.08, kd=0.2, output_limit=self.max_lat_acc * 0.95)
        self.vel_z_controller = PIDController(kp=1.4,  ki=0.08, kd=0.3, output_limit=4.0)  # vertical acc (m/s^2)

        # --- Attitude loops (PD) -> torques ---
        # Tuned attitude control for better tracking precision
        self.roll_controller  = PIDController(kp=2.0, ki=0.0, kd=0.8, output_limit=2.0)
        self.pitch_controller = PIDController(kp=2.0, ki=0.0, kd=0.8, output_limit=2.0)
        self.yaw_controller   = PIDController(kp=1.5, ki=0.0, kd=0.5, output_limit=1.2)

    def reset(self):
        for c in (self.pos_x_controller, self.pos_y_controller, self.pos_z_controller,
                  self.vel_x_controller, self.vel_y_controller, self.vel_z_controller,
                  self.roll_controller, self.pitch_controller, self.yaw_controller):
            c.reset()

    # ---------- helpers to read new T265-like state ----------
    @staticmethod
    def _to_np3(vec) -> np.ndarray:
        if vec is None: return np.zeros(3, dtype=float)
        if hasattr(vec, 'to_array'): return np.asarray(vec.to_array(), dtype=float)
        return np.asarray(vec, dtype=float)

    @staticmethod
    def _quat_to_euler_rpy(x, y, z, w):
        sinr_cosp = 2.0 * (w * x + y * z)
        cosr_cosp = 1.0 - 2.0 * (x * x + y * y)
        roll = math.atan2(sinr_cosp, cosr_cosp)
        sinp = 2.0 * (w * y - z * x)
        pitch = math.copysign(math.pi / 2.0, sinp) if abs(sinp) >= 1.0 else math.asin(sinp)
        siny_cosp = 2.0 * (w * z + x * y)
        cosy_cosp = 1.0 - 2.0 * (y * y + z * z)
        yaw = math.atan2(siny_cosp, cosy_cosp)
        return np.array([roll, pitch, yaw], dtype=float)

    def _extract_state(self, current_state):
        """
        Returns: pos, vel, rpy, acc_meas, gyro_meas
        Accepts DroneStateT265 (translation, velocity, rotation, euler_rpy()).
        Works if acceleration/angular_velocity are missing (zeros returned).
        """
        if not hasattr(current_state, 'translation') or not hasattr(current_state, 'rotation'):
            raise ValueError("current_state must be DroneStateT265-like with .translation/.rotation")

        pos = self._to_np3(current_state.translation)
        vel = self._to_np3(getattr(current_state, 'velocity', None))

        if hasattr(current_state, 'euler_rpy'):
            r, p, y = current_state.euler_rpy()
            rpy = np.array([r, p, y], dtype=float)
        else:
            rot = current_state.rotation
            q = rot.to_array() if hasattr(rot, 'to_array') else np.asarray(rot, dtype=float)
            rpy = self._quat_to_euler_rpy(q[0], q[1], q[2], q[3])

        acc_meas  = self._to_np3(getattr(current_state, 'acceleration', None))
        gyro_meas = self._to_np3(getattr(current_state, 'angular_velocity', None))
        return pos, vel, rpy, acc_meas, gyro_meas

    # ---------- main control ----------
    def compute_control(self, current_state, target_position, target_yaw=0.0, dt=0.01):
        pos, vel, angles, acc_meas, gyro_meas = self._extract_state(current_state)

        # --- Position -> desired velocity (PI) ---
        pos_error = np.asarray(target_position, dtype=float) - pos
        vxd = self.pos_x_controller.update(pos_error[0], dt)
        vyd = self.pos_y_controller.update(pos_error[1], dt)
        vzd = self.pos_z_controller.update(pos_error[2], dt)

        # --- Velocity -> desired acceleration (PID) ---
        vel_error = np.array([vxd, vyd, vzd]) - vel
        axd = self.vel_x_controller.update(vel_error[0], dt)
        ayd = self.vel_y_controller.update(vel_error[1], dt)
        azd = self.vel_z_controller.update(vel_error[2], dt)

        # Optional: small feed-forward from measured vertical acceleration
        azd += 0.1 * acc_meas[2]  # Reduced from 0.15

        # --- Map desired acceleration to thrust & tilt (small-angle) ---
        # Lateral acc already saturated at controller output; map to angles
        # Fixed signs to eliminate positive feedback: positive error → negative tilt
        roll_desired  = float(np.clip(-ayd / self.g,  -self.max_tilt_rad, self.max_tilt_rad))  # Y error → negative roll
        pitch_desired = float(np.clip(axd / self.g, -self.max_tilt_rad, self.max_tilt_rad))    # X error → positive pitch

        thrust = self.mass * (self.g + azd)
        thrust = float(np.clip(thrust, 0.15 * self.mass * self.g, 2.0 * self.mass * self.g))

        # --- Attitude error (wrap yaw) ---
        roll_error  = roll_desired  - angles[0]
        pitch_error = pitch_desired - angles[1]
        yaw_error   = target_yaw    - angles[2]
        yaw_error   = math.atan2(math.sin(yaw_error), math.cos(yaw_error))

        # --- Torques (PD) with light rate damping from gyro ---
        k_rate = 0.08  # Reduced from 0.10
        tx = self.roll_controller.update(roll_error,  dt) - k_rate * gyro_meas[0]
        ty = self.pitch_controller.update(pitch_error, dt) - k_rate * gyro_meas[1]
        tz = self.yaw_controller.update(yaw_error,    dt) - k_rate * gyro_meas[2]

        return thrust, np.array([tx, ty, tz], dtype=float)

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


# -------- Simplified direct controller for better stability --------
class DroneControllerSimple(DroneController):
    """Simplified controller that bypasses velocity loop for better stability"""
    
    def __init__(self, mass=1.0):
        super().__init__(mass)
        
        # Override with direct position-to-attitude control
        # Position loops directly to desired angles (no velocity cascade)
        # Tuned for better precision while maintaining stability
        self.pos_x_controller = PIDController(kp=0.6,  ki=0.02, kd=0.08, output_limit=0.25)  # Direct to roll
        self.pos_y_controller = PIDController(kp=0.6,  ki=0.02, kd=0.08, output_limit=0.25)  # Direct to pitch
        self.pos_z_controller = PIDController(kp=1.2,  ki=0.08, kd=0.15, output_limit=2.5)   # Direct to thrust
        
        # Disable velocity controllers (not used in this approach)
        self.vel_x_controller = PIDController(kp=0.0, ki=0.0, kd=0.0, output_limit=0.0)
        self.vel_y_controller = PIDController(kp=0.0, ki=0.0, kd=0.0, output_limit=0.0)
        self.vel_z_controller = PIDController(kp=0.0, ki=0.0, kd=0.0, output_limit=0.0)
        
        # More precise attitude control for better tracking
        self.roll_controller  = PIDController(kp=1.8, ki=0.0, kd=0.6, output_limit=1.2)
        self.pitch_controller = PIDController(kp=1.8, ki=0.0, kd=0.6, output_limit=1.2)
        self.yaw_controller   = PIDController(kp=1.3, ki=0.0, kd=0.5, output_limit=1.0)

    def compute_control(self, current_state, target_position, target_yaw=0.0, dt=0.01):
        pos, vel, angles, acc_meas, gyro_meas = self._extract_state(current_state)

        # --- Direct position to attitude control ---
        pos_error = np.asarray(target_position, dtype=float) - pos
        
        # X position directly controls pitch (forward/backward tilt)
        pitch_desired = float(np.clip(-self.pos_x_controller.update(pos_error[0], dt), -self.max_tilt_rad, self.max_tilt_rad))
        
        # Y position directly controls roll (left/right tilt)
        roll_desired = float(np.clip(self.pos_y_controller.update(pos_error[1], dt), -self.max_tilt_rad, self.max_tilt_rad))
        
        # Z position directly controls thrust
        thrust_offset = self.pos_z_controller.update(pos_error[2], dt)
        thrust = self.mass * (self.g + thrust_offset)
        thrust = float(np.clip(thrust, 0.15 * self.mass * self.g, 2.0 * self.mass * self.g))

        # --- Attitude error (wrap yaw) ---
        roll_error  = roll_desired  - angles[0]
        pitch_error = pitch_desired - angles[1]
        yaw_error   = target_yaw    - angles[2]
        yaw_error   = math.atan2(math.sin(yaw_error), math.cos(yaw_error))

        # --- Torques (PD) with rate damping ---
        k_rate = 0.06
        tx = self.roll_controller.update(roll_error,  dt) - k_rate * gyro_meas[0]
        ty = self.pitch_controller.update(pitch_error, dt) - k_rate * gyro_meas[1]
        tz = self.yaw_controller.update(yaw_error,    dt) - k_rate * gyro_meas[2]

        return thrust, np.array([tx, ty, tz], dtype=float)


# -------- Robust variant adds angle-offset compensation + reuses cascade --------
class DroneControllerRobust(DroneController):
    def __init__(self, mass=1.0, enable_offset_estimation=True):
        super().__init__(mass)
        self.enable_offset_estimation = enable_offset_estimation
        self.estimated_angle_offset = np.zeros(3)  # roll, pitch, yaw (rad)
        self.offset_filter_alpha = 0.98  # More conservative (was 0.95)
        self.offset_history = []
        self.max_offset_history = 100

        # More precise attitude gains while maintaining stability
        self.roll_controller.kp  *= 1.1   # Increased precision
        self.pitch_controller.kp *= 1.1   # Increased precision
        self.yaw_controller.kp   *= 1.0   # Keep current
        self.roll_controller.kd  *= 1.0   # Keep current damping
        self.pitch_controller.kd *= 1.0   # Keep current damping
        self.yaw_controller.kd   *= 1.0   # Keep current damping

    def reset(self):
        super().reset()
        self.estimated_angle_offset[:] = 0.0
        self.offset_history.clear()

    def estimate_angle_offset(self, perceived_angles: np.ndarray, real_angles: np.ndarray | None, dt: float):
        if not self.enable_offset_estimation:
            return
        if real_angles is not None:
            current_offset = perceived_angles - real_angles
        elif len(self.offset_history) > 10:
            current_offset = np.mean(np.array(self.offset_history[-10:]), axis=0)
        else:
            current_offset = np.zeros(3)
        self.estimated_angle_offset = (
            self.offset_filter_alpha * self.estimated_angle_offset +
            (1.0 - self.offset_filter_alpha) * current_offset
        )
        self.offset_history.append(self.estimated_angle_offset.copy())
        if len(self.offset_history) > self.max_offset_history:
            self.offset_history.pop(0)

    def compute_control(self, current_state, target_position, target_yaw=0.0, dt=0.01):
        pos, vel, perceived_angles, acc_meas, gyro_meas = self._extract_state(current_state)
        compensated_angles = perceived_angles - self.estimated_angle_offset

        # Position -> velocity
        pos_error = np.asarray(target_position, dtype=float) - pos
        vxd = self.pos_x_controller.update(pos_error[0], dt)
        vyd = self.pos_y_controller.update(pos_error[1], dt)
        vzd = self.pos_z_controller.update(pos_error[2], dt)

        # Velocity -> acceleration
        vel_error = np.array([vxd, vyd, vzd]) - vel
        axd = self.vel_x_controller.update(vel_error[0], dt)
        ayd = self.vel_y_controller.update(vel_error[1], dt)
        azd = self.vel_z_controller.update(vel_error[2], dt)
        azd += 0.1 * acc_meas[2]  # Reduced from 0.15

        # Acc -> thrust & tilt
        # Fixed signs to eliminate positive feedback: positive error → negative tilt
        roll_desired  = float(np.clip(-ayd / self.g,  -self.max_tilt_rad, self.max_tilt_rad))  # Y error → negative roll
        pitch_desired = float(np.clip(axd / self.g, -self.max_tilt_rad, self.max_tilt_rad))    # X error → positive pitch
        thrust = self.mass * (self.g + azd)
        thrust = float(np.clip(thrust, 0.15 * self.mass * self.g, 2.0 * self.mass * self.g))

        # Attitude errors with compensation
        roll_error  = roll_desired  - compensated_angles[0]
        pitch_error = pitch_desired - compensated_angles[1]
        yaw_error   = target_yaw    - compensated_angles[2]
        yaw_error   = math.atan2(math.sin(yaw_error), math.cos(yaw_error))

        # Torques + stronger rate damping
        k_rate = 0.1  # Reduced from 0.12
        tx = self.roll_controller.update(roll_error,  dt) - k_rate * gyro_meas[0]
        ty = self.pitch_controller.update(pitch_error, dt) - k_rate * gyro_meas[1]
        tz = self.yaw_controller.update(yaw_error,    dt) - k_rate * gyro_meas[2]

        return thrust, np.array([tx, ty, tz], dtype=float)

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

    def get_estimated_offset(self):
        return self.estimated_angle_offset.copy()
