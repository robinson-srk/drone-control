"""
Interface abstraite pour la communication avec les drones
Architecture hexagonale - Port d'entrée
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import numpy as np
from numpy.typing import NDArray


class DroneInterface(ABC):
    """
    Interface abstraite pour la communication avec les drones
    Permet d'implémenter différents protocoles (SBUS, MAVLink, etc.)
    """
    
    @abstractmethod
    def connect(self) -> bool:
        """
        Établit la connexion avec le drone
        
        Returns:
            bool: True si connexion réussie, False sinon
        """
        pass
    
    @abstractmethod
    def disconnect(self) -> None:
        """Ferme la connexion avec le drone"""
        pass
    
    @abstractmethod
    def is_connected(self) -> bool:
        """
        Vérifie si la connexion est active
        
        Returns:
            bool: True si connecté, False sinon
        """
        pass
    
    @abstractmethod
    def send_commands(self, commands: Dict[str, float]) -> bool:
        """
        Envoie les commandes au drone
        
        Args:
            commands: Dictionnaire des commandes {roll, pitch, yaw, throttle, arm}
            
        Returns:
            bool: True si envoi réussi, False sinon
        """
        pass
    
    @abstractmethod
    def read_sensors(self) -> Optional[Dict[str, Any]]:
        """
        Lit les données des capteurs du drone
        
        Returns:
            Dict[str, Any]: Données des capteurs ou None si erreur
        """
        pass
    
    @abstractmethod
    def get_status(self) -> Dict[str, Any]:
        """
        Retourne le statut de la connexion
        
        Returns:
            Dict[str, Any]: Statut de la connexion
        """
        pass


class DroneCommands:
    """
    Structure des commandes standardisées pour les drones
    """
    
    def __init__(self, 
                 roll: float = 0.0,      # [rad] - Roll (-π/4 à π/4)
                 pitch: float = 0.0,     # [rad] - Pitch (-π/4 à π/4)
                 yaw: float = 0.0,       # [rad/s] - Taux de rotation Yaw
                 throttle: float = 0.0,  # [0.0 à 1.0] - Poussée normalisée
                 arm: bool = False):     # [-] - Armement des moteurs
        """
        Initialise les commandes du drone
        
        Args:
            roll: Angle de roll [rad]
            pitch: Angle de pitch [rad]
            yaw: Taux de rotation yaw [rad/s]
            throttle: Poussée normalisée [0.0 à 1.0]
            arm: État d'armement des moteurs
        """
        self.roll = np.clip(roll, -np.pi/4, np.pi/4)
        self.pitch = np.clip(pitch, -np.pi/4, np.pi/4)
        self.yaw = yaw
        self.throttle = np.clip(throttle, 0.0, 1.0)
        self.arm = arm
    
    def to_dict(self) -> Dict[str, float]:
        """Convertit en dictionnaire"""
        return {
            'roll': self.roll,
            'pitch': self.pitch,
            'yaw': self.yaw,
            'throttle': self.throttle,
            'arm': float(self.arm)
        }
    
    def __str__(self) -> str:
        return f"DroneCommands(roll={self.roll:.3f}, pitch={self.pitch:.3f}, " \
               f"yaw={self.yaw:.3f}, throttle={self.throttle:.3f}, arm={self.arm})"
