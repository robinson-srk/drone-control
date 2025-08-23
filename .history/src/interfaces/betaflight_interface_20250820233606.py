"""
Interface Betaflight via SBUS
Basée sur le code Arduino legacy fourni
"""

import time
import serial
import struct
from typing import Dict, Any, Optional
import numpy as np

from .drone_interface import DroneInterface, DroneCommands


class BetaflightInterface(DroneInterface):
    """
    Interface Betaflight utilisant le protocole SBUS
    Basée sur le code Arduino legacy fourni
    """
    
    def __init__(self, 
                 serial_port: str = "/dev/ttyUSB0",
                 baud_rate: int = 115200,
                 sbus_frequency: float = 66.0,  # [Hz] - Fréquence SBUS (66Hz typique)
                 timeout: float = 1.0):
        """
        Initialise l'interface Betaflight
        
        Args:
            serial_port: Port série pour la communication
            baud_rate: Vitesse de communication
            sbus_frequency: Fréquence d'envoi SBUS [Hz]
            timeout: Timeout de communication [s]
        """
        self.serial_port = serial_port
        self.baud_rate = baud_rate
        self.sbus_frequency = sbus_frequency
        self.sbus_period = 1.0 / sbus_frequency
        self.timeout = timeout
        
        # Communication série
        self.serial_connection: Optional[serial.Serial] = None
        self.is_connected_flag = False
        
        # SBUS
        self.last_sbus_time = 0.0
        self.sbus_data = {
            'ch': [992] * 16,  # Valeurs par défaut (992 = neutre)
            'lost_frame': False,
            'failsafe': False,
            'ch17': False,
            'ch18': False
        }
        
        # Mapping des canaux
        self.channel_mapping = {
            'roll': 0,      # Canal 1 - Roll
            'pitch': 1,     # Canal 2 - Pitch
            'throttle': 2,  # Canal 3 - Throttle
            'yaw': 3,       # Canal 4 - Yaw
            'arm': 4        # Canal 5 - Arm
        }
        
        # Valeurs SBUS
        self.SBUS_MIN = 172    # Valeur minimale SBUS
        self.SBUS_MAX = 1811   # Valeur maximale SBUS
        self.SBUS_NEUTRAL = 992  # Valeur neutre SBUS
        
        # Logging
        import logging
        self.logger = logging.getLogger(__name__)
        
        self.logger.info(f"Interface Betaflight initialisée - Port: {serial_port}")
    
    def connect(self) -> bool:
        """
        Établit la connexion série avec la carte Betaflight
        
        Returns:
            bool: True si connexion réussie, False sinon
        """
        try:
            # Ouvrir la connexion série
            self.serial_connection = serial.Serial(
                port=self.serial_port,
                baudrate=self.baud_rate,
                timeout=self.timeout,
                write_timeout=self.timeout
            )
            
            # Attendre que la connexion soit établie
            time.sleep(0.1)
            
            if self.serial_connection.is_open:
                self.is_connected_flag = True
                self.logger.info(f"Connexion établie sur {self.serial_port}")
                
                # Initialiser les valeurs SBUS par défaut
                self._initialize_sbus_defaults()
                
                return True
            else:
                self.logger.error(f"Impossible d'ouvrir le port {self.serial_port}")
                return False
                
        except Exception as e:
            self.logger.error(f"Erreur de connexion: {e}")
            return False
    
    def disconnect(self) -> None:
        """Ferme la connexion série"""
        try:
            if self.serial_connection and self.serial_connection.is_open:
                # Envoyer des commandes de sécurité avant de fermer
                self._send_safety_commands()
                time.sleep(0.1)
                
                self.serial_connection.close()
                self.is_connected_flag = False
                self.logger.info("Connexion fermée")
                
        except Exception as e:
            self.logger.error(f"Erreur lors de la fermeture: {e}")
    
    def is_connected(self) -> bool:
        """
        Vérifie si la connexion est active
        
        Returns:
            bool: True si connecté, False sinon
        """
        return (self.is_connected_flag and 
                self.serial_connection and 
                self.serial_connection.is_open)
    
    def send_commands(self, commands: Dict[str, float]) -> bool:
        """
        Envoie les commandes au drone via SBUS
        
        Args:
            commands: Dictionnaire des commandes {roll, pitch, yaw, throttle, arm}
            
        Returns:
            bool: True si envoi réussi, False sinon
        """
        try:
            # Convertir les commandes en valeurs SBUS (toujours possible)
            self._convert_commands_to_sbus(commands)
            
            # Si connecté, envoyer les données SBUS
            if self.is_connected():
                return self._send_sbus_data()
            else:
                # Mode simulation : juste convertir les commandes
                self.logger.info("Mode simulation : commandes converties en SBUS")
                return True
            
        except Exception as e:
            self.logger.error(f"Erreur envoi commandes: {e}")
            return False
    
    def read_sensors(self) -> Optional[Dict[str, Any]]:
        """
        Lit les données des capteurs depuis Betaflight
        Note: Cette fonction nécessite une implémentation spécifique
        
        Returns:
            Dict[str, Any]: Données des capteurs ou None si non implémenté
        """
        # TODO: Implémenter la lecture des capteurs depuis Betaflight
        # Cela nécessite une communication bidirectionnelle
        self.logger.warning("Lecture des capteurs non implémentée")
        return None
    
    def get_status(self) -> Dict[str, Any]:
        """
        Retourne le statut de la connexion
        
        Returns:
            Dict[str, Any]: Statut de la connexion
        """
        return {
            'connected': self.is_connected(),
            'serial_port': self.serial_port,
            'baud_rate': self.baud_rate,
            'sbus_frequency': self.sbus_frequency,
            'last_sbus_time': self.last_sbus_time,
            'sbus_data': self.sbus_data.copy()
        }
    
    def _initialize_sbus_defaults(self) -> None:
        """Initialise les valeurs SBUS par défaut"""
        # Valeurs neutres pour tous les canaux
        for i in range(16):
            self.sbus_data['ch'][i] = self.SBUS_NEUTRAL
        
        # Configuration spécifique
        self.sbus_data['ch'][self.channel_mapping['throttle']] = self.SBUS_MIN  # Throttle à 0
        self.sbus_data['ch'][self.channel_mapping['arm']] = self.SBUS_MIN      # Désarmé par défaut
        
        self.logger.info("Valeurs SBUS par défaut initialisées")
    
    def _convert_commands_to_sbus(self, commands: Dict[str, float]) -> None:
        """
        Convertit les commandes en valeurs SBUS
        
        Args:
            commands: Commandes en unités SI
        """
        try:
            # Roll: -π/4 à π/4 rad → SBUS_MIN à SBUS_MAX
            if 'roll' in commands:
                roll_normalized = (commands['roll'] + np.pi/4) / (np.pi/2)  # 0 à 1
                roll_sbus = int(self.SBUS_MIN + roll_normalized * (self.SBUS_MAX - self.SBUS_MIN))
                self.sbus_data['ch'][self.channel_mapping['roll']] = np.clip(roll_sbus, self.SBUS_MIN, self.SBUS_MAX)
            
            # Pitch: -π/4 à π/4 rad → SBUS_MIN à SBUS_MAX
            if 'pitch' in commands:
                pitch_normalized = (commands['pitch'] + np.pi/4) / (np.pi/2)  # 0 à 1
                pitch_sbus = int(self.SBUS_MIN + pitch_normalized * (self.SBUS_MAX - self.SBUS_MIN))
                self.sbus_data['ch'][self.channel_mapping['pitch']] = np.clip(pitch_sbus, self.SBUS_MIN, self.SBUS_MAX)
            
            # Yaw: -π/2 à π/2 rad/s → SBUS_MIN à SBUS_MAX
            if 'yaw' in commands:
                yaw_normalized = (commands['yaw'] + np.pi/2) / np.pi  # 0 à 1
                yaw_sbus = int(self.SBUS_MIN + yaw_normalized * (self.SBUS_MAX - self.SBUS_MIN))
                self.sbus_data['ch'][self.channel_mapping['yaw']] = np.clip(yaw_sbus, self.SBUS_MIN, self.SBUS_MAX)
            
            # Throttle: 0.0 à 1.0 → SBUS_MIN à SBUS_MAX
            if 'throttle' in commands:
                throttle_sbus = int(self.SBUS_MIN + commands['throttle'] * (self.SBUS_MAX - self.SBUS_MIN))
                self.sbus_data['ch'][self.channel_mapping['throttle']] = np.clip(throttle_sbus, self.SBUS_MIN, self.SBUS_MAX)
            
            # Arm: bool → SBUS_MIN ou SBUS_MAX
            if 'arm' in commands:
                arm_sbus = self.SBUS_MAX if commands['arm'] else self.SBUS_MIN
                self.sbus_data['ch'][self.channel_mapping['arm']] = arm_sbus
            
        except Exception as e:
            self.logger.error(f"Erreur conversion commandes SBUS: {e}")
    
    def _send_sbus_data(self) -> bool:
        """
        Envoie les données SBUS via la connexion série
        
        Returns:
            bool: True si envoi réussi, False sinon
        """
        try:
            current_time = time.time()
            
            # Vérifier la fréquence SBUS
            if current_time - self.last_sbus_time < self.sbus_period:
                return True  # Trop tôt pour envoyer
            
            # Préparer les données pour l'Arduino
            # Format: 5 entiers (roll, pitch, throttle, yaw, arm)
            data_to_send = struct.pack('5i',
                self.sbus_data['ch'][self.channel_mapping['roll']],
                self.sbus_data['ch'][self.channel_mapping['pitch']],
                self.sbus_data['ch'][self.channel_mapping['throttle']],
                self.sbus_data['ch'][self.channel_mapping['yaw']],
                self.sbus_data['ch'][self.channel_mapping['arm']]
            )
            
            # Envoyer via la connexion série
            if self.serial_connection and self.serial_connection.is_open:
                self.serial_connection.write(data_to_send)
                self.serial_connection.flush()
                
                self.last_sbus_time = current_time
                return True
            else:
                return False
                
        except Exception as e:
            self.logger.error(f"Erreur envoi SBUS: {e}")
            return False
    
    def _send_safety_commands(self) -> None:
        """Envoie des commandes de sécurité avant fermeture"""
        try:
            safety_commands = {
                'roll': 0.0,
                'pitch': 0.0,
                'yaw': 0.0,
                'throttle': 0.0,
                'arm': False
            }
            
            self._convert_commands_to_sbus(safety_commands)
            self._send_sbus_data()
            
            self.logger.info("Commandes de sécurité envoyées")
            
        except Exception as e:
            self.logger.error(f"Erreur commandes de sécurité: {e}")
    
    def set_sbus_frequency(self, frequency: float) -> None:
        """
        Modifie la fréquence d'envoi SBUS
        
        Args:
            frequency: Nouvelle fréquence [Hz]
        """
        self.sbus_frequency = frequency
        self.sbus_period = 1.0 / frequency
        self.logger.info(f"Fréquence SBUS modifiée: {frequency} Hz")
    
    def get_sbus_values(self) -> Dict[str, int]:
        """
        Retourne les valeurs SBUS actuelles
        
        Returns:
            Dict[str, int]: Valeurs SBUS par canal
        """
        return {
            'roll': int(self.sbus_data['ch'][self.channel_mapping['roll']]),
            'pitch': int(self.sbus_data['ch'][self.channel_mapping['pitch']]),
            'throttle': int(self.sbus_data['ch'][self.channel_mapping['throttle']]),
            'yaw': int(self.sbus_data['ch'][self.channel_mapping['yaw']]),
            'arm': int(self.sbus_data['ch'][self.channel_mapping['arm']])
        }
