#!/usr/bin/env python3
"""
Test de l'offset des angles dans le modèle de drone
Vérifie que l'offset est correctement appliqué aux angles perçus
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

import numpy as np
from src.core.drone_model import DroneModel

def test_angle_offset():
    """Test de l'offset des angles"""
    print("🧪 TEST DE L'OFFSET DES ANGLES")
    print("=" * 50)
    
    # Créer un drone avec état initial connu
    drone = DroneModel()
    
    # Définir un état initial avec des angles non-nuls
    drone.set_state(
        position=[0, 0, 1],
        velocity=[0, 0, 0],
        angles=[0.1, 0.2, 0.3],  # Roll=0.1, Pitch=0.2, Yaw=0.3 rad
        angular_rates=[0, 0, 0]
    )
    
    print(f"📊 État réel du drone:")
    real_state = drone.get_state()
    print(f"   Position: {real_state['position']}")
    print(f"   Angles: {np.degrees(real_state['angles'])}°")
    
    print(f"\n📊 État perçu sans offset:")
    perceived_state_no_offset = drone.get_perceived_state()
    print(f"   Angles perçus: {np.degrees(perceived_state_no_offset['angles'])}°")
    print(f"   Offset appliqué: {np.degrees(perceived_state_no_offset['angle_offset'])}°")
    
    # Appliquer un offset de 10 degrés (0.1745 rad)
    offset_rad = np.radians(10.0)
    drone.set_angle_offset(roll_offset=offset_rad, pitch_offset=offset_rad, yaw_offset=offset_rad)
    
    print(f"\n📊 État perçu avec offset de 10°:")
    perceived_state_with_offset = drone.get_perceived_state()
    print(f"   Angles perçus: {np.degrees(perceived_state_with_offset['angles'])}°")
    print(f"   Offset appliqué: {np.degrees(perceived_state_with_offset['angle_offset'])}°")
    
    # Vérifier que l'offset est correctement appliqué
    expected_angles = real_state['angles'] + np.array([offset_rad, offset_rad, offset_rad])
    actual_angles = perceived_state_with_offset['angles']
    
    print(f"\n🔍 Vérification de l'offset:")
    print(f"   Angles attendus (réel + offset): {np.degrees(expected_angles)}°")
    print(f"   Angles perçus: {np.degrees(actual_angles)}°")
    
    # Calculer la différence
    angle_diff = np.abs(actual_angles - expected_angles)
    print(f"   Différence: {np.degrees(angle_diff)}°")
    
    # Vérifier que la différence est petite (juste le bruit)
    max_diff = np.radians(1.0)  # 1 degré de tolérance
    if np.all(angle_diff < max_diff):
        print("✅ Offset correctement appliqué !")
    else:
        print("❌ Problème avec l'application de l'offset")
    
    # Test avec des offsets différents pour chaque axe
    print(f"\n🧪 Test avec offsets différents par axe:")
    drone.set_angle_offset(roll_offset=0.1, pitch_offset=0.2, yaw_offset=0.3)
    perceived_state_diff = drone.get_perceived_state()
    print(f"   Offset roll: {np.degrees(0.1)}°")
    print(f"   Offset pitch: {np.degrees(0.2)}°")
    print(f"   Offset yaw: {np.degrees(0.3)}°")
    print(f"   Angles perçus: {np.degrees(perceived_state_diff['angles'])}°")
    
    return True

if __name__ == "__main__":
    test_angle_offset()
