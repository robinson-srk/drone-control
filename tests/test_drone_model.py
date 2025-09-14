#!/usr/bin/env python3
"""
Tests unitaires pour le modèle de drone
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

import numpy as np
import pytest
import matplotlib.pyplot as plt

from src.core.drone_model import DroneModel


@pytest.mark.unit
def test_initialization():
    """Test l'initialisation du modèle de drone"""
    print("🧪 Test : Initialisation du modèle")
    
    drone = DroneModel(mass=1.5, dt=0.02)
    
    # Vérifier les paramètres
    assert drone.mass == 1.5, f"Masse incorrecte: {drone.mass}"
    assert drone.dt == 0.02, f"Pas de temps incorrect: {drone.dt}"
    assert drone.g == 9.81, f"Gravité incorrecte: {drone.g}"
    
    # Vérifier l'état initial
    state = drone.get_state()
    assert np.allclose(state.translation.to_array(), [0, 0, 0]), "Position initiale incorrecte"
    assert np.allclose(state.velocity.to_array(), [0, 0, 0]), "Vitesse initiale incorrecte"
    assert np.allclose(state.euler_rpy(), [0, 0, 0]), "Angles initiaux incorrects"
    
    print("✅ Test d'initialisation réussi")


@pytest.mark.integration
def test_hover_equilibrium():
    """Test que le drone reste stable en vol stationnaire"""
    print("🧪 Test : Équilibre en vol stationnaire")

    drone = DroneModel(mass=1.0, dt=0.01, thrust_error=1.0)  # Pas d'erreur de poussée pour ce test

    # Placer le drone à 1m de hauteur
    drone.set_state(position=np.array([0.0, 0.0, 1.0]))
    initial_position = drone.translation.copy()

    # Simuler le vol stationnaire (poussée = poids)
    thrust_hover = drone.mass * drone.g
    torques_zero = np.zeros(3)

    # Simuler plusieurs étapes
    for _ in range(100):
        drone.step(thrust_hover, torques_zero)

    # Vérifier que la position reste stable
    final_position = drone.translation
    position_drift = np.linalg.norm(final_position - initial_position)

    print(f"   Dérive de position: {position_drift:.6f} m")
    assert position_drift < 0.01, f"Dérive trop importante: {position_drift} m"

    print("✅ Test de vol stationnaire réussi")


@pytest.mark.unit
def test_free_fall():
    """Test la chute libre du drone"""
    print("🧪 Test : Chute libre")
    
    drone = DroneModel(mass=1.0, dt=0.01)
    
    # Placer le drone à 10m de hauteur
    initial_height = 10.0
    drone.set_state(position=np.array([0.0, 0.0, initial_height]))
    
    # Simuler la chute libre (pas de poussée)
    thrust_zero = 0.0
    torques_zero = np.zeros(3)
    
    time_steps = []
    heights = []
    
    # Simuler jusqu'à impact ou 2 secondes
    for step in range(200):  # 2 secondes à dt=0.01
        time_steps.append(step * drone.dt)
        heights.append(drone.translation[2])
        
        drone.step(thrust_zero, torques_zero)
        
        # Arrêter si le drone touche le sol
        if drone.translation[2] <= 0:
            break
    
    # Calculer le temps de chute théorique
    # h = 0.5 * g * t² → t = sqrt(2*h/g)
    theoretical_time = np.sqrt(2 * initial_height / drone.g)
    actual_time = time_steps[-1]
    
    print(f"   Temps de chute théorique: {theoretical_time:.3f} s")
    print(f"   Temps de chute simulé: {actual_time:.3f} s")
    print(f"   Erreur: {abs(actual_time - theoretical_time):.3f} s")
    
    # L'erreur devrait être inférieure à 10% du temps théorique
    error_ratio = abs(actual_time - theoretical_time) / theoretical_time
    assert error_ratio < 0.1, f"Erreur trop importante: {error_ratio:.1%}"
    
    print("✅ Test de chute libre réussi")


@pytest.mark.unit
def test_rotation_matrix():
    """Test la matrice de rotation du drone"""
    print("🧪 Test : Matrice de rotation")
    
    drone = DroneModel(mass=1.0, dt=0.01)
    
    # Tester avec des angles d'Euler spécifiques
    test_angles = [
        (0, 0, 0),      # Pas de rotation
        (np.pi/4, 0, 0), # Roll 45°
        (0, np.pi/4, 0), # Pitch 45°
        (0, 0, np.pi/4), # Yaw 45°
    ]
    
    for roll, pitch, yaw in test_angles:
        # Définir l'orientation
        drone.set_state(angles=np.array([roll, pitch, yaw]))
        
        # Obtenir l'état et vérifier la cohérence
        state = drone.get_state()
        euler_angles = state.euler_rpy()
        
        # Les angles devraient être cohérents (avec une tolérance)
        angle_error = np.linalg.norm(np.array([roll, pitch, yaw]) - euler_angles)
        assert angle_error < 0.01, f"Erreur d'angle trop importante: {angle_error}"
    
    print("✅ Test de matrice de rotation réussi")


@pytest.mark.unit
def test_thrust_response():
    """Test la réponse du drone à la poussée"""
    print("🧪 Test : Réponse à la poussée")
    
    drone = DroneModel(mass=1.0, dt=0.01)
    
    # Position initiale
    initial_position = np.array([0.0, 0.0, 1.0])
    drone.set_state(position=initial_position)
    
    # Poussée vers le haut (plus que le poids)
    thrust_up = 1.5 * drone.mass * drone.g
    torques_zero = np.zeros(3)
    
    # Simuler la montée
    for _ in range(100):  # 1 seconde
        drone.step(thrust_up, torques_zero)
    
    # Vérifier que le drone monte
    final_position = drone.translation
    height_gain = final_position[2] - initial_position[2]
    
    print(f"   Gain de hauteur: {height_gain:.3f} m")
    assert height_gain > 0.1, f"Le drone n'a pas monté: {height_gain} m"
    
    # Vérifier que la vitesse est positive
    final_velocity = drone.velocity
    assert final_velocity[2] > 0, f"Vitesse verticale négative: {final_velocity[2]} m/s"
    
    print("✅ Test de réponse à la poussée réussi")


@pytest.mark.unit
def test_angular_dynamics():
    """Test la dynamique angulaire du drone"""
    print("🧪 Test : Dynamique angulaire")
    
    drone = DroneModel(mass=1.0, dt=0.01)
    
    # Position initiale
    drone.set_state(position=np.array([0.0, 0.0, 1.0]))
    
    # Couple de roll positif
    thrust_hover = drone.mass * drone.g
    torque_roll = np.array([0.1, 0.0, 0.0])  # Couple de roll
    
    # Simuler la réponse
    for _ in range(50):  # 0.5 seconde
        drone.step(thrust_hover, torque_roll)
    
    # Vérifier que le drone a roulé
    state = drone.get_state()
    final_roll = state.euler_rpy()[0]
    
    print(f"   Angle de roll final: {np.degrees(final_roll):.1f}°")
    assert abs(final_roll) > 0.01, f"Pas de réponse en roll: {final_roll}"
    
    # Vérifier que la vitesse angulaire est cohérente
    angular_velocity = state.angular_velocity.to_array()
    assert abs(angular_velocity[0]) > 0.01, f"Vitesse angulaire de roll nulle: {angular_velocity[0]}"
    
    print("✅ Test de dynamique angulaire réussi")


@pytest.mark.integration
def test_sensor_simulation():
    """Test la simulation des capteurs"""
    print("🧪 Test : Simulation des capteurs")
    
    drone = DroneModel(mass=1.0, dt=0.01, enable_sensor_noise=True, enable_sensor_latency=True)
    
    # Position initiale
    drone.set_state(position=np.array([1.0, 2.0, 3.0]))
    
    # Obtenir l'état réel et perçu
    real_state = drone.get_state()
    perceived_state = drone.get_perceived_state()
    
    # Vérifier que les états sont différents (bruit des capteurs)
    real_pos = real_state.translation.to_array()
    perceived_pos = perceived_state.translation.to_array()
    
    position_difference = np.linalg.norm(real_pos - perceived_pos)
    print(f"   Différence de position: {position_difference:.4f} m")
    
    # La différence devrait être petite mais non nulle
    assert position_difference > 0.001, "Pas de bruit des capteurs"
    assert position_difference < 0.1, "Bruit des capteurs trop important"
    
    # Vérifier que les quaternions sont normalisés
    real_quat = real_state.rotation.to_array()
    perceived_quat = perceived_state.rotation.to_array()
    
    real_norm = np.linalg.norm(real_quat)
    perceived_norm = np.linalg.norm(perceived_quat)
    
    assert abs(real_norm - 1.0) < 0.001, f"Quaternion réel non normalisé: {real_norm}"
    assert abs(perceived_norm - 1.0) < 0.001, f"Quaternion perçu non normalisé: {perceived_norm}"
    
    print("✅ Test de simulation des capteurs réussi")


def visualize_drone_tests():
    """Visualise les résultats des tests du drone"""
    print("📊 Génération des graphiques de test...")
    
    # Créer les graphiques
    fig, axes = plt.subplots(2, 2, figsize=(12, 10))
    
    # Test 1: Vol stationnaire
    drone = DroneModel(mass=1.0, dt=0.01)
    drone.set_state(position=np.array([0.0, 0.0, 1.0]))
    
    times = []
    heights = []
    thrust_hover = drone.mass * drone.g
    
    for step in range(200):
        times.append(step * drone.dt)
        heights.append(drone.translation[2])
        drone.step(thrust_hover, np.zeros(3))
    
    axes[0, 0].plot(times, heights, 'b-', linewidth=2)
    axes[0, 0].set_xlabel('Temps (s)')
    axes[0, 0].set_ylabel('Hauteur (m)')
    axes[0, 0].set_title('Vol Stationnaire')
    axes[0, 0].grid(True)
    
    # Test 2: Chute libre
    drone.reset()
    drone.set_state(position=np.array([0.0, 0.0, 10.0]))
    
    times = []
    heights = []
    
    for step in range(200):
        times.append(step * drone.dt)
        heights.append(drone.translation[2])
        drone.step(0.0, np.zeros(3))
        if drone.translation[2] <= 0:
            break
    
    axes[0, 1].plot(times, heights, 'r-', linewidth=2)
    axes[0, 1].set_xlabel('Temps (s)')
    axes[0, 1].set_ylabel('Hauteur (m)')
    axes[0, 1].set_title('Chute Libre')
    axes[0, 1].grid(True)
    
    # Test 3: Réponse à la poussée
    drone.reset()
    drone.set_state(position=np.array([0.0, 0.0, 1.0]))
    
    times = []
    heights = []
    thrust_up = 1.5 * drone.mass * drone.g
    
    for step in range(100):
        times.append(step * drone.dt)
        heights.append(drone.translation[2])
        drone.step(thrust_up, np.zeros(3))
    
    axes[1, 0].plot(times, heights, 'g-', linewidth=2)
    axes[1, 0].set_xlabel('Temps (s)')
    axes[1, 0].set_ylabel('Hauteur (m)')
    axes[1, 0].set_title('Réponse à la Poussée')
    axes[1, 0].grid(True)
    
    # Test 4: Dynamique angulaire
    drone.reset()
    drone.set_state(position=np.array([0.0, 0.0, 1.0]))
    
    times = []
    roll_angles = []
    thrust_hover = drone.mass * drone.g
    torque_roll = np.array([0.1, 0.0, 0.0])
    
    for step in range(100):
        times.append(step * drone.dt)
        state = drone.get_state()
        roll_angles.append(np.degrees(state.euler_rpy()[0]))
        drone.step(thrust_hover, torque_roll)
    
    axes[1, 1].plot(times, roll_angles, 'm-', linewidth=2)
    axes[1, 1].set_xlabel('Temps (s)')
    axes[1, 1].set_ylabel('Roll (°)')
    axes[1, 1].set_title('Dynamique Angulaire')
    axes[1, 1].grid(True)
    
    plt.tight_layout()
    plt.savefig('tests/drone_model_validation.png', dpi=150, bbox_inches='tight')
    print("   Graphiques sauvegardés: tests/drone_model_validation.png")
    
    return fig


def run_all_tests():
    """Lance tous les tests du modèle de drone"""
    print("=" * 60)
    print("🚁 TESTS DU MODÈLE DE DRONE")
    print("=" * 60)
    
    tests = [
        test_initialization,
        test_hover_equilibrium,
        test_free_fall,
        test_rotation_matrix,
        test_thrust_response,
        test_angular_dynamics,
        test_sensor_simulation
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
        print("🎉 Tous les tests sont passés avec succès !")
        
        # Générer les graphiques
        try:
            fig = visualize_drone_tests()
            plt.pause(1.0)  # Afficher pendant 1 seconde
            plt.close(fig)
        except Exception as e:
            print(f"⚠️ Erreur lors de la génération des graphiques: {e}")
    else:
        print("❌ Certains tests ont échoué. Vérifiez le modèle.")
    
    print("=" * 60)
    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
