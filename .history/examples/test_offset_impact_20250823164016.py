#!/usr/bin/env python3
"""
Test de l'impact de l'offset des angles sur les performances
Compare les performances avec et sans offset
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

import numpy as np
from src.core.drone_model import DroneModel

def test_offset_impact():
    """Test de l'impact de l'offset sur les performances"""
    print("🧪 TEST DE L'IMPACT DE L'OFFSET SUR LES PERFORMANCES")
    print("=" * 60)
    
    # Créer un drone
    drone = DroneModel()
    
    # Configuration de test
    target_position = np.array([0.0, 0.0, 1.0])  # 1m de hauteur
    simulation_steps = 200
    dt = drone.dt
    
    print("📊 Configuration de test:")
    print(f"   Position cible: {target_position} m")
    print(f"   Durée de simulation: {simulation_steps * dt:.1f} s")
    print(f"   Pas de temps: {dt:.3f} s")
    
    # Test 1: Sans offset
    print(f"\n📊 Test 1: Vol stationnaire SANS offset")
    print("-" * 40)
    
    drone.set_angle_offset(0, 0, 0)
    drone.set_state(position=[0, 0, 1], velocity=[0, 0, 0], angles=[0, 0, 0])
    
    errors_no_offset = []
    positions_no_offset = []
    
    for step in range(simulation_steps):
        # Simuler une commande de vol stationnaire simple
        current_pos = drone.position
        error = target_position - current_pos
        
        # Commande simple de stabilisation
        thrust = 9.81 + error[2] * 2.0  # Compensation gravité + erreur Z
        roll_torque = -error[1] * 1.0    # Stabilisation Y
        pitch_torque = error[0] * 1.0    # Stabilisation X
        yaw_torque = 0.0                 # Pas de rotation Yaw
        
        # Appliquer la commande
        command = {
            'thrust': thrust,
            'roll_torque': roll_torque,
            'pitch_torque': pitch_torque,
            'yaw_torque': yaw_torque
        }
        
        drone.apply_command(command)
        
        # Enregistrer les erreurs
        current_error = np.linalg.norm(target_position - current_pos)
        errors_no_offset.append(current_error)
        positions_no_offset.append(current_pos.copy())
    
    # Statistiques sans offset
    avg_error_no_offset = np.mean(errors_no_offset)
    max_error_no_offset = np.max(errors_no_offset)
    final_error_no_offset = errors_no_offset[-1]
    
    print(f"   Erreur moyenne: {avg_error_no_offset:.4f} m")
    print(f"   Erreur maximale: {max_error_no_offset:.4f} m")
    print(f"   Erreur finale: {final_error_no_offset:.4f} m")
    print(f"   Position finale: [{positions_no_offset[-1][0]:.3f}, {positions_no_offset[-1][1]:.3f}, {positions_no_offset[-1][2]:.3f}] m")
    
    # Test 2: Avec offset de 10 degrés
    print(f"\n📊 Test 2: Vol stationnaire AVEC offset de 10°")
    print("-" * 40)
    
    offset_rad = np.radians(10.0)
    drone.set_angle_offset(offset_rad, offset_rad, offset_rad)
    drone.set_state(position=[0, 0, 1], velocity=[0, 0, 0], angles=[0, 0, 0])
    
    errors_with_offset = []
    positions_with_offset = []
    
    for step in range(simulation_steps):
        # Simuler une commande de vol stationnaire simple
        current_pos = drone.position
        error = target_position - current_pos
        
        # Commande simple de stabilisation
        thrust = 9.81 + error[2] * 2.0  # Compensation gravité + erreur Z
        roll_torque = -error[1] * 1.0    # Stabilisation Y
        pitch_torque = error[0] * 1.0    # Stabilisation X
        yaw_torque = 0.0                 # Pas de rotation Yaw
        
        # Appliquer la commande
        command = {
            'thrust': thrust,
            'roll_torque': roll_torque,
            'pitch_torque': pitch_torque,
            'yaw_torque': yaw_torque
        }
        
        drone.apply_command(command)
        
        # Enregistrer les erreurs
        current_error = np.linalg.norm(target_position - current_pos)
        errors_with_offset.append(current_error)
        positions_with_offset.append(current_pos.copy())
    
    # Statistiques avec offset
    avg_error_with_offset = np.mean(errors_with_offset)
    max_error_with_offset = np.max(errors_with_offset)
    final_error_with_offset = errors_with_offset[-1]
    
    print(f"   Erreur moyenne: {avg_error_with_offset:.4f} m")
    print(f"   Erreur maximale: {max_error_with_offset:.4f} m")
    print(f"   Erreur finale: {final_error_with_offset:.4f} m")
    print(f"   Position finale: [{positions_with_offset[-1][0]:.3f}, {positions_with_offset[-1][1]:.3f}, {positions_with_offset[-1][2]:.3f}] m")
    
    # Comparaison des performances
    print(f"\n🔍 COMPARAISON DES PERFORMANCES")
    print("=" * 40)
    
    error_diff_avg = avg_error_with_offset - avg_error_no_offset
    error_diff_max = max_error_with_offset - max_error_no_offset
    error_diff_final = final_error_with_offset - final_error_no_offset
    
    print(f"   Différence d'erreur moyenne: {error_diff_avg:+.4f} m")
    print(f"   Différence d'erreur maximale: {error_diff_max:+.4f} m")
    print(f"   Différence d'erreur finale: {error_diff_final:+.4f} m")
    
    # Analyse de l'impact
    print(f"\n📈 ANALYSE DE L'IMPACT:")
    if error_diff_avg > 0:
        print(f"   ⚠️  L'offset de 10° dégrade les performances moyennes")
        print(f"   📊 Dégradation: {error_diff_avg/avg_error_no_offset*100:.1f}%")
    else:
        print(f"   ✅ L'offset de 10° améliore les performances moyennes")
        print(f"   📊 Amélioration: {abs(error_diff_avg)/avg_error_no_offset*100:.1f}%")
    
    if error_diff_max > 0:
        print(f"   ⚠️  L'offset de 10° augmente l'erreur maximale")
        print(f"   📊 Augmentation: {error_diff_max/max_error_no_offset*100:.1f}%")
    else:
        print(f"   ✅ L'offset de 10° réduit l'erreur maximale")
        print(f"   📊 Réduction: {abs(error_diff_max)/max_error_no_offset*100:.1f}%")
    
    # Vérification de l'offset appliqué
    print(f"\n📊 VÉRIFICATION DE L'OFFSET:")
    perceived_state = drone.get_perceived_state()
    print(f"   Offset configuré: {np.degrees(drone.get_angle_offset())}°")
    print(f"   Offset dans l'état perçu: {np.degrees(perceived_state['angle_offset'])}°")
    
    print(f"\n✅ Test d'impact de l'offset terminé avec succès !")
    return True

if __name__ == "__main__":
    test_offset_impact()
