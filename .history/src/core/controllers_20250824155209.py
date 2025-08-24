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


class DroneControllerRobust(DroneController):
    """
    Contrôleur robuste qui peut estimer et compenser les offsets de capteurs
    """
    
    def __init__(self, mass=1.0, enable_offset_estimation=True):
        """
        Initialise le contrôleur robuste
        
        Args:
            mass: Masse du drone en kg
            enable_offset_estimation: Active l'estimation d'offset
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
        
        # Contrôleurs adaptatifs avec gains plus robustes
        self._setup_robust_controllers()
    
    def _setup_robust_controllers(self):
        """Configure les contrôleurs avec des gains plus robustes"""
        # Contrôleurs de position plus robustes (gains réduits pour la stabilité)
        self.pos_x_controller.kp *= 0.8
        self.pos_y_controller.kp *= 0.8
        self.pos_z_controller.kp *= 0.9
        
        # Contrôleurs d'attitude plus robustes
        self.roll_controller.kp *= 1.2
        self.pitch_controller.kp *= 1.2
        self.yaw_controller.kp *= 1.1
    
    def reset(self):
        """Remet à zéro tous les contrôleurs et l'estimation d'offset"""
        super().reset()
        self.estimated_angle_offset = np.zeros(3)
        self.offset_history.clear()
    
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
    
    def compute_control(self, current_state, target_position, target_yaw=0.0, dt=0.01):
        """
        Calcule les commandes de contrôle avec compensation d'offset SIMPLE
        
        Args:
            current_state: État actuel du drone (avec offset)
            target_position: Position cible [x, y, z]
            target_yaw: Yaw cible en radians
            dt: Pas de temps
            
        Returns:
            tuple: (thrust, torques) où torques = [τx, τy, τz]
        """
        # Extraire les données de l'état
        pos = current_state['position']
        vel = current_state['velocity']
        perceived_angles = current_state['angles']
        
        # COMPENSATION SIMPLE : ajuster les angles perçus pour obtenir les angles réels
        # Puis utiliser ces angles réels pour le contrôle
        real_angles = perceived_angles - self.estimated_angle_offset
        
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
        
        # Angles désirés (limités pour la stabilité)
        roll_desired = np.clip(acc_y_desired / self.g, -0.25, 0.25)
        pitch_desired = np.clip(-acc_x_desired / self.g, -0.25, 0.25)
        
        # COMPENSATION DES ERREURS D'ATTITUDE
        # Utiliser les angles RÉELS (compensés) pour calculer les erreurs
        roll_error = roll_desired - real_angles[0]
        pitch_error = pitch_desired - real_angles[1]
        yaw_error = target_yaw - real_angles[2]
        
        # Normaliser l'erreur de yaw entre -π et π
        yaw_error = np.arctan2(np.sin(yaw_error), np.cos(yaw_error))
        
        # Couples désirés
        torque_x = self.roll_controller.update(roll_error, dt)
        torque_y = self.pitch_controller.update(pitch_error, dt)
        torque_z = self.yaw_controller.update(yaw_error, dt)
        
        return thrust, np.array([torque_x, torque_y, torque_z])
    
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


class DroneControllerAdaptive(DroneControllerRobust):
    """
    Contrôleur adaptatif qui s'adapte automatiquement à la dynamique modifiée par l'offset
    """
    
    def __init__(self, mass=1.0, enable_offset_estimation=True):
        """
        Initialise le contrôleur adaptatif
        
        Args:
            mass: Masse du drone en kg
            enable_offset_estimation: Active l'estimation d'offset
        """
        super().__init__(mass, enable_offset_estimation)
        
        # Paramètres d'adaptation
        self.adaptation_gain = 0.1
        self.performance_history = []
        self.max_history = 50
        
        # Gains adaptatifs
        self.adaptive_gains = {
            'position_kp': 1.0,
            'position_ki': 1.0,
            'position_kd': 1.0,
            'attitude_kp': 1.0,
            'attitude_kd': 1.0
        }
        
        # État de performance
        self.last_error = float('inf')
        self.adaptation_active = True
    
    def _adapt_gains(self, current_error, dt):
        """
        Adapte les gains en fonction de la performance
        
        Args:
            current_error: Erreur actuelle de position
            dt: Pas de temps
        """
        if not self.adaptation_active or dt <= 0:
            return
        
        # Stocker l'historique de performance
        self.performance_history.append(current_error)
        if len(self.performance_history) > self.max_history:
            self.performance_history.pop(0)
        
        # Calculer la tendance de performance
        if len(self.performance_history) > 10:
            recent_errors = self.performance_history[-10:]
            trend = np.mean(np.diff(recent_errors))
            
            # Si l'erreur augmente, réduire les gains pour plus de stabilité
            if trend > 0.01:  # Erreur qui augmente
                self.adaptive_gains['position_kp'] *= 0.95
                self.adaptive_gains['position_ki'] *= 0.95
                self.adaptive_gains['attitude_kp'] *= 0.95
            
            # Si l'erreur diminue, augmenter légèrement les gains
            elif trend < -0.01:  # Erreur qui diminue
                self.adaptive_gains['position_kp'] *= 1.02
                self.adaptive_gains['position_ki'] *= 1.02
                self.adaptive_gains['attitude_kp'] *= 1.02
            
            # Limiter les gains dans des bornes raisonnables
            for key in self.adaptive_gains:
                self.adaptive_gains[key] = np.clip(self.adaptive_gains[key], 0.1, 3.0)
    
    def compute_control(self, current_state, target_position, target_yaw=0.0, dt=0.01):
        """
        Calcule les commandes de contrôle avec adaptation automatique
        
        Args:
            current_state: État actuel du drone
            target_position: Position cible [x, y, z]
            target_yaw: Yaw cible en radians
            dt: Pas de temps
            
        Returns:
            tuple: (thrust, torques) où torques = [τx, τy, τz]
        """
        # Extraire les données de l'état
        pos = current_state['position']
        vel = current_state['velocity']
        perceived_angles = current_state['angles']
        
        # Calculer l'erreur actuelle pour l'adaptation
        current_error = np.linalg.norm(target_position - pos)
        
        # Adapter les gains
        self._adapt_gains(current_error, dt)
        
        # COMPENSATION AVANCÉE : utiliser une approche hybride
        # 1. Compenser l'offset dans les angles
        real_angles = perceived_angles - self.estimated_angle_offset
        
        # 2. Ajuster la cible en fonction de l'effet de l'offset sur la dynamique
        offset_compensation = self._calculate_dynamic_compensation(real_angles, self.estimated_angle_offset)
        adjusted_target = target_position - offset_compensation
        
        # Erreurs de position (utiliser la cible ajustée)
        pos_error = adjusted_target - pos
        
        # Boucle de position avec gains adaptatifs
        vel_x_desired = self.pos_x_controller.update(pos_error[0], dt) * self.adaptive_gains['position_kp']
        vel_y_desired = self.pos_y_controller.update(pos_error[1], dt) * self.adaptive_gains['position_kp']
        vel_z_desired = self.pos_z_controller.update(pos_error[2], dt) * self.adaptive_gains['position_kp']
        
        # Erreurs de vitesse
        vel_error = np.array([vel_x_desired, vel_y_desired, vel_z_desired]) - vel
        
        # Boucle de vitesse
        acc_x_desired = self.vel_x_controller.update(vel_error[0], dt)
        acc_y_desired = self.vel_y_controller.update(vel_error[1], dt)
        acc_z_desired = self.vel_z_controller.update(vel_error[2], dt)
        
        # Conversion accélération → angles et poussée
        thrust = self.mass * (self.g + acc_z_desired)
        thrust = np.clip(thrust, 0.1 * self.mass * self.g, 2.0 * self.mass * self.g)
        
        # Angles désirés (limités pour la stabilité)
        roll_desired = np.clip(acc_y_desired / self.g, -0.25, 0.25)
        pitch_desired = np.clip(-acc_x_desired / self.g, -0.25, 0.25)
        
        # Erreurs d'attitude avec gains adaptatifs
        roll_error = (roll_desired - real_angles[0]) * self.adaptive_gains['attitude_kp']
        pitch_error = (pitch_desired - real_angles[1]) * self.adaptive_gains['attitude_kp']
        yaw_error = target_yaw - real_angles[2]
        
        # Normaliser l'erreur de yaw
        yaw_error = np.arctan2(np.sin(yaw_error), np.cos(yaw_error))
        
        # Couples désirés
        torque_x = self.roll_controller.update(roll_error, dt)
        torque_y = self.pitch_controller.update(pitch_error, dt)
        torque_z = self.yaw_controller.update(yaw_error, dt)
        
        return thrust, np.array([torque_x, torque_y, torque_z])
    
    def _calculate_dynamic_compensation(self, real_angles, estimated_offset):
        """
        Calcule la compensation dynamique basée sur l'effet de l'offset
        
        Args:
            real_angles: Angles réels (compensés)
            estimated_offset: Offset estimé
            
        Returns:
            NDArray[np.float64]: Compensation dynamique [x, y, z]
        """
        # L'effet de l'offset sur la dynamique dépend de l'angle de pitch
        # Un offset de pitch positif crée une accélération horizontale non désirée
        
        # Calculer l'effet de l'offset sur l'accélération horizontale
        pitch_offset = estimated_offset[1]
        
        # L'effet sur X (avance) est proportionnel à l'offset de pitch
        # car un pitch positif fait avancer le drone
        x_compensation = pitch_offset * 2.0  # Facteur d'échelle
        
        # L'effet sur Y (dérapage) est proportionnel à l'offset de roll
        roll_offset = estimated_offset[0]
        y_compensation = roll_offset * 2.0  # Facteur d'échelle
        
        # Pas d'effet sur Z pour les petits angles
        z_compensation = 0.0
        
        return np.array([x_compensation, y_compensation, z_compensation])
    
    def get_controller_info(self):
        """Retourne les informations sur l'état du contrôleur adaptatif"""
        base_info = super().get_controller_info()
        base_info.update({
            'adaptive_gains': self.adaptive_gains.copy(),
            'performance_history_length': len(self.performance_history),
            'adaptation_active': self.adaptation_active
        })
        return base_info
    
    def reset(self):
        """Remet à zéro le contrôleur adaptatif"""
        super().reset()
        self.performance_history.clear()
        self.adaptive_gains = {key: 1.0 for key in self.adaptive_gains}
        self.last_error = float('inf')
