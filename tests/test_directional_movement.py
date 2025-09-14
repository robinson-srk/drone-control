#!/usr/bin/env python3
"""
Tests de mouvement directionnel du drone
Vérifie que le drone peut aller dans toutes les directions après la correction
"""

import numpy as np
import pytest
import matplotlib.pyplot as plt
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.drone_model import DroneModel
from src.core.controllers_robust_offsets import DroneControllerRobust

@pytest.mark.integration
def test_forward_movement():
    """Test mouvement vers l'avant (X+)"""
    print("🧪 Test: Mouvement vers l'avant (X+)")
    print("-" * 40)
    
    drone = DroneModel(mass=0.390, dt=0.01)
    controller = DroneControllerRobust(mass=0.390)
    drone.set_state(position=[0, 0, 1.0])
    target = np.array([1.0, 0, 1.0])
    
    # Simulation
    times, positions, errors = simulate_movement(drone, controller, target, duration=10.0)
    
    # Analyse
    final_error = errors[-1]
    max_error = np.max(errors)
    final_position = positions[-1]
    
    print(f"   Position finale: [{final_position[0]:.3f}, {final_position[1]:.3f}, {final_position[2]:.3f}]")
    print(f"   Erreur finale: {final_error:.3f}m")
    print(f"   Erreur max: {max_error:.3f}m")
    
    # Critères de réussite
    success = (final_error < 0.2 and  # Précision finale
               final_position[0] > 0.8 and  # Bien allé vers l'avant
               abs(final_position[1]) < 0.1 and  # Pas de dérive latérale
               abs(final_position[2] - 1.0) < 0.1)  # Maintien altitude
    
    if success:
        print("   ✅ SUCCÈS: Mouvement vers l'avant correct")
    else:
        print("   ❌ ÉCHEC: Problème avec le mouvement vers l'avant")
    
    return success, times, positions, errors

@pytest.mark.integration
def test_backward_movement():
    """Test mouvement vers l'arrière (X-)"""
    print("🧪 Test: Mouvement vers l'arrière (X-)")
    print("-" * 40)
    
    drone = DroneModel(mass=0.390, dt=0.01)
    controller = DroneControllerRobust(mass=0.390)
    drone.set_state(position=[0, 0, 1.0])
    target = np.array([-1.0, 0, 1.0])
    
    # Simulation
    times, positions, errors = simulate_movement(drone, controller, target, duration=10.0)
    
    # Analyse
    final_error = errors[-1]
    max_error = np.max(errors)
    final_position = positions[-1]
    
    print(f"   Position finale: [{final_position[0]:.3f}, {final_position[1]:.3f}, {final_position[2]:.3f}]")
    print(f"   Erreur finale: {final_error:.3f}m")
    print(f"   Erreur max: {max_error:.3f}m")
    
    # Critères de réussite
    success = (final_error < 0.2 and  # Précision finale
               final_position[0] < -0.8 and  # Bien allé vers l'arrière
               abs(final_position[1]) < 0.1 and  # Pas de dérive latérale
               abs(final_position[2] - 1.0) < 0.1)  # Maintien altitude
    
    if success:
        print("   ✅ SUCCÈS: Mouvement vers l'arrière correct")
    else:
        print("   ❌ ÉCHEC: Problème avec le mouvement vers l'arrière")
    
    return success, times, positions, errors

@pytest.mark.integration
def test_left_movement():
    """Test mouvement vers la gauche (Y-)"""
    print("🧪 Test: Mouvement vers la gauche (Y-)")
    print("-" * 40)
    
    drone = DroneModel(mass=0.390, dt=0.01)
    controller = DroneControllerRobust(mass=0.390)
    drone.set_state(position=[0, 0, 1.0])
    target = np.array([0, -1.0, 1.0])
    
    # Simulation
    times, positions, errors = simulate_movement(drone, controller, target, duration=10.0)
    
    # Analyse
    final_error = errors[-1]
    max_error = np.max(errors)
    final_position = positions[-1]
    
    print(f"   Position finale: [{final_position[0]:.3f}, {final_position[1]:.3f}, {final_position[2]:.3f}]")
    print(f"   Erreur finale: {final_error:.3f}m")
    print(f"   Erreur max: {max_error:.3f}m")
    
    # Critères de réussite
    success = (final_error < 0.2 and  # Précision finale
               final_position[1] < -0.8 and  # Bien allé vers la gauche
               abs(final_position[0]) < 0.1 and  # Pas de dérive avant/arrière
               abs(final_position[2] - 1.0) < 0.1)  # Maintien altitude
    
    if success:
        print("   ✅ SUCCÈS: Mouvement vers la gauche correct")
    else:
        print("   ❌ ÉCHEC: Problème avec le mouvement vers la gauche")
    
    return success, times, positions, errors

@pytest.mark.integration
def test_right_movement():
    """Test mouvement vers la droite (Y+)"""
    print("🧪 Test: Mouvement vers la droite (Y+)")
    print("-" * 40)
    
    drone = DroneModel(mass=0.390, dt=0.01)
    controller = DroneControllerRobust(mass=0.390)
    drone.set_state(position=[0, 0, 1.0])
    target = np.array([0, 1.0, 1.0])
    
    # Simulation
    times, positions, errors = simulate_movement(drone, controller, target, duration=10.0)
    
    # Analyse
    final_error = errors[-1]
    max_error = np.max(errors)
    final_position = positions[-1]
    
    print(f"   Position finale: [{final_position[0]:.3f}, {final_position[1]:.3f}, {final_position[2]:.3f}]")
    print(f"   Erreur finale: {final_error:.3f}m")
    print(f"   Erreur max: {max_error:.3f}m")
    
    # Critères de réussite
    success = (final_error < 0.2 and  # Précision finale
               final_position[1] > 0.8 and  # Bien allé vers la droite
               abs(final_position[0]) < 0.1 and  # Pas de dérive avant/arrière
               abs(final_position[2] - 1.0) < 0.1)  # Maintien altitude
    
    if success:
        print("   ✅ SUCCÈS: Mouvement vers la droite correct")
    else:
        print("   ❌ ÉCHEC: Problème avec le mouvement vers la droite")
    
    return success, times, positions, errors

@pytest.mark.integration
def test_upward_movement():
    """Test mouvement vers le haut (Z+)"""
    print("🧪 Test: Mouvement vers le haut (Z+)")
    print("-" * 40)
    
    drone = DroneModel(mass=0.390, dt=0.01)
    controller = DroneControllerRobust(mass=0.390)
    drone.set_state(position=[0, 0, 1.0])
    target = np.array([0, 0, 2.0])
    
    # Simulation
    times, positions, errors = simulate_movement(drone, controller, target, duration=10.0)
    
    # Analyse
    final_error = errors[-1]
    max_error = np.max(errors)
    final_position = positions[-1]
    
    print(f"   Position finale: [{final_position[0]:.3f}, {final_position[1]:.3f}, {final_position[2]:.3f}]")
    print(f"   Erreur finale: {final_error:.3f}m")
    print(f"   Erreur max: {max_error:.3f}m")
    
    # Critères de réussite
    success = (final_error < 0.2 and  # Précision finale
               final_position[2] > 1.8 and  # Bien monté
               abs(final_position[0]) < 0.1 and  # Pas de dérive avant/arrière
               abs(final_position[1]) < 0.1)  # Pas de dérive latérale
    
    if success:
        print("   ✅ SUCCÈS: Mouvement vers le haut correct")
    else:
        print("   ❌ ÉCHEC: Problème avec le mouvement vers le haut")
    
    return success, times, positions, errors

@pytest.mark.integration
def test_downward_movement():
    """Test mouvement vers le bas (Z-)"""
    print("🧪 Test: Mouvement vers le bas (Z-)")
    print("-" * 40)
    
    drone = DroneModel(mass=0.390, dt=0.01)
    controller = DroneControllerRobust(mass=0.390)
    drone.set_state(position=[0, 0, 2.0])
    target = np.array([0, 0, 1.0])
    
    # Simulation
    times, positions, errors = simulate_movement(drone, controller, target, duration=10.0)
    
    # Analyse
    final_error = errors[-1]
    max_error = np.max(errors)
    final_position = positions[-1]
    
    print(f"   Position finale: [{final_position[0]:.3f}, {final_position[1]:.3f}, {final_position[2]:.3f}]")
    print(f"   Erreur finale: {final_error:.3f}m")
    print(f"   Erreur max: {max_error:.3f}m")
    
    # Critères de réussite
    success = (final_error < 0.2 and  # Précision finale
               final_position[2] < 1.2 and  # Bien descendu
               abs(final_position[0]) < 0.1 and  # Pas de dérive avant/arrière
               abs(final_position[1]) < 0.1)  # Pas de dérive latérale
    
    if success:
        print("   ✅ SUCCÈS: Mouvement vers le bas correct")
    else:
        print("   ❌ ÉCHEC: Problème avec le mouvement vers le bas")
    
    return success, times, positions, errors

@pytest.mark.integration
def test_diagonal_movement():
    """Test mouvement diagonal (X+, Y+)"""
    print("🧪 Test: Mouvement diagonal (X+, Y+)")
    print("-" * 40)
    
    drone = DroneModel(mass=0.390, dt=0.01)
    controller = DroneControllerRobust(mass=0.390)
    drone.set_state(position=[0, 0, 1.0])
    target = np.array([1.0, 1.0, 1.0])
    
    # Simulation
    times, positions, errors = simulate_movement(drone, controller, target, duration=12.0)
    
    # Analyse
    final_error = errors[-1]
    max_error = np.max(errors)
    final_position = positions[-1]
    
    print(f"   Position finale: [{final_position[0]:.3f}, {final_position[1]:.3f}, {final_position[2]:.3f}]")
    print(f"   Erreur finale: {final_error:.3f}m")
    print(f"   Erreur max: {max_error:.3f}m")
    
    # Critères de réussite (plus permissifs pour mouvement complexe)
    success = (final_error < 0.3 and  # Précision finale
               final_position[0] > 0.7 and  # Bien allé vers l'avant
               final_position[1] > 0.7 and  # Bien allé vers la droite
               abs(final_position[2] - 1.0) < 0.2)  # Maintien altitude
    
    if success:
        print("   ✅ SUCCÈS: Mouvement diagonal correct")
    else:
        print("   ❌ ÉCHEC: Problème avec le mouvement diagonal")
    
    return success, times, positions, errors

@pytest.mark.integration
def test_precision_accuracy():
    """Test de précision et d'exactitude directionnelle"""
    print("🧪 Test: Précision et exactitude directionnelle")
    print("-" * 40)
    
    # Test multiple de petits mouvements
    movements = [
        ([0, 0, 1.0], [0.5, 0, 1.0], "Avant 0.5m"),
        ([0, 0, 1.0], [0, 0.5, 1.0], "Droite 0.5m"),
        ([0, 0, 1.0], [-0.5, 0, 1.0], "Arrière 0.5m"),
        ([0, 0, 1.0], [0, -0.5, 1.0], "Gauche 0.5m")
    ]
    
    results = []
    for start_pos, target, description in movements:
        drone = DroneModel(mass=0.390, dt=0.01)
        controller = DroneControllerRobust(mass=0.390)
        drone.set_state(position=start_pos)
        
        # Simulation courte
        times, positions, errors = simulate_movement(drone, controller, target, duration=5.0)
        
        final_error = errors[-1]
        final_position = positions[-1]
        
        # Calculer la direction réelle vs attendue
        expected_direction = target - np.array(start_pos)
        actual_direction = final_position - np.array(start_pos)
        
        # Normaliser pour comparer les directions
        if np.linalg.norm(expected_direction) > 0.01:
            expected_unit = expected_direction / np.linalg.norm(expected_direction)
            actual_unit = actual_direction / np.linalg.norm(actual_direction)
            direction_accuracy = np.dot(expected_unit, actual_unit)
        else:
            direction_accuracy = 1.0
        
        print(f"   {description}: erreur={final_error:.3f}m, précision={direction_accuracy:.3f}")
        results.append((final_error < 0.2, direction_accuracy > 0.9))
    
    # Critères de réussite
    success = all(result[0] and result[1] for result in results)
    
    if success:
        print("   ✅ SUCCÈS: Précision directionnelle excellente")
    else:
        print("   ❌ ÉCHEC: Problème de précision directionnelle")
    
    return success

def simulate_movement(drone, controller, target, duration=10.0):
    """Simule le mouvement du drone vers une cible"""
    steps = int(duration / drone.dt)
    times = []
    positions = []
    errors = []
    
    for step in range(steps):
        time = step * drone.dt
        state = drone.get_state()
        
        # Calculer le contrôle
        cmd = controller.compute_control(state, target, dt=drone.dt)
        
        # Appliquer le contrôle
        drone.step(cmd.thrust, cmd.rates)
        
        # Enregistrer les données
        times.append(time)
        positions.append(state.translation.to_array().copy())
        errors.append(np.linalg.norm(state.translation.to_array() - target))
    
    return np.array(times), np.array(positions), np.array(errors)

def run_all_directional_tests():
    """Lance tous les tests directionnels"""
    print("🚁 TESTS DE MOUVEMENT DIRECTIONNEL DU DRONE")
    print("=" * 60)
    print("Après correction de la matrice de rotation")
    print()
    
    # Tests individuels
    tests = [
        ("Avant (X+)", test_forward_movement),
        ("Arrière (X-)", test_backward_movement),
        ("Gauche (Y-)", test_left_movement),
        ("Droite (Y+)", test_right_movement),
        ("Haut (Z+)", test_upward_movement),
        ("Bas (Z-)", test_downward_movement),
        ("Diagonal (X+, Y+)", test_diagonal_movement),
        ("Précision", test_precision_accuracy)
    ]
    
    results = {}
    successes = 0
    
    for test_name, test_func in tests:
        print(f"\n{'='*60}")
        try:
            if test_name == "Précision":
                success = test_func()
                results[test_name] = success
            else:
                success, times, positions, errors = test_func()
                results[test_name] = success
                results[f"{test_name}_data"] = (times, positions, errors)
            
            if success:
                successes += 1
                
        except Exception as e:
            print(f"   ❌ ERREUR: {e}")
            results[test_name] = False
    
    # Résumé
    print(f"\n{'='*60}")
    print("📊 RÉSUMÉ DES TESTS DIRECTIONNELS")
    print("=" * 60)
    
    for test_name, success in results.items():
        if not test_name.endswith("_data"):
            status = "✅ SUCCÈS" if success else "❌ ÉCHEC"
            print(f"{test_name:20} : {status}")
    
    print(f"\n🎯 RÉSULTAT GLOBAL: {successes}/{len(tests)} tests réussis")
    
    if successes == len(tests):
        print("🎉 PARFAIT ! Le drone fonctionne dans toutes les directions")
    elif successes >= len(tests) * 0.8:
        print("✅ TRÈS BIEN ! Le drone fonctionne dans la plupart des directions")
    elif successes >= len(tests) * 0.6:
        print("⚠️  MOYEN ! Le drone a des problèmes dans certaines directions")
    else:
        print("❌ PROBLÈME ! Le drone a de gros problèmes directionnels")
    
    return results

if __name__ == "__main__":
    results = run_all_directional_tests()
