#!/usr/bin/env python3
"""
Test réaliste de l'impact de l'offset des angles
Utilise l'état PERÇU pour simuler un contrôleur réaliste
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

import numpy as np
from src.core.drone_model import DroneModel

def test_realistic_offset():
    """Test réaliste avec état perçu"""
    print("🧪 TEST RÉALISTE AVEC OFFSET DES ANGLES")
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
    
    # Test 1: Sans offset - contrôleur parfait
    print(f"\n📊 Test 1: Contrôleur PARFAIT (sans offset)")
    print("-" * 50)
    
    drone.set_angle_offset(0, 0, 0)
    drone.set_state(position=[0, 0, 1], velocity=[0, 0, 0], angles=[0, 0, 0])
    
    errors_perfect = []
    positions_perfect = []
    
    for step in range(simulation_steps):
        # Contrôleur parfait - connaît l'état réel
        current_pos = drone.position  # État RÉEL
        error = target_position - current_pos
        
        # Commande de stabilisation
        thrust = 9.81 + error[2] * 2.0
        roll_torque = -error[1] * 1.0
        pitch_torque = error[0] * 1.0
        yaw_torque = 0.0
        
        # Appliquer la commande
        torques = np.array([roll_torque, pitch_torque, yaw_torque])
        drone.step(thrust, torques)
        
        # Enregistrer les erreurs
        current_error = np.linalg.norm(target_position - current_pos)
        errors_perfect.append(current_error)
        positions_perfect.append(current_pos.copy())
    
    # Statistiques contrôleur parfait
    avg_error_perfect = np.mean(errors_perfect)
    max_error_perfect = np.max(errors_perfect)
    final_error_perfect = errors_perfect[-1]
    
    print(f"   Erreur moyenne: {avg_error_perfect:.4f} m")
    print(f"   Erreur maximale: {max_error_perfect:.4f} m")
    print(f"   Erreur finale: {final_error_perfect:.4f} m")
    print(f"   Position finale: [{positions_perfect[-1][0]:.3f}, {positions_perfect[-1][1]:.3f}, {positions_perfect[-1][2]:.3f}] m")
    
    # Test 2: Avec offset de 10° - contrôleur réaliste
    print(f"\n📊 Test 2: Contrôleur RÉALISTE (avec offset de 10°)")
    print("-" * 50)
    
    offset_rad = np.radians(10.0)
    drone.set_angle_offset(offset_rad, offset_rad, offset_rad)
    drone.set_state(position=[0, 0, 1], velocity=[0, 0, 0], angles=[0, 0, 0])
    
    errors_realistic = []
    positions_realistic = []
    
    for step in range(simulation_steps):
        # Contrôleur réaliste - ne connaît que l'état PERÇU
        perceived_state = drone.get_perceived_state()
        perceived_pos = perceived_state['position']  # Position perçue avec bruit
        perceived_angles = perceived_state['angles']  # Angles avec offset
        
        # Calculer l'erreur basée sur la position PERÇUE
        error = target_position - perceived_pos
        
        # Commande basée sur l'état perçu (comme dans la réalité)
        thrust = 9.81 + error[2] * 2.0
        roll_torque = -error[1] * 1.0
        pitch_torque = error[0] * 1.0
        yaw_torque = 0.0
        
        # Appliquer la commande
        torques = np.array([roll_torque, pitch_torque, yaw_torque])
        drone.step(thrust, torques)
        
        # Enregistrer les erreurs RÉELLES (pas perçues)
        real_pos = drone.position
        current_error = np.linalg.norm(target_position - real_pos)
        errors_realistic.append(current_error)
        positions_realistic.append(real_pos.copy())
    
    # Statistiques contrôleur réaliste
    avg_error_realistic = np.mean(errors_realistic)
    max_error_realistic = np.max(errors_realistic)
    final_error_realistic = errors_realistic[-1]
    
    print(f"   Erreur moyenne: {avg_error_realistic:.4f} m")
    print(f"   Erreur maximale: {max_error_realistic:.4f} m")
    print(f"   Erreur finale: {final_error_realistic:.4f} m")
    print(f"   Position finale: [{positions_realistic[-1][0]:.3f}, {positions_realistic[-1][1]:.3f}, {positions_realistic[-1][2]:.3f}] m")
    
    # Comparaison des performances
    print(f"\n🔍 COMPARAISON DES PERFORMANCES")
    print("=" * 50)
    
    error_diff_avg = avg_error_realistic - avg_error_perfect
    error_diff_max = max_error_realistic - max_error_perfect
    error_diff_final = final_error_realistic - final_error_perfect
    
    print(f"   Différence d'erreur moyenne: {error_diff_avg:+.4f} m")
    print(f"   Différence d'erreur maximale: {error_diff_max:+.4f} m")
    print(f"   Différence d'erreur finale: {error_diff_final:+.4f} m")
    
    # Analyse de l'impact
    print(f"\n📈 ANALYSE DE L'IMPACT:")
    if error_diff_avg > 0:
        print(f"   ⚠️  L'offset de 10° dégrade les performances moyennes")
        print(f"   📊 Dégradation: {error_diff_avg/avg_error_perfect*100:.1f}%")
    else:
        print(f"   ✅ L'offset de 10° améliore les performances moyennes")
        print(f"   📊 Amélioration: {abs(error_diff_avg)/avg_error_perfect*100:.1f}%")
    
    if error_diff_max > 0:
        print(f"   ⚠️  L'offset de 10° augmente l'erreur maximale")
        print(f"   📊 Augmentation: {error_diff_max/max_error_perfect*100:.1f}%")
    else:
        print(f"   ✅ L'offset de 10° réduit l'erreur maximale")
        print(f"   📊 Réduction: {abs(error_diff_max)/max_error_perfect*100:.1f}%")
    
    # Vérification de l'offset appliqué
    print(f"\n📊 VÉRIFICATION DE L'OFFSET:")
    perceived_state = drone.get_perceived_state()
    print(f"   Offset configuré: {np.degrees(drone.get_angle_offset())}°")
    print(f"   Offset dans l'état perçu: {np.degrees(perceived_state['angle_offset'])}°")
    
    # Comparaison état réel vs perçu
    print(f"\n🔍 COMPARAISON ÉTAT RÉEL vs PERÇU:")
    real_state = drone.get_state()
    print(f"   Position réelle: {real_state['position']}")
    print(f"   Position perçue: {perceived_state['position']}")
    print(f"   Angles réels: {np.degrees(real_state['angles'])}°")
    print(f"   Angles perçus: {np.degrees(perceived_state['angles'])}°")
    
    print(f"\n✅ Test réaliste de l'offset terminé avec succès !")
    return True

if __name__ == "__main__":
    test_realistic_offset()
