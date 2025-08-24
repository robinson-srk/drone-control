#!/usr/bin/env python3
"""
Contrôleurs PID pour le drone
"""

import numpy as np
from src.core.controllers import DroneController
from src.utils.filters import (
    FilterParameters, 
    AdaptiveLowPassFilter, 
    MultiDimensionalFilter
)


class DroneControllerRobust(DroneController):
    """
    Contrôleur robuste qui peut estimer et compenser les offsets de capteurs
    et filtrer automatiquement les mesures bruitées
    """
    
    def __init__(self, mass=1.0, enable_offset_estimation=True, enable_filtering=True):
        """
        Initialise le contrôleur robuste
        
        Args:
            mass: Masse du drone en kg
            enable_offset_estimation: Active l'estimation d'offset
            enable_filtering: Active le filtrage adaptatif des mesures
        """
        super().__init__(mass)
        
        # Paramètres d'estimation d'offset
        self.enable_offset_estimation = enable_offset_estimation
        self.estimated_angle_offset = np.zeros(3)  # [roll, pitch, yaw]
        self.offset_estimation_gain = 0.01  # Gain d'apprentissage de l'offset
        
        # Filtres pour l'estimation d'offset
        self.offset_filter_alpha = 0.95  # Filtre passe-bas
        self.offset_history = []
        self.max_offset_history = 100
        
        # Filtres adaptatifs pour les mesures bruitées
        self.enable_filtering = enable_filtering
        if self.enable_filtering:
            self._setup_adaptive_filters()
        
        # Contrôleurs adaptatifs avec gains plus robustes
        self._setup_robust_controllers()
    
    def _setup_adaptive_filters(self):
        """Configure les filtres adaptatifs pour chaque type de mesure"""
        # Paramètres des filtres plus robustes pour le bruit
        filter_params = FilterParameters(
            initial_noise_estimate=0.2,      # Estimation initiale plus élevée
            adaptive_gain=0.05,              # Adaptation plus lente pour la stabilité
            min_filter_gain=0.05,            # Filtre plus lourd (plus robuste)
            max_filter_gain=0.8               # Limite supérieure plus basse
        )
        
        # Filtres pour chaque type de mesure
        self.position_filter = MultiDimensionalFilter(
            AdaptiveLowPassFilter, filter_params, 3
        )
        self.velocity_filter = MultiDimensionalFilter(
            AdaptiveLowPassFilter, filter_params, 3
        )
        self.angle_filter = MultiDimensionalFilter(
            AdaptiveLowPassFilter, filter_params, 3
        )
        self.angular_rate_filter = MultiDimensionalFilter(
            AdaptiveLowPassFilter, filter_params, 3
        )
    
    def _setup_robust_controllers(self):
        """Configure les contrôleurs avec des gains plus robustes"""
        # Contrôleurs de position plus robustes (gains réduits pour la stabilité)
        self.pos_x_controller.kp *= 0.6  # Plus conservateur
        self.pos_y_controller.kp *= 0.6  # Plus conservateur
        self.pos_z_controller.kp *= 0.7  # Plus conservateur
        
        # Contrôleurs d'attitude plus robustes
        self.roll_controller.kp *= 1.0   # Gain normal
        self.pitch_controller.kp *= 1.0  # Gain normal
        self.yaw_controller.kp *= 1.0    # Gain normal
    
    def reset(self):
        """Remet à zéro tous les contrôleurs et l'estimation d'offset"""
        super().reset()
        self.estimated_angle_offset = np.zeros(3)
        self.offset_history.clear()
        
        # Remettre à zéro les filtres si activés
        if self.enable_filtering:
            self.position_filter.reset()
            self.velocity_filter.reset()
            self.angle_filter.reset()
            self.angular_rate_filter.reset()
    
    def estimate_angle_offset(self, perceived_angles, real_angles, dt):
        """
        Estime l'offset des capteurs d'angles
        
        Args:
            perceived_angles: Angles perçus par les capteurs
            real_angles: Angles réels (si disponibles)
            dt: Pas de temps
        """
        if not self.enable_offset_estimation:
            return
        
        # Si on a accès aux angles réels, calculer l'offset directement
        if real_angles is not None:
            current_offset = perceived_angles - real_angles
        else:
            # Sinon, estimer l'offset basé sur la stabilité du système
            # Cette méthode est moins précise mais peut aider
            current_offset = np.zeros(3)
            
            # Si le drone est stable (vitesse faible), l'offset peut être estimé
            # à partir de la différence entre l'angle désiré et l'angle perçu
            if len(self.offset_history) > 10:
                # Utiliser la moyenne des offsets récents
                recent_offsets = np.array(self.offset_history[-10:])
                current_offset = np.mean(recent_offsets, axis=0)
        
        # Filtrage passe-bas pour éviter les oscillations
        self.estimated_angle_offset = (
            self.offset_filter_alpha * self.estimated_angle_offset +
            (1 - self.offset_filter_alpha) * current_offset
        )
        
        # Stocker l'historique
        self.offset_history.append(self.estimated_angle_offset.copy())
        if len(self.offset_history) > self.max_offset_history:
            self.offset_history.pop(0)
    
    def _filter_measurements(self, state, dt):
        """
        Filtre les mesures bruitées avec les filtres adaptatifs
        
        Args:
            state: État brut du drone
            dt: Pas de temps
            
        Returns:
            dict: État filtré
        """
        if not self.enable_filtering:
            return state
        
        # Filtrer chaque type de mesure
        filtered_position = self.position_filter.filter_measurement(
            state['position'], dt
        )
        filtered_velocity = self.velocity_filter.filter_measurement(
            state['velocity'], dt
        )
        filtered_angles = self.angle_filter.filter_measurement(
            state['angles'], dt
        )
        filtered_angular_rates = self.angular_rate_filter.filter_measurement(
            state['angular_rates'], dt
        )
        
        # Retourner l'état filtré
        filtered_state = state.copy()
        filtered_state['position'] = filtered_position
        filtered_state['velocity'] = filtered_velocity
        filtered_state['angles'] = filtered_angles
        filtered_state['angular_rates'] = filtered_angular_rates
        
        # Recalculer la matrice de rotation avec les angles filtrés
        if 'rotation_matrix' in state:
            from src.core.drone_model import DroneModel
            drone_temp = DroneModel()
            filtered_state['rotation_matrix'] = drone_temp._compute_rotation_matrix_from_angles(filtered_angles)
        
        return filtered_state
    
    def get_noise_estimates(self):
        """
        Retourne les estimations de bruit pour chaque type de mesure
        
        Returns:
            dict: Estimations de bruit par type de mesure
        """
        if not self.enable_filtering:
            return {}
        
        return {
            'position': self.position_filter.get_noise_levels(),
            'velocity': self.velocity_filter.get_noise_levels(),
            'angles': self.angle_filter.get_noise_levels(),
            'angular_rates': self.angular_rate_filter.get_noise_levels()
        }
    
    def compute_control(self, current_state, target_position, target_yaw=0.0, dt=0.01):
        """
        Calcule les commandes de contrôle avec compensation d'offset et filtrage adaptatif
        
        Args:
            current_state: État actuel du drone
            target_position: Position cible [x, y, z]
            target_yaw: Yaw cible (optionnel)
            dt: Pas de temps
            
        Returns:
            tuple: (thrust, torques)
        """
        # Filtrer les mesures bruitées si le filtrage est activé
        if self.enable_filtering:
            filtered_state = self._filter_measurements(current_state, dt)
        else:
            filtered_state = current_state
        
        # Appliquer la compensation d'offset aux angles filtrés
        if self.enable_offset_estimation:
            compensated_angles = filtered_state['angles'] - self.estimated_angle_offset
            filtered_state['angles'] = compensated_angles
        
        # Utiliser la méthode parent avec l'état filtré et compensé
        return super().compute_control(filtered_state, target_position, target_yaw, dt)
    
    def _calculate_offset_effect(self, perceived_angles, estimated_offset):
        """
        Calcule l'effet de l'offset sur la position du drone
        
        Args:
            perceived_angles: Angles perçus par les capteurs
            estimated_offset: Offset estimé des capteurs
            
        Returns:
            NDArray[np.float64]: Effet de l'offset sur la position [x, y, z]
        """
        # L'effet de l'offset dépend de l'angle de pitch
        # Un offset de pitch positif fait que le drone avance plus que prévu
        
        # Calculer l'angle de pitch compensé
        compensated_pitch = perceived_angles[1] - estimated_offset[1]
        
        # L'effet sur X (avance) dépend du pitch compensé
        # Si le pitch compensé est positif, le drone avance plus
        pitch_effect_x = compensated_pitch * 0.5  # Facteur d'échelle
        
        # L'effet sur Y (dérapage) dépend du roll compensé
        compensated_roll = perceived_angles[0] - estimated_offset[0]
        roll_effect_y = compensated_roll * 0.5  # Facteur d'échelle
        
        # L'effet sur Z (altitude) est minimal pour les petits angles
        z_effect = 0.0
        
        return np.array([pitch_effect_x, roll_effect_y, z_effect])
    
    def get_controller_info(self):
        """Retourne les informations sur l'état des contrôleurs et l'estimation d'offset"""
        base_info = super().get_controller_info()
        base_info.update({
            'estimated_angle_offset_deg': np.degrees(self.estimated_angle_offset),
            'offset_estimation_enabled': self.enable_offset_estimation,
            'offset_history_length': len(self.offset_history)
        })
        return base_info
    
    def set_estimated_offset(self, roll_offset=0.0, pitch_offset=0.0, yaw_offset=0.0):
        """
        Définit manuellement l'offset estimé
        
        Args:
            roll_offset: Offset du roll en radians
            pitch_offset: Offset du pitch en radians
            yaw_offset: Offset du yaw en radians
        """
        self.estimated_angle_offset = np.array([roll_offset, pitch_offset, yaw_offset])
        print(f"Offset estimé défini: roll={np.degrees(roll_offset):.2f}°, "
              f"pitch={np.degrees(pitch_offset):.2f}°, yaw={np.degrees(yaw_offset):.2f}°")
    
    def get_estimated_offset(self):
        """Retourne l'offset estimé actuel"""
        return self.estimated_angle_offset.copy()
