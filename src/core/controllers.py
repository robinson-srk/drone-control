#!/usr/bin/env python3
"""
Contrôleurs PID pour le drone
"""

import numpy as np


class PIDController:
    """
    Contrôleur PID classique avec limitation
    """
    
    def __init__(self, kp=1.0, ki=0.0, kd=0.0, output_limit=None):
        """
        Initialise le contrôleur PID
        
        Args:
            kp: Gain proportionnel
            ki: Gain intégral
            kd: Gain dérivé
            output_limit: Limite de sortie [min, max] ou valeur absolue
        """
        self.kp = kp
        self.ki = ki
        self.kd = kd
        
        # Gestion des limites
        if output_limit is None:
            self.output_min = -float('inf')
            self.output_max = float('inf')
        elif isinstance(output_limit, (int, float)):
            self.output_min = -abs(output_limit)
            self.output_max = abs(output_limit)
        else:
            self.output_min, self.output_max = output_limit
        
        # État interne
        self.reset()
    
    def reset(self):
        """Remet à zéro l'état du contrôleur"""
        self.integral = 0.0
        self.previous_error = 0.0
        self.first_call = True
    
    def update(self, error, dt):
        """
        Met à jour le contrôleur PID
        
        Args:
            error: Erreur de régulation
            dt: Pas de temps
            
        Returns:
            float: Sortie du contrôleur
        """
        if dt <= 0:
            return 0.0
        
        # Terme proportionnel
        P = self.kp * error
        
        # Terme intégral avec anti-windup
        self.integral += error * dt
        I = self.ki * self.integral
        
        # Terme dérivé (éviter le pic lors du premier appel)
        if self.first_call:
            D = 0.0
            self.first_call = False
        else:
            derivative = (error - self.previous_error) / dt
            D = self.kd * derivative
        
        # Sortie totale
        output = P + I + D
        
        # Limitation de sortie
        output_limited = np.clip(output, self.output_min, self.output_max)
        
        # Anti-windup : arrêter l'intégration si on sature
        if output != output_limited and self.ki != 0:
            self.integral -= error * dt  # Annuler la dernière intégration
        
        self.previous_error = error
        return output_limited


class DroneController:
    """
    Contrôleur complet du drone avec boucles en cascade
    """
    
    def __init__(self, mass=1.0):
        """
        Initialise le contrôleur de drone
        
        Args:
            mass: Masse du drone en kg
        """
        self.mass = mass
        self.g = 9.81
        
        # Contrôleurs de position (gains optimisés pour stabilité et précision)
        self.pos_x_controller = PIDController(kp=0.6, ki=0.03, kd=1.0, output_limit=2.5)
        self.pos_y_controller = PIDController(kp=0.6, ki=0.03, kd=1.0, output_limit=2.5)
        self.pos_z_controller = PIDController(kp=1.5, ki=0.1, kd=0.7, output_limit=4.0)
        
        # Contrôleurs de vitesse (gains équilibrés pour réactivité)
        self.vel_x_controller = PIDController(kp=0.6, ki=0.0, kd=0.7, output_limit=2.0)
        self.vel_y_controller = PIDController(kp=0.6, ki=0.0, kd=0.7, output_limit=2.0)
        self.vel_z_controller = PIDController(kp=1.4, ki=0.08, kd=0.5, output_limit=4.0)
        
        # Contrôleurs d'attitude (gains robustes pour la stabilité)
        self.roll_controller = PIDController(kp=2.5, ki=0.0, kd=0.9, output_limit=2.5)
        self.pitch_controller = PIDController(kp=2.5, ki=0.0, kd=0.9, output_limit=2.5)
        self.yaw_controller = PIDController(kp=1.8, ki=0.0, kd=0.7, output_limit=2.0)
    
    def reset(self):
        """Remet à zéro tous les contrôleurs"""
        controllers = [
            self.pos_x_controller, self.pos_y_controller, self.pos_z_controller,
            self.vel_x_controller, self.vel_y_controller, self.vel_z_controller,
            self.roll_controller, self.pitch_controller, self.yaw_controller
        ]
        for controller in controllers:
            controller.reset()
    
    def compute_control(self, current_state, target_position, target_yaw=0.0, dt=0.01):
        """
        Calcule les commandes de contrôle
        
        Args:
            current_state: État actuel du drone
            target_position: Position cible [x, y, z]
            target_yaw: Yaw cible en radians
            dt: Pas de temps
            
        Returns:
            tuple: (thrust, torques) où torques = [τx, τy, τz]
        """
        # Handle both dict and dataclass for backward compatibility
        if hasattr(current_state, 'position'):
            # New dataclass structure
            if hasattr(current_state.position, 'to_array'):
                pos = current_state.position.to_array()
                vel = current_state.velocity.to_array()
                angles = current_state.angles.to_array()
            else:
                pos = current_state.position
                vel = current_state.velocity
                angles = current_state.angles
        else:
            pos = current_state['position']
            vel = current_state['velocity']
            angles = current_state['angles']
        
        # Erreurs de position
        pos_error = target_position - pos
        
        # Boucle de position → vitesse désirée
        vel_x_desired = self.pos_x_controller.update(pos_error[0], dt)
        vel_y_desired = self.pos_y_controller.update(pos_error[1], dt)
        vel_z_desired = self.pos_z_controller.update(pos_error[2], dt)
        
        # Erreurs de vitesse
        vel_error = np.array([vel_x_desired, vel_y_desired, vel_z_desired]) - vel
        
        # Boucle de vitesse → accélération désirée
        acc_x_desired = self.vel_x_controller.update(vel_error[0], dt)
        acc_y_desired = self.vel_y_controller.update(vel_error[1], dt)
        acc_z_desired = self.vel_z_controller.update(vel_error[2], dt)
        
        # Conversion accélération → angles et poussée
        thrust = self.mass * (self.g + acc_z_desired)
        thrust = np.clip(thrust, 0.1 * self.mass * self.g, 2.0 * self.mass * self.g)
        
        # Angles désirés (limités pour la stabilité - équilibrés)
        roll_desired = np.clip(acc_y_desired / self.g, -0.25, 0.25)  # ±14.3° pour plus de réactivité
        pitch_desired = np.clip(-acc_x_desired / self.g, -0.25, 0.25)  # ±14.3° pour plus de réactivité
        
        # Erreurs d'attitude
        roll_error = roll_desired - angles[0]
        pitch_error = pitch_desired - angles[1]
        yaw_error = target_yaw - angles[2]
        
        # Normaliser l'erreur de yaw entre -π et π
        yaw_error = np.arctan2(np.sin(yaw_error), np.cos(yaw_error))
        
        # Couples désirés
        torque_x = self.roll_controller.update(roll_error, dt)
        torque_y = self.pitch_controller.update(pitch_error, dt)
        torque_z = self.yaw_controller.update(yaw_error, dt)
        
        return thrust, np.array([torque_x, torque_y, torque_z])
    
    def get_controller_info(self):
        """
        Retourne les informations sur l'état des contrôleurs
        
        Returns:
            dict: Informations sur les contrôleurs
        """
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
