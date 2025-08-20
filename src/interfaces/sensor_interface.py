"""
Interface abstraite pour les capteurs
Architecture hexagonale - Port de sortie
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import numpy as np
from numpy.typing import NDArray


class SensorInterface(ABC):
    """
    Interface abstraite pour les capteurs
    Permet d'implémenter différents types de capteurs (GPS, IMU, etc.)
    """
    
    @abstractmethod
    def initialize(self) -> bool:
        """
        Initialise le capteur
        
        Returns:
            bool: True si initialisation réussie, False sinon
        """
        pass
    
    @abstractmethod
    def read_data(self) -> Optional[Dict[str, Any]]:
        """
        Lit les données du capteur
        
        Returns:
            Dict[str, Any]: Données du capteur ou None si erreur
        """
        pass
    
    @abstractmethod
    def is_ready(self) -> bool:
        """
        Vérifie si le capteur est prêt
        
        Returns:
            bool: True si prêt, False sinon
        """
        pass
    
    @abstractmethod
    def get_calibration_status(self) -> Dict[str, Any]:
        """
        Retourne le statut de calibration
        
        Returns:
            Dict[str, Any]: Statut de calibration
        """
        pass


class DroneSensors:
    """
    Structure des données des capteurs du drone
    """
    
    def __init__(self):
        """Initialise les capteurs"""
        self.position: NDArray[np.float64] = np.zeros(3)      # [m] - Position GPS
        self.velocity: NDArray[np.float64] = np.zeros(3)      # [m/s] - Vitesse
        self.acceleration: NDArray[np.float64] = np.zeros(3)  # [m/s²] - Accélération
        self.angles: NDArray[np.float64] = np.zeros(3)        # [rad] - Angles IMU
        self.angular_rates: NDArray[np.float64] = np.zeros(3) # [rad/s] - Taux de rotation
        self.magnetic_field: NDArray[np.float64] = np.zeros(3) # [µT] - Champ magnétique
        self.temperature: float = 25.0                         # [°C] - Température
        self.pressure: float = 101325.0                        # [Pa] - Pression atmosphérique
        self.altitude: float = 0.0                             # [m] - Altitude barométrique
        self.timestamp: float = 0.0                            # [s] - Timestamp de la mesure
    
    def update_from_dict(self, data: Dict[str, Any]) -> None:
        """Met à jour depuis un dictionnaire"""
        if 'position' in data:
            self.position = np.asarray(data['position'], dtype=np.float64)
        if 'velocity' in data:
            self.velocity = np.asarray(data['velocity'], dtype=np.float64)
        if 'acceleration' in data:
            self.acceleration = np.asarray(data['acceleration'], dtype=np.float64)
        if 'angles' in data:
            self.angles = np.asarray(data['angles'], dtype=np.float64)
        if 'angular_rates' in data:
            self.angular_rates = np.asarray(data['angular_rates'], dtype=np.float64)
        if 'magnetic_field' in data:
            self.magnetic_field = np.asarray(data['magnetic_field'], dtype=np.float64)
        if 'temperature' in data:
            self.temperature = float(data['temperature'])
        if 'pressure' in data:
            self.pressure = float(data['pressure'])
        if 'altitude' in data:
            self.altitude = float(data['altitude'])
        if 'timestamp' in data:
            self.timestamp = float(data['timestamp'])
    
    def to_dict(self) -> Dict[str, Any]:
        """Convertit en dictionnaire"""
        return {
            'position': self.position.tolist(),
            'velocity': self.velocity.tolist(),
            'acceleration': self.acceleration.tolist(),
            'angles': self.angles.tolist(),
            'angular_rates': self.angular_rates.tolist(),
            'magnetic_field': self.magnetic_field.tolist(),
            'temperature': self.temperature,
            'pressure': self.pressure,
            'altitude': self.altitude,
            'timestamp': self.timestamp
        }
    
    def __str__(self) -> str:
        return f"DroneSensors(pos={self.position}, vel={self.velocity}, " \
               f"angles={self.angles}, temp={self.temperature:.1f}°C)"
