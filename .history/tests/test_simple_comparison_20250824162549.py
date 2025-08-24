#!/usr/bin/env python3
"""
Test simple pour comparer le contrôleur classique avec une cible simple
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

import numpy as np
from src.core.controllers import DroneController
from src.core.drone_model import DroneModel, DroneParameters


def test_simple_goto():
    """
    Test simple : le drone doit aller à une cible proche
    """
    print("🚁 Test simple de goto avec contrôleur classique")
    print("=" * 50)
    
    # Paramètres de test
    dt = 0.01
    simulation_time = 5.0  # 5 secondes
    steps = int(simulation_time / dt)
    
    # Cible simple comme dans les tests qui fonctionnent
    target_position = np.array([1.0, 0.0, 1.0])  # 1m devant, même altitude
    print(f"Cible: {target_position}")
    
    # Créer le drone SANS offset
    drone = DroneModel(params=DroneParameters(dt=dt))
    drone.set_angle_offset(roll_offset=0.0, pitch_offset=0.0, yaw_offset=0.0)
    drone.set_state(position=np.array([0.0, 0.0, 1.0]))  # Commencer à 1m d'altitude
    
    # Créer le contrôleur classique
    controller = DroneController(mass=drone.mass)
    controller.reset()
    
    # Simulation
    positions = []
    errors = []
    angles = []
    
    for step in range(steps):
        perceived_state = drone.get_perceived_state()
        thrust, torques = controller.compute_control(perceived_state, target_position, 0.0, dt)
        drone.step(thrust, torques)
        
        real_state = drone.get_state()
        error = np.linalg.norm(target_position - real_state['position'])
        positions.append(real_state['position'].copy())
        errors.append(error)
        angles.append(real_state['angles'].copy())
        
        # Afficher le progrès
        if step % 100 == 0:
            current_pos = real_state['position']
            print(f"   t={step*dt:.1f}s: pos=({current_pos[0]:.2f}, {current_pos[1]:.2f}, {current_pos[2]:.2f})")
    
    # Résultats
    final_position = positions[-1]
    final_error = errors[-1]
    max_error = max(errors)
    
    print(f"\n📊 Résultats:")
    print(f"   Position finale: {final_position}")
    print(f"   Erreur finale: {final_error:.3f} m")
    print(f"   Erreur maximale: {max_error:.3f} m")
    print(f"   Angle de pitch final: {np.degrees(angles[-1][1]):.2f}°")
    
    # Critères de réussite
    tolerance = 0.5  # 50cm
    if final_error < tolerance:
        print(f"✅ SUCCÈS: Erreur finale {final_error:.3f}m < {tolerance}m")
        return True
    else:
        print(f"❌ ÉCHEC: Erreur finale {final_error:.3f}m >= {tolerance}m")
        return False


if __name__ == "__main__":
    success = test_simple_goto()
    
    print("\n" + "=" * 50)
    if success:
        print("🎉 TEST RÉUSSI!")
        print("   Le contrôleur classique fonctionne normalement")
    else:
        print("⚠️  TEST ÉCHOUÉ!")
        print("   Il y a un problème avec le contrôleur classique")
