#!/usr/bin/env python3
"""
Tests unitaires pour le modèle de drone
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

import numpy as np
import matplotlib.pyplot as plt
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from src.core.drone_model import DroneModel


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
    assert np.allclose(state['position'], [0, 0, 0]), "Position initiale incorrecte"
    assert np.allclose(state['velocity'], [0, 0, 0]), "Vitesse initiale incorrecte"
    assert np.allclose(state['angles'], [0, 0, 0]), "Angles initiaux incorrects"
    
    print("✅ Test d'initialisation réussi")


def test_hover_equilibrium():
    """Test que le drone reste stable en vol stationnaire"""
    print("🧪 Test : Équilibre en vol stationnaire")
    
    drone = DroneModel(mass=1.0, dt=0.01)
    
    # Placer le drone à 1m de hauteur
    drone.set_state(position=np.array([0.0, 0.0, 1.0]))
    initial_position = drone.position.copy()
    
    # Simuler le vol stationnaire (poussée = poids)
    thrust_hover = drone.mass * drone.g
    torques_zero = np.zeros(3)
    
    # Simuler plusieurs étapes
    for _ in range(100):
        drone.step(thrust_hover, torques_zero)
    
    # Vérifier que la position reste stable
    final_position = drone.position
    position_drift = np.linalg.norm(final_position - initial_position)
    
    print(f"   Dérive de position: {position_drift:.6f} m")
    assert position_drift < 0.01, f"Dérive trop importante: {position_drift} m"
    
    print("✅ Test de vol stationnaire réussi")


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
        heights.append(drone.position[2])
        
        drone.step(thrust_zero, torques_zero)
        
        # Arrêter si le drone touche le sol
        if drone.position[2] <= 0:
            break
    
    # Calculer le temps de chute théorique
    # h = 0.5 * g * t² → t = sqrt(2*h/g)
    theoretical_time = np.sqrt(2 * initial_height / drone.g)
    actual_time = time_steps[-1]
    
    print(f"   Temps de chute théorique: {theoretical_time:.3f} s")
    print(f"   Temps de chute simulé: {actual_time:.3f} s")
    print(f"   Erreur: {abs(actual_time - theoretical_time):.3f} s")
    
    # Vérifier que l'erreur est acceptable (< 5%)
    error_percent = abs(actual_time - theoretical_time) / theoretical_time * 100
    assert error_percent < 5, f"Erreur de chute libre trop importante: {error_percent:.1f}%"
    
    print("✅ Test de chute libre réussi")


def test_rotation_matrix():
    """Test la matrice de rotation"""
    print("🧪 Test : Matrice de rotation")
    
    drone = DroneModel()
    
    # Test 1: Matrice identité pour angles nuls
    drone.set_state(angles=np.array([0.0, 0.0, 0.0]))
    R = drone._rotation_matrix()
    expected = np.eye(3)
    assert np.allclose(R, expected), "Matrice de rotation incorrecte pour angles nuls"
    
    # Test 2: Rotation de 90° autour de Z (yaw)
    drone.set_state(angles=np.array([0.0, 0.0, np.pi/2]))
    R = drone._rotation_matrix()
    # Un vecteur [1,0,0] devrait devenir [0,1,0]
    vec_x = np.array([1, 0, 0])
    rotated = R @ vec_x
    expected = np.array([0, 1, 0])
    assert np.allclose(rotated, expected, atol=1e-10), f"Rotation yaw incorrecte: {rotated}"
    
    # Test 3: Vérifier que la matrice est orthogonale
    drone.set_state(angles=np.array([0.1, 0.2, 0.3]))
    R = drone._rotation_matrix()
    should_be_identity = R @ R.T
    assert np.allclose(should_be_identity, np.eye(3)), "Matrice non orthogonale"
    
    print("✅ Test de matrice de rotation réussi")


def test_thrust_response():
    """Test la réponse à la poussée"""
    print("🧪 Test : Réponse à la poussée")
    
    drone = DroneModel(mass=1.0, dt=0.01)
    
    # Test avec double poussée
    thrust_double = 2 * drone.mass * drone.g
    torques_zero = np.zeros(3)
    
    # Simuler pendant 1 seconde
    heights = []
    velocities = []
    times = []
    
    for step in range(100):
        times.append(step * drone.dt)
        heights.append(drone.position[2])
        velocities.append(drone.velocity[2])
        
        drone.step(thrust_double, torques_zero)
    
    # Vérifier que le drone monte
    assert drone.position[2] > 0, "Le drone devrait monter avec double poussée"
    assert drone.velocity[2] > 0, "La vitesse verticale devrait être positive"
    
    # Vérifier l'accélération approximative
    # F_net = thrust - weight = 2*mg - mg = mg
    # a = F_net/m = g ≈ 9.81 m/s²
    expected_velocity = drone.g * times[-1]  # v = at
    actual_velocity = drone.velocity[2]
    error_percent = abs(actual_velocity - expected_velocity) / expected_velocity * 100
    
    print(f"   Vitesse attendue: {expected_velocity:.3f} m/s")
    print(f"   Vitesse simulée: {actual_velocity:.3f} m/s")
    print(f"   Erreur: {error_percent:.1f}%")
    
    assert error_percent < 5, f"Erreur de vitesse trop importante: {error_percent:.1f}%"
    
    print("✅ Test de réponse à la poussée réussi")


def test_angular_dynamics():
    """Test la dynamique angulaire"""
    print("🧪 Test : Dynamique angulaire")
    
    drone = DroneModel(mass=1.0, dt=0.01)
    
    # Appliquer un couple constant autour de Z
    thrust_hover = drone.mass * drone.g
    torque_z = 0.1  # N⋅m
    torques = np.array([0, 0, torque_z])
    
    # Simuler pendant 1 seconde
    for _ in range(100):
        drone.step(thrust_hover, torques)
    
    # Vérifier que le drone tourne
    assert abs(drone.angles[2]) > 0, "Le drone devrait tourner avec un couple en yaw"
    assert abs(drone.angular_rates[2]) > 0, "Le taux de rotation devrait être positif"
    
    # Vérifier que roll et pitch restent proches de zéro
    assert abs(drone.angles[0]) < 0.1, "Roll devrait rester proche de zéro"
    assert abs(drone.angles[1]) < 0.1, "Pitch devrait rester proche de zéro"
    
    print(f"   Angle yaw final: {drone.angles[2]:.3f} rad")
    print(f"   Taux de rotation yaw: {drone.angular_rates[2]:.3f} rad/s")
    
    print("✅ Test de dynamique angulaire réussi")


def visualize_drone_behavior():
    """Visualise le comportement du drone pour validation"""
    print("📊 Génération des graphiques de validation...")
    
    # Test 1: Réponse en montée
    drone1 = DroneModel(mass=1.0, dt=0.01)
    thrust = 1.5 * drone1.mass * drone1.g  # 1.5x le poids
    
    times = []
    positions = []
    velocities = []
    
    for step in range(200):  # 2 secondes
        times.append(step * drone1.dt)
        positions.append(drone1.position[2])
        velocities.append(drone1.velocity[2])
        
        drone1.step(thrust, np.zeros(3))
    
    # Test 2: Réponse avec couple
    drone2 = DroneModel(mass=1.0, dt=0.01)
    thrust_hover = drone2.mass * drone2.g
    
    angles = []
    for step in range(200):
        angles.append(drone2.angles[2] * 180 / np.pi)  # Conversion en degrés
        drone2.step(thrust_hover, np.array([0, 0, 0.1]))
    
    # Créer les graphiques
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(12, 8))
    
    # Graphique 1: Position verticale
    ax1.plot(times, positions, 'b-', linewidth=2)
    ax1.set_xlabel('Temps (s)')
    ax1.set_ylabel('Hauteur (m)')
    ax1.set_title('Réponse en Hauteur (Poussée = 1.5 × Poids)')
    ax1.grid(True)
    
    # Graphique 2: Vitesse verticale
    ax2.plot(times, velocities, 'r-', linewidth=2)
    ax2.set_xlabel('Temps (s)')
    ax2.set_ylabel('Vitesse verticale (m/s)')
    ax2.set_title('Vitesse Verticale')
    ax2.grid(True)
    
    # Graphique 3: Angle de yaw
    ax3.plot(times, angles, 'g-', linewidth=2)
    ax3.set_xlabel('Temps (s)')
    ax3.set_ylabel('Yaw (degrés)')
    ax3.set_title('Réponse Angulaire (Couple Yaw = 0.1 N⋅m)')
    ax3.grid(True)
    
    # Graphique 4: Trajectoire 3D simple
    drone3 = DroneModel(mass=1.0, dt=0.01)
    traj_x, traj_y, traj_z = [], [], []
    
    for step in range(500):
        traj_x.append(drone3.position[0])
        traj_y.append(drone3.position[1])
        traj_z.append(drone3.position[2])
        
        # Poussée variable pour créer un mouvement
        thrust_var = drone3.mass * drone3.g * (1 + 0.2 * np.sin(step * 0.05))
        torques_var = np.array([0.05 * np.sin(step * 0.03), 
                               0.03 * np.cos(step * 0.04), 
                               0.02 * np.sin(step * 0.02)])
        drone3.step(thrust_var, torques_var)
    
    ax4 = fig.add_subplot(2, 2, 4, projection='3d')
    ax4.plot(traj_x, traj_y, traj_z, 'purple', linewidth=2)
    ax4.set_xlabel('X (m)')
    ax4.set_ylabel('Y (m)')
    ax4.set_zlabel('Z (m)')
    ax4.set_title('Trajectoire 3D avec Perturbations')
    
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
        test_angular_dynamics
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
        
        # Générer les graphiques de validation
        try:
            fig = visualize_drone_behavior()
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
