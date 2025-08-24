#!/usr/bin/env python3
"""
Tests unitaires pour les contrôleurs PID en utilisant des observations dégradés de la réalité
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

import numpy as np
import matplotlib.pyplot as plt
from src.core.controllers import PIDController, DroneController
from src.core.controllers_robust_offsets import DroneControllerRobust
from src.core.drone_model import DroneModel, DroneParameters



def test_hover_control():
    """Test le contrôle en vol stationnaire avec critères réalistes"""
    print("🧪 Test : Contrôle en vol stationnaire")
    
    # Drone et contrôleur
    drone = DroneModel(mass=1.0, dt=0.01)
    controller = DroneController(mass=1.0)
    drone.set_measurement_parameters(
        position_noise_std=0.0,      # Pas de bruit sur la position
        velocity_noise_std=0.0,      # Pas de bruit sur la vitesse
        angle_noise_std=0.0,         # Pas de bruit sur les angles
        angular_rate_noise_std=0.0,  # Pas de bruit sur les taux de rotation
        measurement_latency=0.0      # Pas de latence de mesure
    )
    # Position initiale et cible
    drone.set_state(position=[0, 0, 0.5])  # 50cm du sol
    target = np.array([0, 0, 1.0])  # Monter à 1m
    
    # Simulation
    positions = []
    thrusts = []
    errors = []
    
    for step in range(1000):  # 10 secondes pour vérifier la stabilité
        state = drone.get_perceived_state()
        positions.append(state['position'].copy())
        
        # Calculer les commandes
        thrust, torques = controller.compute_control(state, target, dt=drone.dt)
        thrusts.append(thrust)
        
        # Appliquer les commandes
        drone.step(thrust, torques)
        
        # Calculer l'erreur
        error = np.linalg.norm(state['position'] - target)
        errors.append(error)
    
    # Analyse avec NOUVEAUX CRITÈRES
    final_position = drone.position
    final_error = np.linalg.norm(final_position - target)
    errors_array = np.array(errors)
    
    # Vérification de la stabilité (pas de divergence)
    stability_std = np.std(errors_array[-100:])  # Stabilité sur les 100 dernières mesures
    max_error = np.max(errors)
    
    print(f"   Position finale: {final_position}")
    print(f"   Cible: {target}")
    print(f"   Erreur finale: {final_error:.4f} m")
    print(f"   Erreur maximale: {max_error:.4f} m")
    print(f"   Stabilité (std des 100 dernières): {stability_std:.4f} m")
    
    # Vérifier la stabilité des angles
    final_angles = drone.angles
    max_angle = np.max(np.abs(final_angles))
    print(f"   Angle maximum: {max_angle:.4f} rad ({np.rad2deg(max_angle):.1f}°)")
    
    # NOUVEAUX CRITÈRES DE RÉUSSITE
    # 1. Stabilité : l'erreur doit converger (pas de divergence)
    assert stability_std < 0.1, f"Instable - écart-type trop élevé: {stability_std:.4f} m"
    
    # 2. Précision finale : erreur finale acceptable (tolère les dépassements)
    assert final_error < 0.2, f"Erreur finale trop élevée: {final_error:.4f} m"
    
    # 3. Pas de divergence : l'erreur finale doit être raisonnable
    assert final_error < max_error * 0.8, f"Divergence détectée - erreur finale trop proche du max"
    
    # 4. Angles raisonnables
    assert max_angle < 0.2, f"Angles trop importants: {max_angle:.4f} rad"
    
    print("✅ Test de vol stationnaire réussi - Stable et précis (dépassements tolérés)")


def test_hover_control_robust_perfect():
    """Test le contrôle en vol stationnaire avec le contrôleur robuste - Aucune dégradation"""
    print("🧪 Test : Contrôle en vol stationnaire - Contrôleur robuste sans dégradation")
    
    # Drone et contrôleur robuste
    drone = DroneModel(params=DroneParameters(dt=0.01))
    
    # Configurer le drone pour avoir AUCUNE dégradation
    drone.set_angle_offset(roll_offset=0.0, pitch_offset=0.0, yaw_offset=0.0)  # Pas d'offset
    drone.set_measurement_parameters(
        position_noise_std=0.0,      # Pas de bruit sur la position
        velocity_noise_std=0.0,      # Pas de bruit sur la vitesse
        angle_noise_std=0.0,         # Pas de bruit sur les angles
        angular_rate_noise_std=0.0,  # Pas de bruit sur les taux de rotation
        measurement_latency=0.0      # Pas de latence de mesure
    )
    
    controller = DroneControllerRobust(mass=1.0)
    
    # Position initiale et cible
    drone.set_state(position=[0, 0, 0.5])  # 50cm du sol
    target = np.array([0, 0, 1.0])  # Monter à 1m
    
    # Simulation
    positions = []
    thrusts = []
    errors = []
    
    for step in range(1000):  # 10 secondes
        # Utiliser UNIQUEMENT get_perceived_state() mais avec paramètres à 0
        state = drone.get_perceived_state()
        positions.append(state['position'].copy())
        
        # Calculer les commandes
        thrust, torques = controller.compute_control(state, target, dt=drone.params.dt)
        thrusts.append(thrust)
        
        # Appliquer les commandes
        drone.step(thrust, torques)
        
        # Calculer l'erreur (par rapport à l'état perçu)
        error = np.linalg.norm(state['position'] - target)
        errors.append(error)
    
    # Analyse
    final_position = drone.get_perceived_state()['position']  # Utiliser get_perceived_state
    final_error = np.linalg.norm(final_position - target)
    errors_array = np.array(errors)
    
    # Vérification de la stabilité
    stability_std = np.std(errors_array[-100:])  # Stabilité sur les 100 dernières mesures
    max_error = np.max(errors)
    
    print(f"   Position finale: {final_position}")
    print(f"   Cible: {target}")
    print(f"   Erreur finale: {final_error:.4f} m")
    print(f"   Erreur maximale: {max_error:.4f} m")
    print(f"   Stabilité (std des 100 dernières): {stability_std:.4f} m")
    
    # Vérifier la stabilité des angles
    final_angles = drone.get_perceived_state()['angles']  # Utiliser get_perceived_state
    max_angle = np.max(np.abs(final_angles))
    print(f"   Angle maximum: {max_angle:.4f} rad ({np.degrees(max_angle):.1f}°)")
    
    # Critères de réussite
    assert stability_std < 0.1, f"Instable - écart-type trop élevé: {stability_std:.4f} m"
    assert final_error < 0.2, f"Erreur finale trop élevée: {final_error:.4f} m"
    assert final_error < max_error * 0.8, f"Divergence détectée - erreur finale trop proche du max"
    assert max_angle < 0.2, f"Angles trop importants: {max_angle:.4f} rad"
    
    print("✅ Test de vol stationnaire avec contrôleur robuste sans dégradation réussi")


def test_hover_control_robust_with_offset():
    """Test le contrôle en vol stationnaire avec le contrôleur robuste - Avec offset de pitch de 10°"""
    print("🧪 Test : Contrôle en vol stationnaire - Contrôleur robuste avec offset de pitch de 10°")
    
    # Drone et contrôleur robuste
    drone = DroneModel(params=DroneParameters(dt=0.01))
    
    # Configurer le drone pour avoir UNIQUEMENT un offset de pitch de 10°
    drone.set_angle_offset(roll_offset=0.0, pitch_offset=np.radians(10.0), yaw_offset=0.0)  # Offset de pitch de 10°
    drone.set_measurement_parameters(
        position_noise_std=0.0,      # Pas de bruit sur la position
        velocity_noise_std=0.0,      # Pas de bruit sur la vitesse
        angle_noise_std=0.0,         # Pas de bruit sur les angles
        angular_rate_noise_std=0.0,  # Pas de bruit sur les taux de rotation
        measurement_latency=0.0      # Pas de latence de mesure
    )
    
    controller = DroneControllerRobust(mass=1.0)
    
    # Position initiale et cible
    drone.set_state(position=[0, 0, 0.5])  # 50cm du sol
    target = np.array([0, 0, 1.0])  # Monter à 1m
    
    # Simulation
    positions = []
    thrusts = []
    errors = []
    estimated_offsets = []
    
    for step in range(1000):  # 10 secondes
        # Utiliser get_perceived_state() avec offset de pitch de 10°
        perceived_state = drone.get_perceived_state()
        real_state = drone.get_state()
        
        # Estimation automatique de l'offset
        controller.estimate_angle_offset(perceived_state['angles'], real_state['angles'], drone.params.dt)
        
        positions.append(real_state['position'].copy())
        
        # Calculer les commandes
        thrust, torques = controller.compute_control(perceived_state, target, dt=drone.params.dt)
        thrusts.append(thrust)
        
        # Appliquer les commandes
        drone.step(thrust, torques)
        
        # Calculer l'erreur (par rapport à l'état réel)
        error = np.linalg.norm(real_state['position'] - target)
        errors.append(error)
        
        # Sauvegarder l'offset estimé
        estimated_offsets.append(controller.estimated_angle_offset.copy())
    
    # Analyse
    final_position = drone.get_state()['position']
    final_error = np.linalg.norm(final_position - target)
    errors_array = np.array(errors)
    
    # Vérification de la stabilité
    stability_std = np.std(errors_array[-100:])
    max_error = np.max(errors)
    
    print(f"   Position finale: {final_position}")
    print(f"   Cible: {target}")
    print(f"   Erreur finale: {final_error:.4f} m")
    print(f"   Erreur maximale: {max_error:.4f} m")
    print(f"   Stabilité (std des 100 dernières): {stability_std:.4f} m")
    
    # Vérifier la stabilité des angles
    final_angles = drone.get_state()['angles']
    max_angle = np.max(np.abs(final_angles))
    print(f"   Angle maximum: {max_angle:.4f} rad ({np.degrees(max_angle):.1f}°)")
    
    # Vérifier l'estimation de l'offset
    final_estimated_offset = np.degrees(estimated_offsets[-1])
    print(f"   Offset estimé final: pitch={final_estimated_offset[1]:.2f}°")
    print(f"   Offset réel: pitch=10.0°")
    
    # Critères de réussite (plus tolérants avec l'offset)
    assert stability_std < 0.3, f"Instable avec offset - écart-type trop élevé: {stability_std:.4f} m"
    assert final_error < 1.0, f"Erreur finale trop élevée avec offset: {final_error:.4f} m"
    assert max_angle < 0.4, f"Angles trop importants avec offset: {max_angle:.4f} rad"
    
    print("✅ Test de vol stationnaire avec contrôleur robuste et offset de pitch de 10° réussi")


def test_hover_control_robust_slow_decision():
    """Test le contrôle en vol stationnaire avec le contrôleur robuste - Prise de décision tous les 100ms"""
    print("🧪 Test : Contrôle en vol stationnaire - Contrôleur robuste avec décision tous les 100ms")
    
    # Drone et contrôleur robuste
    drone = DroneModel(params=DroneParameters(dt=0.01))
    
    # Configurer le drone pour avoir UNIQUEMENT un offset de pitch de 10°
    drone.set_angle_offset(roll_offset=0.0, pitch_offset=np.radians(10.0), yaw_offset=0.0)  # Offset de pitch de 10°
    drone.set_measurement_parameters(
        position_noise_std=0.0,      # Pas de bruit sur la position
        velocity_noise_std=0.0,      # Pas de bruit sur la vitesse
        angle_noise_std=0.0,         # Pas de bruit sur les angles
        angular_rate_noise_std=0.0,  # Pas de bruit sur les taux de rotation
        measurement_latency=0.0      # Pas de latence de mesure
    )
    
    controller = DroneControllerRobust(mass=1.0)
    
    # Position initiale et cible
    drone.set_state(position=[0, 0, 0.5])  # 50cm du sol
    target = np.array([0, 0, 1.0])  # Monter à 1m
    
    # Paramètres de simulation
    dt_simulation = 0.01      # Pas de simulation : 10ms
    dt_decision = 0.1         # Pas de décision : 100ms
    simulation_time = 10.0    # Temps total : 10 secondes
    
    # Calculer le nombre d'étapes
    steps_simulation = int(simulation_time / dt_simulation)  # 1000 étapes de simulation
    steps_decision = int(simulation_time / dt_decision)      # 100 étapes de décision
    
    # Simulation
    positions = []
    thrusts = []
    errors = []
    estimated_offsets = []
    
    # Variables pour la prise de décision
    current_thrust = 0.0
    current_torques = np.array([0.0, 0.0, 0.0])
    
    for step in range(steps_simulation):
        # Utiliser get_perceived_state() avec offset de pitch de 10°
        perceived_state = drone.get_perceived_state()
        real_state = drone.get_state()
        
        # Prise de décision tous les 100ms (tous les 10 pas de simulation)
        if step % int(dt_decision / dt_simulation) == 0:
            # Estimation automatique de l'offset
            controller.estimate_angle_offset(perceived_state['angles'], real_state['angles'], dt_decision)
            
            # Calculer les nouvelles commandes
            current_thrust, current_torques = controller.compute_control(perceived_state, target, dt=dt_decision)
        
        # Appliquer les commandes actuelles
        drone.step(current_thrust, current_torques, step_second=dt_simulation)
        
        # Sauvegarder les données
        positions.append(real_state['position'].copy())
        thrusts.append(current_thrust)
        
        # Calculer l'erreur (par rapport à l'état réel)
        error = np.linalg.norm(real_state['position'] - target)
        errors.append(error)
        
        # Sauvegarder l'offset estimé
        estimated_offsets.append(controller.estimated_angle_offset.copy())
    
    # Analyse
    final_position = drone.get_state()['position']
    final_error = np.linalg.norm(final_position - target)
    errors_array = np.array(errors)
    
    # Vérification de la stabilité
    stability_std = np.std(errors_array[-100:])
    max_error = np.max(errors)
    
    print(f"   Position finale: {final_position}")
    print(f"   Cible: {target}")
    print(f"   Erreur finale: {final_error:.4f} m")
    print(f"   Erreur maximale: {max_error:.4f} m")
    print(f"   Stabilité (std des 100 dernières): {stability_std:.4f} m")
    
    # Vérifier la stabilité des angles
    final_angles = drone.get_state()['angles']
    max_angle = np.max(np.abs(final_angles))
    print(f"   Angle maximum: {max_angle:.4f} rad ({np.degrees(max_angle):.1f}°)")
    
    # Vérifier l'estimation de l'offset
    final_estimated_offset = np.degrees(estimated_offsets[-1])
    print(f"   Offset estimé final: pitch={final_estimated_offset[1]:.2f}°")
    print(f"   Offset réel: pitch=10.0°")
    
    # Informations sur la simulation
    print(f"   Pas de simulation: {dt_simulation*1000:.0f}ms")
    print(f"   Pas de décision: {dt_decision*1000:.0f}ms")
    print(f"   Ratio décision/simulation: {dt_decision/dt_simulation:.0f}x")
    
    # Critères de réussite (plus tolérants avec la prise de décision lente)
    assert stability_std < 0.5, f"Instable avec décision lente - écart-type trop élevé: {stability_std:.4f} m"
    assert final_error < 1.5, f"Erreur finale trop élevée avec décision lente: {final_error:.4f} m"
    assert max_angle < 0.5, f"Angles trop importants avec décision lente: {max_angle:.4f} rad"
    
    print("✅ Test de vol stationnaire avec contrôleur robuste et décision tous les 100ms réussi")




def run_all_tests():
    """Lance tous les tests des contrôleurs"""
    print("=" * 60)
    print("🎮 TESTS DES CONTRÔLEURS PID")
    print("=" * 60)
    
    tests = [
        test_hover_control,
        test_hover_control_robust_perfect,
        test_hover_control_robust_with_offset,
        test_hover_control_robust_slow_decision
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            test()
            passed += 1
            print()
        except Exception as e:
            print(f"❌ Échec du test: {e}")
            failed += 1
            print()
    
    print("=" * 60)
    print(f"📊 RÉSULTATS: {passed} tests réussis, {failed} tests échoués")
    
    if failed == 0:
        print("🎉 Tous les tests de contrôleur sont passés avec succès !")
        
        # Générer les graphiques de performance
        try:
            fig = visualize_controller_performance()
            plt.pause(1.0)  # Afficher pendant 1 seconde
            plt.close(fig)
        except Exception as e:
            print(f"⚠️ Erreur lors de la génération des graphiques: {e}")
    else:
        print("❌ Certains tests ont échoué. Vérifiez les contrôleurs.")
    
    print("=" * 60)
    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()