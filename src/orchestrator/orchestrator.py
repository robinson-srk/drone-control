"""
Orchestrateur principal pour la simulation de drone
Architecture hexagonale - Cœur métier
"""

import time
import logging
from typing import Optional, Dict, Any
import numpy as np

from ..core.drone_model import DroneModel, DroneParameters
from ..core.controllers_robust_offsets import DroneControllerRobust
from ..interfaces.drone_interface import DroneInterface, DroneCommands
from ..interfaces.sensor_interface import SensorInterface, DroneSensors


class DroneOrchestrator:
    """
    Orchestrateur principal qui coordonne :
    - Simulation du drone (modèle physique)
    - Contrôleur PID
    - Interface avec le drone réel
    - Gestion des capteurs
    """
    
    def __init__(self, 
                 drone_interface: DroneInterface,
                 sensor_interface: Optional[SensorInterface] = None,
                 simulation_mode: bool = True,
                 control_frequency: float = 100.0):
        """
        Initialise l'orchestrateur
        
        Args:
            drone_interface: Interface de communication avec le drone
            sensor_interface: Interface des capteurs (optionnel)
            simulation_mode: Mode simulation (True) ou réel (False)
            control_frequency: Fréquence de contrôle [Hz]
        """
        # Configuration
        self.simulation_mode = simulation_mode
        self.control_frequency = control_frequency
        self.control_period = 1.0 / control_frequency
        
        # Interfaces
        self.drone_interface = drone_interface
        self.sensor_interface = sensor_interface
        
        # Modèle et contrôleur
        self.drone_model = DroneModel()
        self.controller = DroneControllerRobust()
        
        # État du système
        self.is_running = False
        self.is_armed = False
        self.target_position = np.array([0.0, 0.0, 1.0])  # [m] - Position cible par défaut
        self.target_yaw = 0.0                              # [rad] - Yaw cible
        
        # Timing
        self.last_control_time = 0.0
        self.control_loop_count = 0
        
        # Logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
        
        self.logger.info(f"Orchestrateur initialisé - Mode: {'Simulation' if simulation_mode else 'Réel'}")
    
    def start(self) -> bool:
        """
        Démarre l'orchestrateur
        
        Returns:
            bool: True si démarrage réussi, False sinon
        """
        try:
            # Connexion au drone
            if not self.drone_interface.connect():
                self.logger.error("Échec de connexion au drone")
                return False
            
            # Initialisation des capteurs
            if self.sensor_interface and not self.sensor_interface.initialize():
                self.logger.warning("Échec d'initialisation des capteurs")
            
            self.is_running = True
            self.last_control_time = time.time()
            
            self.logger.info("Orchestrateur démarré avec succès")
            return True
            
        except Exception as e:
            self.logger.error(f"Erreur au démarrage: {e}")
            return False
    
    def stop(self) -> None:
        """Arrête l'orchestrateur"""
        self.is_running = False
        
        # Désarmer le drone
        if self.is_armed:
            self._disarm_drone()
        
        # Fermer la connexion
        self.drone_interface.disconnect()
        
        self.logger.info("Orchestrateur arrêté")
    
    def set_target(self, position: np.ndarray, yaw: float = 0.0) -> None:
        """
        Définit la position cible
        
        Args:
            position: Position cible [x, y, z] en [m]
            yaw: Angle yaw cible [rad]
        """
        self.target_position = np.asarray(position, dtype=np.float64)
        self.target_yaw = yaw
        
        self.logger.info(f"Nouvelle cible: position={position}, yaw={np.degrees(yaw):.1f}°")
    
    def arm_drone(self) -> bool:
        """
        Arme le drone
        
        Returns:
            bool: True si armement réussi, False sinon
        """
        try:
            commands = DroneCommands(arm=True)
            if self.drone_interface.send_commands(commands.to_dict()):
                self.is_armed = True
                self.logger.info("Drone armé")
                return True
            else:
                self.logger.error("Échec de l'armement")
                return False
        except Exception as e:
            self.logger.error(f"Erreur lors de l'armement: {e}")
            return False
    
    def disarm_drone(self) -> bool:
        """
        Désarme le drone
        
        Returns:
            bool: True si désarmement réussi, False sinon
        """
        try:
            commands = DroneCommands(arm=False)
            if self.drone_interface.send_commands(commands.to_dict()):
                self.is_armed = False
                self.logger.info("Drone désarmé")
                return True
            else:
                self.logger.error("Échec du désarmement")
                return False
        except Exception as e:
            self.logger.error(f"Erreur lors du désarmement: {e}")
            return False
    
    def _disarm_drone(self) -> None:
        """Désarme le drone (méthode interne)"""
        try:
            commands = DroneCommands(arm=False)
            self.drone_interface.send_commands(commands.to_dict())
            self.is_armed = False
        except:
            pass  # Ignorer les erreurs lors de l'arrêt
    
    def control_loop(self) -> None:
        """
        Boucle de contrôle principale
        Exécutée à la fréquence de contrôle spécifiée
        """
        if not self.is_running:
            return
        
        current_time = time.time()
        
        # Vérifier la fréquence de contrôle
        if current_time - self.last_control_time < self.control_period:
            return
        
        try:
            # 1. LIRE LES CAPTEURS (si disponibles)
            sensor_data = None
            if self.sensor_interface and self.sensor_interface.is_ready():
                sensor_data = self.sensor_interface.read_data()
            
            # 2. CALCULER LES COMMANDES
            if self.simulation_mode:
                # Mode simulation : utiliser le modèle
                commands = self._calculate_commands_simulation()
            else:
                # Mode réel : utiliser les capteurs
                commands = self._calculate_commands_real(sensor_data)
            
            # 3. ENVOYER LES COMMANDES
            if self.is_armed and commands:
                self.drone_interface.send_commands(commands.to_dict())
            
            # 4. METTRE À JOUR LE MODÈLE (mode simulation)
            if self.simulation_mode:
                self._update_simulation(commands)
            
            # 5. METTRE À JOUR LE TIMING
            self.last_control_time = current_time
            self.control_loop_count += 1
            
            # Log périodique
            if self.control_loop_count % 100 == 0:
                self.logger.info(f"Boucle de contrôle #{self.control_loop_count}")
                
        except Exception as e:
            self.logger.error(f"Erreur dans la boucle de contrôle: {e}")
    
    def _calculate_commands_simulation(self) -> Optional[DroneCommands]:
        """
        Calcule les commandes en mode simulation
        
        Returns:
            DroneCommands: Commandes calculées ou None si erreur
        """
        try:
            # Obtenir l'état perçu (avec bruit et latence)
            perceived_state = self.drone_model.get_perceived_state()
            
            # Calculer les commandes avec le contrôleur
            current_state = {
                'position': perceived_state['position'],
                'velocity': perceived_state['velocity'],
                'angles': perceived_state['angles']
            }
            
            control_output = self.controller.compute_control(
                current_state=current_state,
                target_position=self.target_position,
                target_yaw=self.target_yaw,
                dt=self.params.dt
            )
            
            # Convertir en commandes drone
            commands = DroneCommands(
                roll=control_output['roll'],
                pitch=control_output['pitch'],
                yaw=control_output['yaw'],
                throttle=control_output['throttle'],
                arm=self.is_armed
            )
            
            return commands
            
        except Exception as e:
            self.logger.error(f"Erreur calcul commandes simulation: {e}")
            return None
    
    def _calculate_commands_real(self, sensor_data: Optional[Dict[str, Any]]) -> Optional[DroneCommands]:
        """
        Calcule les commandes en mode réel
        
        Args:
            sensor_data: Données des capteurs
            
        Returns:
            DroneCommands: Commandes calculées ou None si erreur
        """
        try:
            if not sensor_data:
                # Pas de données capteurs, utiliser des commandes de sécurité
                return DroneCommands(arm=self.is_armed)
            
            # Extraire les données des capteurs
            position = np.array(sensor_data.get('position', [0, 0, 0]))
            velocity = np.array(sensor_data.get('velocity', [0, 0, 0]))
            angles = np.array(sensor_data.get('angles', [0, 0, 0]))
            angular_rates = np.array(sensor_data.get('angular_rates', [0, 0, 0]))
            
            # Calculer les commandes avec le contrôleur
            current_state = {
                'position': position,
                'velocity': velocity,
                'angles': angles
            }
            
            control_output = self.controller.compute_control(
                current_state=current_state,
                target_position=self.target_position,
                target_yaw=self.target_yaw,
                dt=self.params.dt
            )
            
            # Convertir en commandes drone
            commands = DroneCommands(
                roll=control_output['roll'],
                pitch=control_output['pitch'],
                yaw=control_output['yaw'],
                throttle=control_output['throttle'],
                arm=self.is_armed
            )
            
            return commands
            
        except Exception as e:
            self.logger.error(f"Erreur calcul commandes réel: {e}")
            return None
    
    def _update_simulation(self, commands: DroneCommands) -> None:
        """
        Met à jour la simulation avec les commandes
        
        Args:
            commands: Commandes calculées
        """
        try:
            # Convertir les commandes en thrust et torques
            thrust = commands.throttle * 20.0  # [N] - Poussée maximale 20N
            torques = np.array([
                commands.roll * 2.0,      # [N⋅m] - Couple roll
                commands.pitch * 2.0,     # [N⋅m] - Couple pitch
                commands.yaw * 2.0        # [N⋅m] - Couple yaw
            ])
            
            # Mettre à jour le modèle
            self.drone_model.step(thrust, torques)
            
        except Exception as e:
            self.logger.error(f"Erreur mise à jour simulation: {e}")
    
    def get_status(self) -> Dict[str, Any]:
        """
        Retourne le statut complet de l'orchestrateur
        
        Returns:
            Dict[str, Any]: Statut de l'orchestrateur
        """
        return {
            'is_running': self.is_running,
            'is_armed': self.is_armed,
            'simulation_mode': self.simulation_mode,
            'control_frequency': self.control_frequency,
            'control_loop_count': self.control_loop_count,
            'target_position': self.target_position.tolist(),
            'target_yaw': self.target_yaw,
            'drone_connected': self.drone_interface.is_connected(),
            'sensors_ready': self.sensor_interface.is_ready() if self.sensor_interface else False
        }
    
    def run_continuous(self, duration: float = 60.0) -> None:
        """
        Exécute l'orchestrateur en continu
        
        Args:
            duration: Durée d'exécution [s]
        """
        start_time = time.time()
        
        self.logger.info(f"Démarrage exécution continue - Durée: {duration}s")
        
        while self.is_running and (time.time() - start_time) < duration:
            self.control_loop()
            time.sleep(0.001)  # 1ms pour éviter de surcharger le CPU
        
        self.logger.info("Exécution continue terminée")
