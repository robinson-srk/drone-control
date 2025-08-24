#!/usr/bin/env python3
"""
Modèle physique du drone quadricoptère
Version améliorée avec dataclasses, typage et paramètres organisés
"""

from dataclasses import dataclass, field
from typing import List, Tuple, Dict, Any, Optional
import numpy as np
from numpy.typing import NDArray


@dataclass
class DroneParameters:
    """
    Paramètres physiques du drone avec unités spécifiées
    """
    # Paramètres de masse et inertie
    mass: float = 1.0                    # [kg] - Masse totale du drone
    inertia_roll: float = 0.1            # [kg⋅m²] - Moment d'inertie autour de l'axe X (roll)
    inertia_pitch: float = 0.1           # [kg⋅m²] - Moment d'inertie autour de l'axe Y (pitch)
    inertia_yaw: float = 0.1             # [kg⋅m²] - Moment d'inertie autour de l'axe Z (yaw)
    
    # Paramètres physiques
    gravity: float = 9.81                 # [m/s²] - Accélération gravitationnelle
    dt: float = 0.01                     # [s] - Pas de temps de simulation
    
    # Limites de sécurité
    max_roll_angle: float = np.pi        # [rad] - Angle de roll maximum (±180°)
    max_pitch_angle: float = np.pi       # [rad] - Angle de pitch maximum (±180°)
    max_yaw_angle: float = np.pi         # [rad] - Angle de yaw maximum (±180°)
    
    # Paramètres de contrôle
    max_thrust: float = 20.0             # [N] - Poussée maximale
    min_thrust: float = 0.0              # [N] - Poussée minimale
    max_torque: float = 2.0              # [N⋅m] - Couple maximum par axe
    
    # Paramètres de latence système
    command_latency: float = 0.010       # [s] - Latence de commande (10ms typique Betaflight)
    
    # Paramètres de bruit et latence de mesure
    measurement_latency: float = 0.010   # [s] - Latence de mesure (10ms typique)
    position_noise_std: float = 0.01     # [m] - Bruit position (1cm typique)
    velocity_noise_std: float = 0.05     # [m/s] - Bruit vitesse (5cm/s typique)
    angle_noise_std: float = 0.002       # [rad] - Bruit angle (~0.1° typique)
    angular_rate_noise_std: float = 0.01 # [rad/s] - Bruit taux rotation (~0.6°/s typique)
    
    # Paramètres d'offset des capteurs (simulation d'incertitude de position initiale)
    angle_offset: NDArray[np.float64] = field(default_factory=lambda: np.zeros(3))  # [rad] - Offset [roll, pitch, yaw]


@dataclass
class DroneState:
    """
    État complet du drone avec unités spécifiées
    """
    # Position et orientation
    position: NDArray[np.float64] = field(default_factory=lambda: np.zeros(3))      # [m] - Position [x, y, z]
    velocity: NDArray[np.float64] = field(default_factory=lambda: np.zeros(3))      # [m/s] - Vitesse [vx, vy, vz]
    angles: NDArray[np.float64] = field(default_factory=lambda: np.zeros(3))        # [rad] - Angles [roll, pitch, yaw]
    angular_rates: NDArray[np.float64] = field(default_factory=lambda: np.zeros(3)) # [rad/s] - Taux de rotation [p, q, r]
    
    def __post_init__(self) -> None:
        """Validation des types après initialisation"""
        self.position = np.asarray(self.position, dtype=np.float64)
        self.velocity = np.asarray(self.velocity, dtype=np.float64)
        self.angles = np.asarray(self.angles, dtype=np.float64)
        self.angular_rates = np.asarray(self.angular_rates, dtype=np.float64)
    
    def copy(self) -> 'DroneState':
        """Retourne une copie profonde de l'état"""
        return DroneState(
            position=self.position.copy(),
            velocity=self.velocity.copy(),
            angles=self.angles.copy(),
            angular_rates=self.angular_rates.copy()
        )


@dataclass
class Position3D:
    """Position 3D en mètres"""
    x: float = 0.0  # [m] - Position X
    y: float = 0.0  # [m] - Position Y
    z: float = 0.0  # [m] - Position Z
    
    def to_array(self) -> NDArray[np.float64]:
        """Convertit en array numpy"""
        return np.array([self.x, self.y, self.z], dtype=np.float64)
    
    @classmethod
    def from_array(cls, arr: NDArray[np.float64]) -> 'Position3D':
        """Crée depuis un array numpy"""
        return cls(x=arr[0], y=arr[1], z=arr[2])

@dataclass
class Velocity3D:
    """Vitesse 3D en mètres par seconde"""
    vx: float = 0.0  # [m/s] - Vitesse X
    vy: float = 0.0  # [m/s] - Vitesse Y
    vz: float = 0.0  # [m/s] - Vitesse Z
    
    def to_array(self) -> NDArray[np.float64]:
        """Convertit en array numpy"""
        return np.array([self.vx, self.vy, self.vz], dtype=np.float64)
    
    @classmethod
    def from_array(cls, arr: NDArray[np.float64]) -> 'Velocity3D':
        """Crée depuis un array numpy"""
        return cls(vx=arr[0], vy=arr[1], vz=arr[2])

@dataclass
class Angles3D:
    """Angles 3D en radians"""
    roll: float = 0.0   # [rad] - Angle de roll
    pitch: float = 0.0  # [rad] - Angle de pitch
    yaw: float = 0.0    # [rad] - Angle de yaw
    
    def to_array(self) -> NDArray[np.float64]:
        """Convertit en array numpy"""
        return np.array([self.roll, self.pitch, self.yaw], dtype=np.float64)
    
    @classmethod
    def from_array(cls, arr: NDArray[np.float64]) -> 'Angles3D':
        """Crée depuis un array numpy"""
        return cls(roll=arr[0], pitch=arr[1], yaw=arr[2])

@dataclass
class AngularRates3D:
    """Taux de rotation 3D en radians par seconde"""
    p: float = 0.0  # [rad/s] - Taux de rotation roll
    q: float = 0.0  # [rad/s] - Taux de rotation pitch
    r: float = 0.0  # [rad/s] - Taux de rotation yaw
    
    def to_array(self) -> NDArray[np.float64]:
        """Convertit en array numpy"""
        return np.array([self.p, self.q, self.r], dtype=np.float64)
    
    @classmethod
    def from_array(cls, arr: NDArray[np.float64]) -> 'AngularRates3D':
        """Crée depuis un array numpy"""
        return cls(p=arr[0], q=arr[1], r=arr[2])

@dataclass
class DroneStateReturn:
    """
    État retourné par get_state() avec unités spécifiées
    """
    position: Position3D = field(default_factory=Position3D)      # [m] - Position [x, y, z]
    velocity: Velocity3D = field(default_factory=Velocity3D)      # [m/s] - Vitesse [vx, vy, vz]
    angles: Angles3D = field(default_factory=Angles3D)            # [rad] - Angles [roll, pitch, yaw]
    angular_rates: AngularRates3D = field(default_factory=AngularRates3D) # [rad/s] - Taux de rotation [p, q, r]





class DroneModel:
    """
    Modèle physique amélioré d'un drone quadricoptère
    Utilise des dataclasses pour une meilleure organisation et typage
    """
    
    def __init__(self, mass: float = 1.0, dt: float = 0.01, params: Optional[DroneParameters] = None) -> None:
        """
        Initialise le modèle de drone
        
        Args:
            mass: Masse du drone [kg] (maintenu pour compatibilité)
            dt: Pas de temps [s] (maintenu pour compatibilité)
            params: Paramètres du drone (utilise les valeurs par défaut si None)
        """
        # Créer les paramètres avec les valeurs fournies ou par défaut
        if params is None:
            self.params = DroneParameters(mass=mass, dt=dt)
        else:
            # Mettre à jour les paramètres fournis avec mass et dt
            params.mass = mass
            params.dt = dt
            self.params = params
        
        self.state: DroneState = DroneState()
        
        # Vecteur des moments d'inertie [kg⋅m²]
        self._inertia_vector: NDArray[np.float64] = np.array([
            self.params.inertia_roll,
            self.params.inertia_pitch,
            self.params.inertia_yaw
        ], dtype=np.float64)
        
        # Buffer de commandes différées pour simuler la latence
        self._command_buffer: List[Tuple[float, float, NDArray[np.float64]]] = []
        self._current_time: float = 0.0
        
        # Buffer de mesures pour simuler la latence de mesure
        self._measurement_buffer: List[Tuple[float, DroneState]] = []
    
    def reset(self) -> None:
        """Remet le drone à l'état initial"""
        self.state = DroneState()
        self._command_buffer.clear()
        self._measurement_buffer.clear()
        self._current_time = 0.0
    
    def step(self, thrust: float, torques: NDArray[np.float64], step_second: Optional[float] = None) -> None:
        """
        Effectue une étape de simulation
        
        Args:
            thrust: Poussée totale [N] (vers le haut du drone)
            torques: Couple [τx, τy, τz] [N⋅m] pour roll, pitch, yaw
            step_second: Durée totale de cette étape [s] (défaut: self.params.dt)
        """
        # Utiliser la durée fournie ou la durée par défaut
        if step_second is None:
            step_second = self.params.dt
        
        # Calculer le nombre de sous-étapes nécessaires
        num_substeps = max(1, int(step_second / self.params.dt))
        dt_substep = step_second / num_substeps
        
        # Effectuer les sous-étapes avec la précision dt
        for _ in range(num_substeps):
            # Validation des entrées
            thrust = np.clip(thrust, self.params.min_thrust, self.params.max_thrust)
            torques = np.asarray(torques, dtype=np.float64)
            torques = np.clip(torques, -self.params.max_torque, self.params.max_torque)
            
            # 1. DYNAMIQUE ROTATIONNELLE
            # Accélération angulaire [rad/s²] = Couple [N⋅m] / Moment d'inertie [kg⋅m²]
            angular_acceleration: NDArray[np.float64] = torques / self._inertia_vector
            
            # Intégration des taux de rotation [rad/s]
            self.state.angular_rates += angular_acceleration * dt_substep
            
            # Intégration des angles [rad]
            self.state.angles += self.state.angular_rates * dt_substep
            
            # Limitation des angles pour éviter les singularités
            self.state.angles[0] = np.clip(self.state.angles[0], -self.params.max_roll_angle, self.params.max_roll_angle)
            self.state.angles[1] = np.clip(self.state.angles[1], -self.params.max_pitch_angle, self.params.max_pitch_angle)
            self.state.angles[2] = np.clip(self.state.angles[2], -self.params.max_yaw_angle, self.params.max_yaw_angle)
            
            # 2. DYNAMIQUE TRANSITIONNELLE
            # Matrice de rotation du corps vers le monde
            rotation_matrix: NDArray[np.float64] = self._compute_rotation_matrix()
            
            # Force de poussée dans le repère monde [N]
            thrust_body: NDArray[np.float64] = np.array([0.0, 0.0, thrust], dtype=np.float64)
            thrust_world: NDArray[np.float64] = rotation_matrix @ thrust_body
            
            # Forces totales dans le repère monde [N]
            gravity_force: NDArray[np.float64] = np.array([0.0, 0.0, -self.params.mass * self.params.gravity], dtype=np.float64)
            total_forces: NDArray[np.float64] = thrust_world + gravity_force
            
            # Accélération [m/s²] = Force [N] / Masse [kg]
            acceleration: NDArray[np.float64] = total_forces / self.params.mass
            
            # Intégration de la vitesse [m/s]
            self.state.velocity += acceleration * dt_substep
            
            # Intégration de la position [m]
            self.state.position += self.state.velocity * dt_substep
            
            # Mettre à jour le temps de simulation
            self._current_time += dt_substep
    
    def _apply_dynamics(self, thrust: float, torques: NDArray[np.float64]) -> None:
        """
        Applique la dynamique du drone (méthode interne)
        
        Args:
            thrust: Poussée totale [N]
            torques: Couple [τx, τy, τz] [N⋅m]
        """
        # 1. DYNAMIQUE ROTATIONNELLE
        # Accélération angulaire [rad/s²] = Couple [N⋅m] / Moment d'inertie [kg⋅m²]
        angular_acceleration: NDArray[np.float64] = torques / self._inertia_vector
        
        # Intégration des taux de rotation [rad/s]
        self.state.angular_rates += angular_acceleration * self.params.dt
        
        # Intégration des angles [rad]
        self.state.angles += self.state.angular_rates * self.params.dt
        
        # Limitation des angles pour éviter les singularités
        self.state.angles[0] = np.clip(self.state.angles[0], -self.params.max_roll_angle, self.params.max_roll_angle)
        self.state.angles[1] = np.clip(self.state.angles[1], -self.params.max_pitch_angle, self.params.max_pitch_angle)
        self.state.angles[2] = np.clip(self.state.angles[2], -self.params.max_yaw_angle, self.params.max_yaw_angle)
        
        # 2. DYNAMIQUE TRANSITIONNELLE
        # Matrice de rotation du corps vers le monde
        rotation_matrix: NDArray[np.float64] = self._compute_rotation_matrix()
        
        # Force de poussée dans le repère monde [N]
        thrust_body: NDArray[np.float64] = np.array([0.0, 0.0, thrust], dtype=np.float64)
        thrust_world: NDArray[np.float64] = rotation_matrix @ thrust_body
        
        # Forces totales dans le repère monde [N]
        gravity_force: NDArray[np.float64] = np.array([0.0, 0.0, -self.params.mass * self.params.gravity], dtype=np.float64)
        total_forces: NDArray[np.float64] = thrust_world + gravity_force
        
        # Accélération [m/s²] = Force [N] / Masse [kg]
        acceleration: NDArray[np.float64] = total_forces / self.params.mass
        
        # Intégration de la vitesse [m/s]
        self.state.velocity += acceleration * self.params.dt
        
        # Intégration de la position [m]
        self.state.position += self.state.velocity * self.params.dt
    
    def _compute_rotation_matrix(self) -> NDArray[np.float64]:
        """
        Calcule la matrice de rotation du repère corps vers le repère monde
        Convention ZYX (yaw, pitch, roll)
        
        Returns:
            NDArray[np.float64]: Matrice de rotation 3x3
        """
        roll, pitch, yaw = self.state.angles
        
        # Matrices de rotation élémentaires
        # Rotation autour de l'axe X (roll)
        Rx: NDArray[np.float64] = np.array([
            [1.0, 0.0, 0.0],
            [0.0, np.cos(roll), np.sin(roll)],
            [0.0, -np.sin(roll), np.cos(roll)]
        ], dtype=np.float64)
        
        # Rotation autour de l'axe Y (pitch)
        Ry: NDArray[np.float64] = np.array([
            [np.cos(pitch), 0.0, -np.sin(pitch)],
            [0.0, 1.0, 0.0],
            [np.sin(pitch), 0.0, np.cos(pitch)]
        ], dtype=np.float64)
        
        # Rotation autour de l'axe Z (yaw)
        Rz: NDArray[np.float64] = np.array([
            [np.cos(yaw), -np.sin(yaw), 0.0],
            [np.sin(yaw), np.cos(yaw), 0.0],
            [0.0, 0.0, 1.0]
        ], dtype=np.float64)
        
        # Composition des rotations: R = Rz @ Ry @ Rx
        return Rz @ Ry @ Rx
    
    def _compute_rotation_matrix_from_angles(self, angles: NDArray[np.float64]) -> NDArray[np.float64]:
        """
        Calcule la matrice de rotation à partir d'angles donnés
        
        Args:
            angles: Angles [roll, pitch, yaw] en [rad]
            
        Returns:
            NDArray[np.float64]: Matrice de rotation 3x3
        """
        roll, pitch, yaw = angles
        
        # Matrices de rotation élémentaires
        # Rotation autour de l'axe X (roll)
        Rx: NDArray[np.float64] = np.array([
            [1.0, 0.0, 0.0],
            [0.0, np.cos(roll), np.sin(roll)],
            [0.0, -np.sin(roll), np.cos(roll)]
        ], dtype=np.float64)
        
        # Rotation autour de l'axe Y (pitch)
        Ry: NDArray[np.float64] = np.array([
            [np.cos(pitch), 0.0, -np.sin(pitch)],
            [0.0, 1.0, 0.0],
            [np.sin(pitch), 0.0, np.cos(pitch)]
        ], dtype=np.float64)
        
        # Rotation autour de l'axe Z (yaw)
        Rz: NDArray[np.float64] = np.array([
            [np.cos(yaw), -np.sin(yaw), 0.0],
            [np.sin(yaw), np.cos(yaw), 0.0],
            [0.0, 0.0, 1.0]
        ], dtype=np.float64)
        
        # Composition des rotations: R = Rz @ Ry @ Rx
        return Rz @ Ry @ Rx
    
    def _add_measurement_noise(self, state: DroneState) -> DroneState:
        """
        Ajoute du bruit gaussien réaliste aux mesures
        
        Args:
            state: État réel du drone
            
        Returns:
            DroneState: État avec bruit ajouté
        """
        # Créer une copie pour ne pas modifier l'état original
        noisy_state = state.copy()
        
        # Bruit sur la position [m]
        position_noise = np.random.normal(0, self.params.position_noise_std, 3)
        noisy_state.position += position_noise
        
        # Bruit sur la vitesse [m/s]
        velocity_noise = np.random.normal(0, self.params.velocity_noise_std, 3)
        noisy_state.velocity += velocity_noise
        
        # Bruit sur les angles [rad]
        angle_noise = np.random.normal(0, self.params.angle_noise_std, 3)
        noisy_state.angles += angle_noise
        
        # Bruit sur les taux de rotation [rad/s]
        angular_rate_noise = np.random.normal(0, self.params.angular_rate_noise_std, 3)
        noisy_state.angular_rates += angular_rate_noise
        
        return noisy_state
    
    def get_state(self) -> DroneStateReturn:
        """
        Retourne l'état RÉEL du drone (sans bruit ni latence)
        
        Returns:
            DroneStateReturn: État réel du drone
        """
        return DroneStateReturn(
            position=Position3D.from_array(self.state.position),           # [m] - Position [x, y, z]
            velocity=Velocity3D.from_array(self.state.velocity),           # [m/s] - Vitesse [vx, vy, vz]
            angles=Angles3D.from_array(self.state.angles),                 # [rad] - Angles [roll, pitch, yaw]
            angular_rates=AngularRates3D.from_array(self.state.angular_rates) # [rad/s] - Taux de rotation [p, q, r]
        )
    
    def get_perceived_state(self) -> DroneStateReturn:
        """
        Retourne l'état PERÇU par l'extérieur (avec bruit et latence de mesure)
        
        Returns:
            DroneStateReturn: État perçu avec bruit et latence
        """
        # RÉCUPÉRER LA MESURE LA PLUS RÉCENTE DISPONIBLE
        current_measurement_time = self._current_time - self.params.measurement_latency
        
        # Chercher la mesure la plus proche dans le temps
        best_measurement = None
        best_time_diff = float('inf')
        
        for measurement_time, measurement_state in self._measurement_buffer:
            time_diff = abs(measurement_time - current_measurement_time)
            if time_diff < best_time_diff:
                best_time_diff = time_diff
                best_measurement = measurement_state
        
        # Si aucune mesure disponible, utiliser l'état actuel
        if best_measurement is None:
            best_measurement = self.state
        
        # AJOUTER DU BRUIT GAUSSIEN RÉALISTE
        noisy_state = self._add_measurement_noise(best_measurement)
        
        # APPLIQUER L'OFFSET DES CAPTEURS AUX ANGLES
        angles_with_offset = noisy_state.angles + self.params.angle_offset
        
        # RETOURNER L'ÉTAT PERÇU (même structure que get_state)
        return DroneStateReturn(
            position=Position3D.from_array(noisy_state.position),                 # [m] - Position perçue avec bruit
            velocity=Velocity3D.from_array(noisy_state.velocity),                 # [m/s] - Vitesse perçue avec bruit
            angles=Angles3D.from_array(angles_with_offset),                       # [rad] - Angles perçus avec bruit + offset
            angular_rates=AngularRates3D.from_array(noisy_state.angular_rates)   # [rad/s] - Taux perçus avec bruit
        )
    
    def set_state(self, 
                  position: Optional[List[float]] = None,
                  velocity: Optional[List[float]] = None,
                  angles: Optional[List[float]] = None,
                  angular_rates: Optional[List[float]] = None) -> None:
        """
        Définit l'état du drone
        
        Args:
            position: Position [x, y, z] en [m]
            velocity: Vitesse [vx, vy, vz] en [m/s]
            angles: Angles [roll, pitch, yaw] en [rad]
            angular_rates: Taux de rotation [p, q, r] en [rad/s]
        """
        if position is not None:
            self.state.position = np.asarray(position, dtype=np.float64)
        if velocity is not None:
            self.state.velocity = np.asarray(velocity, dtype=np.float64)
        if angles is not None:
            self.state.angles = np.asarray(angles, dtype=np.float64)
        if angular_rates is not None:
            self.state.angular_rates = np.asarray(angular_rates, dtype=np.float64)
    
    def get_parameters(self) -> DroneParameters:
        """
        Retourne les paramètres actuels du drone
        
        Returns:
            DroneParameters: Paramètres du drone
        """
        return self.params
    
    def update_parameters(self, new_params: DroneParameters) -> None:
        """
        Met à jour les paramètres du drone
        
        Args:
            new_params: Nouveaux paramètres
        """
        self.params = new_params
        self._inertia_vector = np.array([
            self.params.inertia_roll,
            self.params.inertia_pitch,
            self.params.inertia_yaw
        ], dtype=np.float64)
    
    def set_angle_offset(self, roll_offset: float = 0.0, pitch_offset: float = 0.0, yaw_offset: float = 0.0) -> None:
        """
        Définit l'offset des capteurs d'angles (simulation d'incertitude de position initiale)
        
        Args:
            roll_offset: Offset du roll en [rad]
            pitch_offset: Offset du pitch en [rad]
            yaw_offset: Offset du yaw en [rad]
        """
        self.params.angle_offset = np.array([roll_offset, pitch_offset, yaw_offset], dtype=np.float64)
    
    def set_measurement_parameters(self, 
                                  position_noise_std: float = 0.0,
                                  velocity_noise_std: float = 0.0,
                                  angle_noise_std: float = 0.0,
                                  angular_rate_noise_std: float = 0.0,
                                  measurement_latency: float = 0.0) -> None:
        """
        Configure les paramètres de mesure (bruit et latence)
        
        Args:
            position_noise_std: Écart-type du bruit de position [m]
            velocity_noise_std: Écart-type du bruit de vitesse [m/s]
            angle_noise_std: Écart-type du bruit d'angle [rad]
            angular_rate_noise_std: Écart-type du bruit de taux de rotation [rad/s]
            measurement_latency: Latence de mesure [s]
        """
        self.params.position_noise_std = position_noise_std
        self.params.velocity_noise_std = velocity_noise_std
        self.params.angle_noise_std = angle_noise_std
        self.params.angular_rate_noise_std = angular_rate_noise_std
        self.params.measurement_latency = measurement_latency
    
    def get_angle_offset(self) -> NDArray[np.float64]:
        """
        Retourne l'offset actuel des capteurs d'angles
        
        Returns:
            NDArray[np.float64]: Offset [roll, pitch, yaw] en [rad]
        """
        return self.params.angle_offset.copy()
    
    def get_measurement_time(self) -> float:
        """
        Retourne le temps de la dernière mesure
        
        Returns:
            float: Temps de la mesure en [s]
        """
        current_measurement_time = self._current_time - self.params.measurement_latency
        return current_measurement_time
    
    def get_noise_levels(self) -> Dict[str, float]:
        """
        Retourne les niveaux de bruit actuels
        
        Returns:
            Dict[str, float]: Niveaux de bruit appliqués
        """
        return {
            'position_std': self.params.position_noise_std,
            'velocity_std': self.params.velocity_noise_std,
            'angle_std': self.params.angle_noise_std,
            'angular_rate_std': self.params.angular_rate_noise_std
        }
    
    @property
    def position(self) -> NDArray[np.float64]:
        """Position actuelle [m]"""
        return self.state.position
    
    @position.setter
    def position(self, value: NDArray[np.float64]) -> None:
        """Définit la position [m]"""
        self.state.position = np.asarray(value, dtype=np.float64)
    
    @property
    def velocity(self) -> NDArray[np.float64]:
        """Vitesse actuelle [m/s]"""
        return self.state.velocity
    
    @velocity.setter
    def velocity(self, value: NDArray[np.float64]) -> None:
        """Définit la vitesse [m/s]"""
        self.state.velocity = np.asarray(value, dtype=np.float64)
    
    @property
    def angles(self) -> NDArray[np.float64]:
        """Angles actuels [rad]"""
        return self.state.angles
    
    @property
    def mass(self) -> float:
        """Masse du drone [kg]"""
        return self.params.mass
    
    @property
    def g(self) -> float:
        """Accélération gravitationnelle [m/s²]"""
        return self.params.gravity
    
    @property
    def command_latency(self) -> float:
        """Latence de commande actuelle [s]"""
        return self.params.command_latency
    
    @property
    def current_time(self) -> float:
        """Temps de simulation actuel [s]"""
        return self._current_time
    
    @property
    def pending_commands(self) -> int:
        """Nombre de commandes en attente dans le buffer"""
        return len(self._command_buffer)
    
    @property
    def pending_measurements(self) -> int:
        """Nombre de mesures en attente dans le buffer"""
        return len(self._measurement_buffer)
    
    @property
    def measurement_latency(self) -> float:
        """Latence de mesure actuelle [s]"""
        return self.params.measurement_latency
    
    @property
    def dt(self) -> float:
        """Pas de temps de simulation [s]"""
        return self.params.dt
    
    @property
    def angular_rates(self) -> NDArray[np.float64]:
        """Taux de rotation actuels [rad/s]"""
        return self.state.angular_rates
    
    def _rotation_matrix(self) -> NDArray[np.float64]:
        """
        Alias pour maintenir la compatibilité avec les tests
        """
        return self._compute_rotation_matrix()
