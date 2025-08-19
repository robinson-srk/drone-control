#!/usr/bin/env python3
"""
Modèle physique du drone quadricoptère
Version simplifiée et testable
"""

import numpy as np


class DroneModel:
    """
    Modèle physique simplifié d'un drone quadricoptère
    """
    
    def __init__(self, mass=1.0, dt=0.01):
        """
        Initialise le modèle de drone
        
        Args:
            mass: Masse du drone en kg
            dt: Pas de temps en secondes
        """
        self.mass = mass
        self.dt = dt
        self.g = 9.81  # Gravité
        
        # État du drone
        self.reset()
    
    def reset(self):
        """Remet le drone à l'état initial"""
        self.position = np.zeros(3)     # [x, y, z] en mètres
        self.velocity = np.zeros(3)     # [vx, vy, vz] en m/s
        self.angles = np.zeros(3)       # [roll, pitch, yaw] en radians
        self.angular_rates = np.zeros(3)  # [p, q, r] en rad/s
    
    def step(self, thrust, torques):
        """
        Effectue une étape de simulation
        
        Args:
            thrust: Poussée totale en Newton (vers le haut du drone)
            torques: Couple [τx, τy, τz] en N⋅m pour roll, pitch, yaw
        """
        # Dynamique rotationnelle simplifiée (moment d'inertie = 1)
        I = np.array([0.1, 0.1, 0.1])  # Moments d'inertie simplifiés
        angular_acc = torques / I
        self.angular_rates += angular_acc * self.dt
        self.angles += self.angular_rates * self.dt
        
        # Limiter les angles pour éviter les singularités
        self.angles = np.clip(self.angles, -np.pi, np.pi)
        
        # Matrice de rotation du corps vers le monde
        R = self._rotation_matrix()
        
        # Force de poussée dans le repère monde
        thrust_body = np.array([0, 0, thrust])  # Poussée vers le haut du drone
        thrust_world = R @ thrust_body
        
        # Dynamique transitionnelle
        forces_world = thrust_world + np.array([0, 0, -self.mass * self.g])
        acceleration = forces_world / self.mass
        
        # Intégration
        self.velocity += acceleration * self.dt
        self.position += self.velocity * self.dt
    
    def _rotation_matrix(self):
        """
        Calcule la matrice de rotation du repère corps vers le repère monde
        Convention ZYX (yaw, pitch, roll)
        """
        roll, pitch, yaw = self.angles
        
        # Matrices de rotation élémentaires
        Rx = np.array([[1, 0, 0],
                       [0, np.cos(roll), np.sin(roll)],
                       [0, -np.sin(roll), np.cos(roll)]])
        
        Ry = np.array([[np.cos(pitch), 0, -np.sin(pitch)],
                       [0, 1, 0],
                       [np.sin(pitch), 0, np.cos(pitch)]])
        
        Rz = np.array([[np.cos(yaw), -np.sin(yaw), 0],
                       [np.sin(yaw), np.cos(yaw), 0],
                       [0, 0, 1]])
        
        return Rz @ Ry @ Rx
    
    def get_state(self):
        """
        Retourne l'état complet du drone
        
        Returns:
            dict: État du drone avec position, vitesse, angles, etc.
        """
        return {
            'position': self.position.copy(),
            'velocity': self.velocity.copy(),
            'angles': self.angles.copy(),
            'angular_rates': self.angular_rates.copy(),
            'rotation_matrix': self._rotation_matrix()
        }
    
    def set_state(self, position=None, velocity=None, angles=None, angular_rates=None):
        """
        Définit l'état du drone
        
        Args:
            position: Position [x, y, z]
            velocity: Vitesse [vx, vy, vz]
            angles: Angles [roll, pitch, yaw]
            angular_rates: Taux de rotation [p, q, r]
        """
        if position is not None:
            self.position = np.array(position, dtype=float)
        if velocity is not None:
            self.velocity = np.array(velocity, dtype=float)
        if angles is not None:
            self.angles = np.array(angles, dtype=float)
        if angular_rates is not None:
            self.angular_rates = np.array(angular_rates, dtype=float)
