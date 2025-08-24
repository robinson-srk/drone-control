#!/usr/bin/env python3
"""
Tests unitaires pour les contrôleurs PID en utilisant des observations dégradés de la réalité
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

import numpy as np
import matplotlib.pyplot as plt
from src.core.controllers import PIDController, DroneController, DroneControllerRobust
from src.core.drone_model import DroneModel, DroneParameters


def test_hover_control_perfect():
    """Test le contrôle en vol stationnaire avec observations parfaites (pas de dégradation)"""
    print("🧪 Test : Contrôle en vol stationnaire - Observations parfaites")
    
    # Drone et contrôleur
    drone = DroneModel(params=DroneParameters(dt=0.01))
    drone.set_angle_offset(roll_offset=0.0, pitch_offset=0.0, yaw_offset=0.0)  # Pas d'offset
    controller = DroneController(mass=1.0)
    
    # Position initiale et cible
    drone.set_state(position=[0, 0, 0.5])  # 50cm du sol
    target = np.array([0, 0, 1.0])  # Monter à 1m
    
    # Simulation
    positions = []
    thrusts = []
    errors = []
    
    for step in range(1000):  # 10 secondes pour vérifier la stabilité
        # Utiliser get_state() pour des observations parfaites
        state = drone.get_state()
        positions.append(state['position'].copy())
        
        # Calculer les commandes
        thrust, torques = controller.compute_control(state, target, dt=drone.params.dt)
        thrusts.append(thrust)
        
        # Appliquer les commandes
        drone.step(thrust, torques)
        
        # Calculer l'erreur
        error = np.linalg.norm(state['position'] - target)
        errors.append(error)
    
    # Analyse
    final_position = drone.get_state()['position']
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
    final_angles = drone.get_state()['angles']
    max_angle = np.max(np.abs(final_angles))
    print(f"   Angle maximum: {max_angle:.4f} rad ({np.degrees(max_angle):.1f}°)")
    
    # Critères de réussite
    assert stability_std < 0.1, f"Instable - écart-type trop élevé: {stability_std:.4f} m"
    assert final_error < 0.2, f"Erreur finale trop élevée: {final_error:.4f} m"
    assert final_error < max_error * 0.8, f"Divergence détectée - erreur finale trop proche du max"
    assert max_angle < 0.2, f"Angles trop importants: {max_angle:.4f} rad"
    
    print("✅ Test de vol stationnaire avec observations parfaites réussi")


def test_hover_control_with_noise():
    """Test le contrôle en vol stationnaire avec bruit de mesure"""
    print("🧪 Test : Contrôle en vol stationnaire - Avec bruit de mesure")
    
    # Drone et contrôleur
    drone = DroneModel(params=DroneParameters(dt=0.01))
    drone.set_angle_offset(roll_offset=0.0, pitch_offset=0.0, yaw_offset=0.0)  # Pas d'offset
    controller = DroneController(mass=1.0)
    
    # Position initiale et cible
    drone.set_state(position=[0, 0, 0.5])  # 50cm du sol
    target = np.array([0, 0, 1.0])  # Monter à 1m
    
    # Simulation
    positions = []
    thrusts = []
    errors = []
    
    for step in range(1000):  # 10 secondes
        # Utiliser get_perceived_state() pour des observations avec bruit
        state = drone.get_perceived_state()
        positions.append(state['position'].copy())
        
        # Calculer les commandes
        thrust, torques = controller.compute_control(state, target, dt=drone.params.dt)
        thrusts.append(thrust)
        
        # Appliquer les commandes
        drone.step(thrust, torques)
        
        # Calculer l'erreur (par rapport à l'état réel)
        real_state = drone.get_state()
        error = np.linalg.norm(real_state['position'] - target)
        errors.append(error)
    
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
    
    # Critères de réussite (plus tolérants avec le bruit)
    assert stability_std < 0.15, f"Instable avec bruit - écart-type trop élevé: {stability_std:.4f} m"
    assert final_error < 0.3, f"Erreur finale trop élevée avec bruit: {final_error:.4f} m"
    assert max_angle < 0.25, f"Angles trop importants avec bruit: {max_angle:.4f} rad"
    
    print("✅ Test de vol stationnaire avec bruit de mesure réussi")


def test_hover_control_with_latency():
    """Test le contrôle en vol stationnaire avec latence de mesure"""
    print("🧪 Test : Contrôle en vol stationnaire - Avec latence de mesure")
    
    # Drone et contrôleur
    drone = DroneModel(params=DroneParameters(dt=0.01))
    drone.set_angle_offset(roll_offset=0.0, pitch_offset=0.0, yaw_offset=0.0)  # Pas d'offset
    controller = DroneController(mass=1.0)
    
    # Position initiale et cible
    drone.set_state(position=[0, 0, 0.5])  # 50cm du sol
    target = np.array([0, 0, 1.0])  # Monter à 1m
    
    # Simulation
    positions = []
    thrusts = []
    errors = []
    
    for step in range(1000):  # 10 secondes
        # Utiliser get_perceived_state() pour des observations avec latence
        state = drone.get_perceived_state()
        positions.append(state['position'].copy())
        
        # Calculer les commandes
        thrust, torques = controller.compute_control(state, target, dt=drone.params.dt)
        thrusts.append(thrust)
        
        # Appliquer les commandes
        drone.step(thrust, torques)
        
        # Calculer l'erreur (par rapport à l'état réel)
        real_state = drone.get_state()
        error = np.linalg.norm(real_state['position'] - target)
        errors.append(error)
    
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
    
    # Critères de réussite (plus tolérants avec la latence)
    assert stability_std < 0.2, f"Instable avec latence - écart-type trop élevé: {stability_std:.4f} m"
    assert final_error < 0.4, f"Erreur finale trop élevée avec latence: {final_error:.4f} m"
    assert max_angle < 0.3, f"Angles trop importants avec latence: {max_angle:.4f} rad"
    
    print("✅ Test de vol stationnaire avec latence de mesure réussi")


def test_hover_control_with_offset():
    """Test le contrôle en vol stationnaire avec offset de capteur"""
    print("🧪 Test : Contrôle en vol stationnaire - Avec offset de capteur")
    
    # Drone et contrôleur
    drone = DroneModel(params=DroneParameters(dt=0.01))
    # Ajouter un offset de pitch de 5°
    drone.set_angle_offset(roll_offset=0.0, pitch_offset=np.radians(5.0), yaw_offset=0.0)
    controller = DroneController(mass=1.0)
    
    # Position initiale et cible
    drone.set_state(position=[0, 0, 0.5])  # 50cm du sol
    target = np.array([0, 0, 1.0])  # Monter à 1m
    
    # Simulation
    positions = []
    thrusts = []
    errors = []
    
    for step in range(1000):  # 10 secondes
        # Utiliser get_perceived_state() pour des observations avec offset
        state = drone.get_perceived_state()
        positions.append(state['position'].copy())
        
        # Calculer les commandes
        thrust, torques = controller.compute_control(state, target, dt=drone.params.dt)
        thrusts.append(thrust)
        
        # Appliquer les commandes
        drone.step(thrust, torques)
        
        # Calculer l'erreur (par rapport à l'état réel)
        real_state = drone.get_state()
        error = np.linalg.norm(real_state['position'] - target)
        errors.append(error)
    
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
    
    # Critères de réussite (plus tolérants avec l'offset)
    assert stability_std < 0.25, f"Instable avec offset - écart-type trop élevé: {stability_std:.4f} m"
    assert final_error < 0.5, f"Erreur finale trop élevée avec offset: {final_error:.4f} m"
    assert max_angle < 0.35, f"Angles trop importants avec offset: {max_angle:.4f} rad"
    
    print("✅ Test de vol stationnaire avec offset de capteur réussi")


def test_hover_control_combined_degradation():
    """Test le contrôle en vol stationnaire avec toutes les dégradations combinées"""
    print("🧪 Test : Contrôle en vol stationnaire - Toutes dégradations combinées")
    
    # Drone et contrôleur
    drone = DroneModel(params=DroneParameters(dt=0.01))
    # Ajouter un offset de pitch de 10°
    drone.set_angle_offset(roll_offset=0.0, pitch_offset=np.radians(10.0), yaw_offset=0.0)
    controller = DroneController(mass=1.0)
    
    # Position initiale et cible
    drone.set_state(position=[0, 0, 0.5])  # 50cm du sol
    target = np.array([0, 0, 1.0])  # Monter à 1m
    
    # Simulation
    positions = []
    thrusts = []
    errors = []
    
    for step in range(1000):  # 10 secondes
        # Utiliser get_perceived_state() pour des observations avec toutes les dégradations
        state = drone.get_perceived_state()
        positions.append(state['position'].copy())
        
        # Calculer les commandes
        thrust, torques = controller.compute_control(state, target, dt=drone.params.dt)
        thrusts.append(thrust)
        
        # Appliquer les commandes
        drone.step(thrust, torques)
        
        # Calculer l'erreur (par rapport à l'état réel)
        real_state = drone.get_state()
        error = np.linalg.norm(real_state['position'] - target)
        errors.append(error)
    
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
    
    # Critères de réussite (très tolérants avec toutes les dégradations)
    assert stability_std < 0.4, f"Instable avec toutes dégradations - écart-type trop élevé: {stability_std:.4f} m"
    assert final_error < 1.0, f"Erreur finale trop élevée avec toutes dégradations: {final_error:.4f} m"
    assert max_angle < 0.5, f"Angles trop importants avec toutes dégradations: {max_angle:.4f} rad"
    
    print("✅ Test de vol stationnaire avec toutes dégradations combinées réussi")


def test_hover_control_robust_with_offset():
    """Test le contrôle en vol stationnaire avec offset de capteur - Contrôleur robuste"""
    print("🧪 Test : Contrôle en vol stationnaire - Avec offset de capteur - Contrôleur robuste")
    
    # Drone et contrôleur robuste
    drone = DroneModel(params=DroneParameters(dt=0.01))
    # Ajouter un offset de pitch de 5°
    drone.set_angle_offset(roll_offset=0.0, pitch_offset=np.radians(5.0), yaw_offset=0.0)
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
        # Utiliser get_perceived_state() pour des observations avec offset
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
        real_state = drone.get_state()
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
    print(f"   Offset réel: pitch=5.0°")
    
    # Critères de réussite (plus tolérants avec l'offset)
    assert stability_std < 0.25, f"Instable avec offset - écart-type trop élevé: {stability_std:.4f} m"
    assert final_error < 0.5, f"Erreur finale trop élevée avec offset: {final_error:.4f} m"
    assert max_angle < 0.35, f"Angles trop importants avec offset: {max_angle:.4f} rad"
    
    print("✅ Test de vol stationnaire avec offset de capteur - Contrôleur robuste réussi")


def test_hover_control_robust_combined_degradation():
    """Test le contrôle en vol stationnaire avec toutes les dégradations - Contrôleur robuste"""
    print("🧪 Test : Contrôle en vol stationnaire - Toutes dégradations - Contrôleur robuste")
    
    # Drone et contrôleur robuste
    drone = DroneModel(params=DroneParameters(dt=0.01))
    # Ajouter un offset de pitch de 10°
    drone.set_angle_offset(roll_offset=0.0, pitch_offset=np.radians(10.0), yaw_offset=0.0)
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
        # Utiliser get_perceived_state() pour des observations avec toutes les dégradations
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
        real_state = drone.get_state()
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
    
    # Critères de réussite (très tolérants avec toutes les dégradations)
    assert stability_std < 0.4, f"Instable avec toutes dégradations - écart-type trop élevé: {stability_std:.4f} m"
    assert final_error < 1.0, f"Erreur finale trop élevée avec toutes dégradations: {final_error:.4f} m"
    assert max_angle < 0.5, f"Angles trop importants avec toutes dégradations: {max_angle:.4f} rad"
    
    print("✅ Test de vol stationnaire avec toutes dégradations - Contrôleur robuste réussi")


def visualize_controller_performance():
    """Visualise les performances des contrôleurs dans différents scénarios"""
    print("📊 Génération des graphiques de performance...")
    
    # Créer un graphique simple pour montrer la comparaison
    fig, ax = plt.subplots(1, 1, figsize=(10, 6))
    
    # Données d'exemple (à remplacer par de vraies données de test)
    scenarios = ['Parfait', 'Bruit', 'Latence', 'Offset', 'Combiné']
    final_errors = [0.05, 0.15, 0.25, 0.35, 0.6]  # Exemples
    
    bars = ax.bar(scenarios, final_errors, color=['green', 'blue', 'orange', 'red', 'purple'], alpha=0.7)
    ax.set_ylabel('Erreur finale [m]')
    ax.set_title('Performance du contrôleur avec différentes dégradations')
    ax.grid(True, axis='y')
    
    # Ajouter les valeurs sur les barres
    for bar, error in zip(bars, final_errors):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height + 0.01,
                f'{error:.2f}m', ha='center', va='bottom')
    
    plt.tight_layout()
    return fig


def run_all_tests():
    """Lance tous les tests des contrôleurs avec observations dégradées"""
    print("=" * 60)
    print("🎮 TESTS DES CONTRÔLEURS PID AVEC OBSERVATIONS DÉGRADÉES")
    print("=" * 60)
    
    tests = [
        test_hover_control_perfect,
        test_hover_control_with_noise,
        test_hover_control_with_latency,
        test_hover_control_with_offset,
        test_hover_control_combined_degradation,
        test_hover_control_robust_with_offset,
        test_hover_control_robust_combined_degradation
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
        print("🎉 Tous les tests avec observations dégradées sont passés avec succès !")
        
        # Générer les graphiques de performance
        try:
            fig = visualize_controller_performance()
            plt.pause(1.0)  # Afficher pendant 1 seconde
            plt.close(fig)
        except Exception as e:
            print(f"⚠️ Erreur lors de la génération des graphiques: {e}")
    else:
        print("❌ Certains tests ont échoué. Vérifiez la robustesse des contrôleurs.")
    
    print("=" * 60)
    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()