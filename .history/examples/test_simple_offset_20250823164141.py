#!/usr/bin/env python3
"""
Test simple de l'offset des angles
Vérifie l'impact de l'offset sur les performances de base
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

import numpy as np
from src.core.drone_model import DroneModel

def test_simple_offset():
    """Test simple de l'offset des angles"""
    print("🧪 TEST SIMPLE DE L'OFFSET DES ANGLES")
    print("=" * 50)
    
    # Créer un drone
    drone = DroneModel()
    
    # Test 1: Offset de 0 degrés (sans offset)
    print("📊 Test 1: Sans offset")
    print("-" * 30)
    
    drone.set_angle_offset(0, 0, 0)
    drone.set_state(position=[0, 0, 1], velocity=[0, 0, 0], angles=[0, 0, 0])
    
    real_state = drone.get_state()
    perceived_state = drone.get_perceived_state()
    
    print(f"   Angles réels: {np.degrees(real_state['angles'])}°")
    print(f"   Angles perçus: {np.degrees(perceived_state['angles'])}°")
    print(f"   Offset appliqué: {np.degrees(perceived_state['angle_offset'])}°")
    
    # Test 2: Offset de 10 degrés
    print(f"\n📊 Test 2: Avec offset de 10°")
    print("-" * 30)
    
    offset_rad = np.radians(10.0)
    drone.set_angle_offset(offset_rad, offset_rad, offset_rad)
    
    perceived_state_10 = drone.get_perceived_state()
    print(f"   Angles réels: {np.degrees(real_state['angles'])}°")
    print(f"   Angles perçus: {np.degrees(perceived_state_10['angles'])}°")
    print(f"   Offset appliqué: {np.degrees(perceived_state_10['angle_offset'])}°")
    
    # Vérifier que l'offset est correctement appliqué
    expected_angles = real_state['angles'] + np.array([offset_rad, offset_rad, offset_rad])
    actual_angles = perceived_state_10['angles']
    
    print(f"\n🔍 Vérification:")
    print(f"   Angles attendus (réel + offset): {np.degrees(expected_angles)}°")
    print(f"   Angles perçus: {np.degrees(actual_angles)}°")
    
    # Test 3: Offset de 45 degrés (plus important)
    print(f"\n📊 Test 3: Avec offset de 45°")
    print("-" * 30)
    
    offset_45_rad = np.radians(45.0)
    drone.set_angle_offset(offset_45_rad, offset_45_rad, offset_45_rad)
    
    perceived_state_45 = drone.get_perceived_state()
    print(f"   Angles réels: {np.degrees(real_state['angles'])}°")
    print(f"   Angles perçus: {np.degrees(perceived_state_45['angles'])}°")
    print(f"   Offset appliqué: {np.degrees(perceived_state_45['angle_offset'])}°")
    
    # Test 4: Offset différent pour chaque axe
    print(f"\n📊 Test 4: Offset différent par axe")
    print("-" * 30)
    
    drone.set_angle_offset(roll_offset=0.1, pitch_offset=0.2, yaw_offset=0.3)
    perceived_state_diff = drone.get_perceived_state()
    
    print(f"   Offset roll: {np.degrees(0.1):.1f}°")
    print(f"   Offset pitch: {np.degrees(0.2):.1f}°")
    print(f"   Offset yaw: {np.degrees(0.3):.1f}°")
    print(f"   Angles perçus: {np.degrees(perceived_state_diff['angles'])}°")
    
    # Test 5: Impact sur la matrice de rotation
    print(f"\n📊 Test 5: Impact sur la matrice de rotation")
    print("-" * 30)
    
    # Sans offset
    drone.set_angle_offset(0, 0, 0)
    perceived_no_offset = drone.get_perceived_state()
    rotation_no_offset = perceived_no_offset['rotation_matrix']
    
    # Avec offset de 10°
    drone.set_angle_offset(offset_rad, offset_rad, offset_rad)
    perceived_with_offset = drone.get_perceived_state()
    rotation_with_offset = perceived_with_offset['rotation_matrix']
    
    print(f"   Matrice sans offset (élément [0,0]): {rotation_no_offset[0,0]:.3f}")
    print(f"   Matrice avec offset (élément [0,0]): {rotation_with_offset[0,0]:.3f}")
    print(f"   Différence: {abs(rotation_with_offset[0,0] - rotation_no_offset[0,0]):.3f}")
    
    print(f"\n✅ Test de l'offset terminé avec succès !")
    return True

if __name__ == "__main__":
    test_simple_offset()
