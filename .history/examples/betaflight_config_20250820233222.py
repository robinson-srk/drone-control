#!/usr/bin/env python3
"""
Configuration pour l'interface Betaflight
Contient tous les paramètres et mappings des channels
"""

# Configuration de communication
SERIAL_CONFIG = {
    'default_port': 'COM3',
    'baud_rate': 115200,
    'timeout': 1.0,
    'write_timeout': 1.0
}

# Configuration SBUS
SBUS_CONFIG = {
    'frequency': 66.0,  # Hz - Fréquence d'envoi SBUS
    'min_value': 172,   # Valeur minimale SBUS
    'max_value': 1811,  # Valeur maximale SBUS
    'neutral': 992,     # Valeur neutre SBUS
    'period': 1.0 / 66.0  # Période en secondes
}

# Mapping des channels
CHANNEL_MAPPING = {
    'roll': 0,      # Canal 1 - Roll (Aileron)
    'pitch': 1,     # Canal 2 - Pitch (Élévateur)
    'throttle': 2,  # Canal 3 - Throttle (Gaz)
    'yaw': 3,       # Canal 4 - Yaw (Direction)
    'arm': 4,       # Canal 5 - Armement
    'aux1': 5,      # Canal 6 - Auxiliaire 1
    'aux2': 6,      # Canal 7 - Auxiliaire 2
    'aux3': 7,      # Canal 8 - Auxiliaire 3
    'aux4': 8,      # Canal 9 - Auxiliaire 4
    'aux5': 9,      # Canal 10 - Auxiliaire 5
    'aux6': 10,     # Canal 11 - Auxiliaire 6
    'aux7': 11,     # Canal 12 - Auxiliaire 7
    'aux8': 12,     # Canal 13 - Auxiliaire 8
    'aux9': 13,     # Canal 14 - Auxiliaire 9
    'aux10': 14,    # Canal 15 - Auxiliaire 10
    'aux11': 15     # Canal 16 - Auxiliaire 11
}

# Limites des commandes
COMMAND_LIMITS = {
    'roll': {
        'min': -0.785,   # -45° en radians
        'max': 0.785,    # +45° en radians
        'description': 'Roll en radians (±45°)'
    },
    'pitch': {
        'min': -0.785,   # -45° en radians
        'max': 0.785,    # +45° en radians
        'description': 'Pitch en radians (±45°)'
    },
    'yaw': {
        'min': -1.571,   # -90°/s en radians
        'max': 1.571,    # +90°/s en radians
        'description': 'Yaw en rad/s (±90°/s)'
    },
    'throttle': {
        'min': 0.0,      # 0%
        'max': 1.0,      # 100%
        'description': 'Throttle normalisé (0.0 à 1.0)'
    },
    'arm': {
        'min': False,    # Désarmé
        'max': True,     # Armé
        'description': 'État d\'armement (bool)'
    }
}

# Valeurs de sécurité
SAFETY_VALUES = {
    'roll': 0.0,         # Neutre
    'pitch': 0.0,        # Neutre
    'yaw': 0.0,          # Neutre
    'throttle': 0.0,     # 0%
    'arm': False         # Désarmé
}

# Configuration des tests
TEST_CONFIG = {
    'simulation_duration': 15,  # Secondes
    'update_frequency': 10,     # Hz
    'display_interval': 1,      # Secondes entre affichages
    'safety_delay': 0.1         # Délai avant commandes de sécurité
}

# Configuration des logs
LOGGING_CONFIG = {
    'level': 'INFO',
    'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    'file': 'betaflight_interface.log'
}

# Configuration des rapports
REPORT_CONFIG = {
    'output_dir': 'reports',
    'filename_format': 'betaflight_test_{timestamp}.json',
    'include_sbus_values': True,
    'include_timing': True,
    'include_errors': True
}

# Valeurs de test prédéfinies
TEST_VALUES = {
    'roll_tests': [
        ('neutre', 0.0, 'Roll neutre'),
        ('positif_15', 0.262, 'Roll +15°'),
        ('positif_30', 0.524, 'Roll +30°'),
        ('positif_45', 0.785, 'Roll +45°'),
        ('negatif_15', -0.262, 'Roll -15°'),
        ('negatif_30', -0.524, 'Roll -30°'),
        ('negatif_45', -0.785, 'Roll -45°')
    ],
    'pitch_tests': [
        ('neutre', 0.0, 'Pitch neutre'),
        ('positif_15', 0.262, 'Pitch +15°'),
        ('positif_30', 0.524, 'Pitch +30°'),
        ('positif_45', 0.785, 'Pitch +45°'),
        ('negatif_15', -0.262, 'Pitch -15°'),
        ('negatif_30', -0.524, 'Pitch -30°'),
        ('negatif_45', -0.785, 'Pitch -45°')
    ],
    'throttle_tests': [
        ('min', 0.0, 'Throttle 0%'),
        ('quart', 0.25, 'Throttle 25%'),
        ('moitie', 0.5, 'Throttle 50%'),
        ('trois_quarts', 0.75, 'Throttle 75%'),
        ('max', 1.0, 'Throttle 100%')
    ],
    'yaw_tests': [
        ('neutre', 0.0, 'Yaw neutre'),
        ('positif_30', 0.524, 'Yaw +30°/s'),
        ('positif_60', 1.047, 'Yaw +60°/s'),
        ('positif_90', 1.571, 'Yaw +90°/s'),
        ('negatif_30', -0.524, 'Yaw -30°/s'),
        ('negatif_60', -1.047, 'Yaw -60°/s'),
        ('negatif_90', -1.571, 'Yaw -90°/s')
    ]
}

# Configuration des mouvements automatisés
AUTOMATED_MOVEMENTS = {
    'hover': {
        'roll': 0.0,
        'pitch': 0.0,
        'yaw': 0.0,
        'throttle': 0.3,
        'arm': True,
        'description': 'Vol stationnaire'
    },
    'forward_flight': {
        'roll': 0.0,
        'pitch': 0.1,
        'yaw': 0.0,
        'throttle': 0.5,
        'arm': True,
        'description': 'Vol en avant'
    },
    'banked_turn': {
        'roll': 0.2,
        'pitch': 0.0,
        'yaw': 0.3,
        'throttle': 0.4,
        'arm': True,
        'description': 'Virage incliné'
    },
    'landing': {
        'roll': 0.0,
        'pitch': 0.0,
        'yaw': 0.0,
        'throttle': 0.1,
        'arm': False,
        'description': 'Atterrissage'
    }
}

# Configuration des erreurs et timeouts
ERROR_CONFIG = {
    'max_retries': 3,
    'retry_delay': 0.1,
    'connection_timeout': 5.0,
    'command_timeout': 1.0,
    'failsafe_timeout': 0.5
}

# Configuration des canaux auxiliaires
AUX_CHANNEL_CONFIG = {
    'aux1': {
        'name': 'Mode de vol',
        'values': {
            0.0: 'Acro',
            0.25: 'Angle',
            0.5: 'Horizon',
            0.75: 'GPS Hold',
            1.0: 'RTH'
        }
    },
    'aux2': {
        'name': 'Caméra',
        'values': {
            0.0: 'Off',
            1.0: 'On'
        }
    },
    'aux3': {
        'name': 'Beeper',
        'values': {
            0.0: 'Off',
            1.0: 'On'
        }
    }
}

def get_channel_name(channel_number):
    """Retourne le nom du channel à partir de son numéro"""
    for name, number in CHANNEL_MAPPING.items():
        if number == channel_number:
            return name
    return f"Channel_{channel_number}"

def get_channel_number(channel_name):
    """Retourne le numéro du channel à partir de son nom"""
    return CHANNEL_MAPPING.get(channel_name, -1)

def validate_command(channel, value):
    """Valide une commande pour un channel donné"""
    if channel not in COMMAND_LIMITS:
        return False, f"Channel inconnu: {channel}"
    
    limits = COMMAND_LIMITS[channel]
    
    if channel == 'arm':
        if not isinstance(value, bool):
            return False, f"Arm doit être un booléen, reçu: {type(value)}"
    else:
        if not isinstance(value, (int, float)):
            return False, f"{channel} doit être numérique, reçu: {type(value)}"
        
        if value < limits['min'] or value > limits['max']:
            return False, f"{channel} hors limites [{limits['min']}, {limits['max']}], reçu: {value}"
    
    return True, "OK"

def get_safety_commands():
    """Retourne les commandes de sécurité"""
    return SAFETY_VALUES.copy()

def get_test_commands(test_type):
    """Retourne les commandes de test pour un type donné"""
    return TEST_VALUES.get(test_type, [])

def get_automated_movement(movement_name):
    """Retourne les commandes pour un mouvement automatisé"""
    return AUTOMATED_MOVEMENTS.get(movement_name, {})

if __name__ == "__main__":
    print("⚙️ Configuration Betaflight chargée")
    print(f"📡 Port par défaut: {SERIAL_CONFIG['default_port']}")
    print(f"⚡ Fréquence SBUS: {SBUS_CONFIG['frequency']} Hz")
    print(f"🎮 Channels configurés: {len(CHANNEL_MAPPING)}")
    print(f"🔒 Commandes de sécurité: {SAFETY_VALUES}")
