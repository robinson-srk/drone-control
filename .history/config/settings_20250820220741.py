"""
Configuration centralisée du système de drone
"""

# Configuration de la simulation
SIMULATION_CONFIG = {
    'default_dt': 0.01,                    # [s] - Pas de temps par défaut
    'default_mass': 1.0,                   # [kg] - Masse par défaut
    'max_thrust': 20.0,                    # [N] - Poussée maximale
    'max_torque': 2.0,                     # [N⋅m] - Couple maximal
    'gravity': 9.81,                       # [m/s²] - Accélération gravitationnelle
}

# Configuration des contrôleurs
CONTROLLER_CONFIG = {
    'position_kp': 0.6,                    # Gain proportionnel position
    'position_ki': 0.03,                   # Gain intégral position
    'position_kd': 1.0,                    # Gain dérivé position
    'velocity_kp': 0.6,                    # Gain proportionnel vitesse
    'velocity_kd': 0.7,                    # Gain dérivé vitesse
    'attitude_kp': 2.5,                    # Gain proportionnel attitude
    'attitude_kd': 0.9,                    # Gain dérivé attitude
    'yaw_kp': 1.8,                         # Gain proportionnel yaw
    'yaw_kd': 0.7,                         # Gain dérivé yaw
}

# Configuration des interfaces
INTERFACE_CONFIG = {
    'default_baud_rate': 115200,           # Vitesse série par défaut
    'default_sbus_frequency': 66.0,        # [Hz] - Fréquence SBUS par défaut
    'default_timeout': 1.0,                # [s] - Timeout par défaut
    'sbus_min': 172,                       # Valeur minimale SBUS
    'sbus_max': 1811,                      # Valeur maximale SBUS
    'sbus_neutral': 992,                   # Valeur neutre SBUS
}

# Configuration de l'orchestrateur
ORCHESTRATOR_CONFIG = {
    'default_control_frequency': 100.0,    # [Hz] - Fréquence de contrôle par défaut
    'default_target_height': 1.0,          # [m] - Hauteur cible par défaut
    'max_roll_angle': 0.785,               # [rad] - ±45° - Angle de roll max
    'max_pitch_angle': 0.785,              # [rad] - ±45° - Angle de pitch max
    'max_yaw_rate': 1.57,                  # [rad/s] - ±90°/s - Taux de rotation yaw max
}

# Configuration des tests
TEST_CONFIG = {
    'waypoint_duration': 60.0,             # [s] - Durée par waypoint
    'simulation_time': 120.0,              # [s] - Temps de simulation total
    'position_tolerance': 0.1,             # [m] - Tolérance de position
    'velocity_tolerance': 0.05,            # [m/s] - Tolérance de vitesse
    'angle_tolerance': 0.01,               # [rad] - Tolérance d'angle
}

# Configuration des capteurs
SENSOR_CONFIG = {
    'measurement_latency': 0.010,          # [s] - Latence de mesure (10ms)
    'position_noise_std': 0.01,            # [m] - Bruit position (1cm)
    'velocity_noise_std': 0.05,            # [m/s] - Bruit vitesse (5cm/s)
    'angle_noise_std': 0.002,              # [rad] - Bruit angle (~0.1°)
    'angular_rate_noise_std': 0.01,        # [rad/s] - Bruit taux rotation (~0.6°/s)
}

# Configuration des commandes
COMMAND_CONFIG = {
    'command_latency': 0.010,              # [s] - Latence de commande (10ms)
    'throttle_scale': 20.0,                # [N] - Échelle de poussée
    'torque_scale': 2.0,                   # [N⋅m] - Échelle de couple
}
