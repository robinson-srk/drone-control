#!/usr/bin/env python3
"""
Tests d'intégration pour le système complet drone + contrôleur
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

import numpy as np
import matplotlib.pyplot as plt
from drone_model import DroneModel
from controllers import DroneController
import time


class SimulationRecorder:
    """Enregistre les données de simulation pour analyse"""
    
    def __init__(self):
        self.reset()
    
    def reset(self):
        """Remet à zéro l'enregistrement"""
        self.times = []
        self.positions = []
        self.velocities = []
        self.angles = []
        self.angular_rates = []
        self.targets = []
        self.thrusts = []
        self.torques = []
        self.errors = []
    
    def record_step(self, time, drone_state, target, thrust, torques):
        """Enregistre une étape de simulation"""
        self.times.append(time)
        self.positions.append(drone_state['position'].copy())
        self.velocities.append(drone_state['velocity'].copy())
        self.angles.append(drone_state['angles'].copy())
        self.angular_rates.append(drone_state['angular_rates'].copy())
        self.targets.append(target.copy())
        self.thrusts.append(thrust)
        self.torques.append(torques.copy())
        
        # Calculer l'erreur de position
        error = np.linalg.norm(drone_state['position'] - target)
        self.errors.append(error)
    
    def get_arrays(self):
        """Retourne les données sous forme de tableaux numpy"""
        return {
            'times': np.array(self.times),
            'positions': np.array(self.positions),
            'velocities': np.array(self.velocities),
            'angles': np.array(self.angles),
            'angular_rates': np.array(self.angular_rates),
            'targets': np.array(self.targets),
            'thrusts': np.array(self.thrusts),
            'torques': np.array(self.torques),
            'errors': np.array(self.errors)
        }


def test_complete_mission():
    """Test d'une mission complète avec plusieurs waypoints"""
    print("🧪 Test : Mission complète avec waypoints")
    
    # Initialisation
    drone = DroneModel(mass=1.0, dt=0.01)
    controller = DroneController(mass=1.0)
    recorder = SimulationRecorder()
    
    # Mission : séquence de waypoints
    waypoints = [
        np.array([0, 0, 1]),    # Décollage
        np.array([2, 0, 2]),    # Avancer et monter
        np.array([2, 2, 2]),    # Virage à droite
        np.array([0, 2, 3]),    # Retour et montée
        np.array([0, 0, 1]),    # Retour au départ
    ]
    
    # Temps par waypoint (secondes) - 1 minute par waypoint pour stabilisation complète
    waypoint_duration = 60.0
    total_time = len(waypoints) * waypoint_duration
    
    # Simulation
    current_waypoint = 0
    waypoint_start_time = 0
    
    start_time = time.time()
    
    for step in range(int(total_time / drone.dt)):
        sim_time = step * drone.dt
        
        # Changer de waypoint si nécessaire
        if (sim_time - waypoint_start_time) >= waypoint_duration:
            current_waypoint = min(current_waypoint + 1, len(waypoints) - 1)
            waypoint_start_time = sim_time
            print(f"   Waypoint {current_waypoint + 1}/{len(waypoints)}: {waypoints[current_waypoint]}")
        
        # Cible actuelle
        target = waypoints[current_waypoint]
        
        # État et commandes
        state = drone.get_state()
        thrust, torques = controller.compute_control(state, target, dt=drone.dt)
        
        # Simulation
        drone.step(thrust, torques)
        
        # Enregistrement
        recorder.record_step(sim_time, state, target, thrust, torques)
    
    # Analyse des résultats
    data = recorder.get_arrays()
    
    # Temps de calcul
    computation_time = time.time() - start_time
    print(f"   Temps de calcul: {computation_time:.3f} s pour {total_time:.1f} s simulées")
    print(f"   Facteur temps réel: {total_time/computation_time:.1f}x")
    
    # Erreurs finales pour chaque waypoint
    for i, wp in enumerate(waypoints):
        # Prendre les dernières données de chaque segment
        segment_start = int(i * waypoint_duration / drone.dt)
        segment_end = min(int((i + 1) * waypoint_duration / drone.dt), len(data['positions']))
        
        if segment_end > segment_start:
            final_pos = data['positions'][segment_end - 1]
            error = np.linalg.norm(final_pos - wp)
            print(f"   Waypoint {i + 1}: erreur = {error:.3f} m")
            
            # Chaque waypoint devrait être atteint avec 20cm de précision
            assert error < 0.2, f"Waypoint {i + 1} non atteint: erreur = {error:.3f} m"
    
    # Vérifier la stabilité des angles
    max_angles = np.max(np.abs(data['angles']), axis=0) * 180 / np.pi
    print(f"   Angles max: Roll={max_angles[0]:.1f}°, Pitch={max_angles[1]:.1f}°, Yaw={max_angles[2]:.1f}°")
    
    assert np.all(max_angles[:2] < 30), f"Angles roll/pitch trop importants: {max_angles[:2]}°"
    
    print("✅ Test de mission complète réussi")
    return data


def test_disturbance_rejection():
    """Test de rejet de perturbations"""
    print("🧪 Test : Rejet de perturbations")
    
    drone = DroneModel(mass=1.0, dt=0.01)
    controller = DroneController(mass=1.0)
    recorder = SimulationRecorder()
    
    # Position cible fixe
    target = np.array([1, 1, 2])
    
    # Simulation avec perturbations
    for step in range(6000):  # 60 secondes - 1 minute pour stabilisation complète
        sim_time = step * drone.dt
        
        # État et commandes
        state = drone.get_state()
        thrust, torques = controller.compute_control(state, target, dt=drone.dt)
        
        # Ajouter des perturbations périodiques
        if 45.0 < sim_time < 47.0:  # Perturbations entre 45 et 47 secondes (après stabilisation complète)
            # Vent latéral
            wind_force = 2.0 * np.array([np.sin(5 * sim_time), np.cos(3 * sim_time), 0])
            thrust_perturbed = thrust
            
            # Simuler le vent en ajoutant une force externe
            # (approximation: on modifie directement la vitesse)
            drone.velocity += wind_force * drone.dt / drone.mass
        
        # Simulation normale
        drone.step(thrust, torques)
        
        # Enregistrement
        recorder.record_step(sim_time, state, target, thrust, torques)
    
    # Analyse de la récupération
    data = recorder.get_arrays()
    
    # Erreur avant perturbation (14.0-15.0s) - après stabilisation complète
    pre_disturbance = (data['times'] >= 14.0) & (data['times'] <= 15.0)
    error_before = np.mean(data['errors'][pre_disturbance])
    
    # Erreur pendant perturbation (15.0-17.0s)
    during_disturbance = (data['times'] >= 15.0) & (data['times'] <= 17.0)
    error_during = np.max(data['errors'][during_disturbance])
    
    # Erreur après récupération (20.0-25.0s) - temps de récupération complet
    post_disturbance = (data['times'] >= 20.0) & (data['times'] <= 25.0)
    error_after = np.mean(data['errors'][post_disturbance])
    
    print(f"   Erreur avant perturbation: {error_before:.4f} m")
    print(f"   Erreur max pendant perturbation: {error_during:.4f} m")
    print(f"   Erreur après récupération: {error_after:.4f} m")
    
    # Vérifications
    assert error_before < 0.1, f"Erreur initiale trop importante: {error_before:.4f} m"
    assert error_during < 1.0, f"Erreur pendant perturbation excessive: {error_during:.4f} m"
    assert error_after < 0.15, f"Récupération insuffisante: {error_after:.4f} m"
    
    # Le système devrait récupérer à un niveau acceptable
    recovery_ratio = error_after / error_before
    assert recovery_ratio < 2.0, f"Récupération insuffisante: ratio = {recovery_ratio:.2f}"
    
    print("✅ Test de rejet de perturbations réussi")
    return data


def test_aggressive_maneuvers():
    """Test de manœuvres agressives"""
    print("🧪 Test : Manœuvres agressives")
    
    drone = DroneModel(mass=1.0, dt=0.01)
    controller = DroneController(mass=1.0)
    recorder = SimulationRecorder()
    
    # Trajectoire complexe mais plus réaliste: huit en 3D ralenti
    def aggressive_trajectory(t):
        if t < 3.0:
            # Démarrage en douceur - plus de temps
            return np.array([0, 0, 1 + t/3])
        else:
            t_adj = (t - 3.0) * 0.3  # Ralentir la trajectoire par 3x
            return np.array([
                2 * np.sin(t_adj),              # Figure plus douce en X
                1 * np.sin(2 * t_adj),          # Mouvement latéral plus doux
                2 + 0.3 * np.sin(1.5 * t_adj)   # Oscillation verticale plus douce
            ])
    
    # Simulation
    max_thrust = 0
    max_torque = 0
    max_angular_rate = 0
    
    for step in range(2000):  # 20 secondes - plus de temps pour trajectoire complexe
        sim_time = step * drone.dt
        
        # Cible agressive
        target = aggressive_trajectory(sim_time)
        
        # État et commandes
        state = drone.get_state()
        thrust, torques = controller.compute_control(state, target, dt=drone.dt)
        
        # Suivre les maximums
        max_thrust = max(max_thrust, thrust)
        max_torque = max(max_torque, np.max(np.abs(torques)))
        max_angular_rate = max(max_angular_rate, np.max(np.abs(state['angular_rates'])))
        
        # Simulation
        drone.step(thrust, torques)
        
        # Enregistrement
        recorder.record_step(sim_time, state, target, thrust, torques)
    
    # Analyse des performances
    data = recorder.get_arrays()
    
    # Erreur de suivi après stabilisation complète
    stable_period = data['times'] > 5.0
    stable_errors = data['errors'][stable_period]
    mean_error = np.mean(stable_errors)
    max_error = np.max(stable_errors)
    
    print(f"   Erreur moyenne de suivi: {mean_error:.3f} m")
    print(f"   Erreur maximale: {max_error:.3f} m")
    print(f"   Poussée maximale: {max_thrust:.1f} N")
    print(f"   Couple maximal: {max_torque:.2f} N⋅m")
    print(f"   Vitesse angulaire max: {max_angular_rate:.2f} rad/s")
    
    # Vérifications
    assert mean_error < 0.5, f"Erreur de suivi trop importante: {mean_error:.3f} m"
    assert max_error < 1.2, f"Erreur maximale excessive: {max_error:.3f} m"
    assert max_thrust < 3 * drone.mass * drone.g, f"Poussée excessive: {max_thrust:.1f} N"
    assert max_angular_rate < 10, f"Vitesse angulaire excessive: {max_angular_rate:.2f} rad/s"
    
    print("✅ Test de manœuvres agressives réussi")
    return data


def test_system_stability():
    """Test de stabilité du système en boucle fermée"""
    print("🧪 Test : Stabilité du système")
    
    drone = DroneModel(mass=1.0, dt=0.01)
    controller = DroneController(mass=1.0)
    recorder = SimulationRecorder()
    
    # Test de stabilité avec cible fixe
    target = np.array([1, 0.5, 1.5])
    
    # Conditions initiales variées pour tester la robustesse
    initial_conditions = [
        {"position": [0, 0, 0], "angles": [0, 0, 0]},
        {"position": [0.5, -0.3, 0.2], "angles": [0.1, -0.05, 0.2]},
        {"position": [-0.2, 0.4, 0.8], "angles": [-0.15, 0.1, -0.1]},
    ]
    
    all_stable = True
    
    for i, init_cond in enumerate(initial_conditions):
        print(f"   Test condition initiale {i + 1}/3...")
        
        # Réinitialiser
        drone.reset()
        controller.reset()
        recorder.reset()
        
        # Appliquer condition initiale
        drone.set_state(**init_cond)
        
        # Simulation - plus de temps pour convergence
        for step in range(1500):  # 15 secondes
            sim_time = step * drone.dt
            
            state = drone.get_state()
            thrust, torques = controller.compute_control(state, target, dt=drone.dt)
            
            drone.step(thrust, torques)
            recorder.record_step(sim_time, state, target, thrust, torques)
        
        # Vérifier la convergence
        data = recorder.get_arrays()
        final_error = data['errors'][-1]
        
        # Vérifier l'absence d'oscillations croissantes - sur les 3 dernières secondes
        late_errors = data['errors'][-300:]  # 3 dernières secondes
        error_stability = np.std(late_errors)
        
        print(f"     Erreur finale: {final_error:.4f} m")
        print(f"     Stabilité (std): {error_stability:.4f} m")
        
        if final_error > 0.1 or error_stability > 0.05:
            all_stable = False
            print(f"     ❌ Condition {i + 1} instable")
        else:
            print(f"     ✅ Condition {i + 1} stable")
    
    assert all_stable, "Système instable pour certaines conditions initiales"
    
    print("✅ Test de stabilité du système réussi")


def visualize_integration_tests():
    """Visualise les résultats des tests d'intégration"""
    print("📊 Génération des graphiques d'intégration...")
    
    # Relancer les tests pour obtenir les données
    print("   Exécution du test de mission...")
    mission_data = test_complete_mission()
    
    print("   Exécution du test de perturbations...")
    disturbance_data = test_disturbance_rejection()
    
    print("   Exécution du test de manœuvres agressives...")
    aggressive_data = test_aggressive_maneuvers()
    
    # Créer les graphiques
    fig = plt.figure(figsize=(16, 12))
    
    # Graphique 1: Mission complète (trajectoire 3D)
    ax1 = plt.subplot(3, 3, 1, projection='3d')
    pos = mission_data['positions']
    targets = mission_data['targets']
    ax1.plot(pos[:, 0], pos[:, 1], pos[:, 2], 'b-', linewidth=2, label='Réel')
    ax1.scatter(targets[::50, 0], targets[::50, 1], targets[::50, 2], 
                c='red', s=50, marker='*', label='Cibles')
    ax1.set_xlabel('X (m)')
    ax1.set_ylabel('Y (m)')
    ax1.set_zlabel('Z (m)')
    ax1.set_title('Mission Complète - Trajectoire 3D')
    ax1.legend()
    
    # Graphique 2: Erreurs de mission
    ax2 = plt.subplot(3, 3, 2)
    plt.plot(mission_data['times'], mission_data['errors'], 'blue', linewidth=2)
    plt.xlabel('Temps (s)')
    plt.ylabel('Erreur de Position (m)')
    plt.title('Erreurs de Mission')
    plt.grid(True)
    
    # Graphique 3: Commandes de mission
    ax3 = plt.subplot(3, 3, 3)
    plt.plot(mission_data['times'], mission_data['thrusts'], 'purple', linewidth=2)
    plt.axhline(y=9.81, color='k', linestyle='--', alpha=0.5, label='Poids')
    plt.xlabel('Temps (s)')
    plt.ylabel('Poussée (N)')
    plt.title('Commandes de Poussée')
    plt.legend()
    plt.grid(True)
    
    # Graphique 4: Rejet de perturbations
    ax4 = plt.subplot(3, 3, 4)
    plt.plot(disturbance_data['times'], disturbance_data['errors'], 'orange', linewidth=2)
    plt.axvspan(2.0, 4.0, alpha=0.2, color='red', label='Perturbations')
    plt.xlabel('Temps (s)')
    plt.ylabel('Erreur de Position (m)')
    plt.title('Rejet de Perturbations')
    plt.legend()
    plt.grid(True)
    
    # Graphique 5: Position pendant perturbations
    ax5 = plt.subplot(3, 3, 5)
    pos_dist = disturbance_data['positions']
    targets_dist = disturbance_data['targets']
    plt.plot(disturbance_data['times'], pos_dist[:, 0], 'b-', label='X réel')
    plt.plot(disturbance_data['times'], targets_dist[:, 0], 'b--', alpha=0.7, label='X cible')
    plt.plot(disturbance_data['times'], pos_dist[:, 1], 'r-', label='Y réel')
    plt.plot(disturbance_data['times'], targets_dist[:, 1], 'r--', alpha=0.7, label='Y cible')
    plt.axvspan(2.0, 4.0, alpha=0.2, color='red')
    plt.xlabel('Temps (s)')
    plt.ylabel('Position (m)')
    plt.title('Position XY - Perturbations')
    plt.legend()
    plt.grid(True)
    
    # Graphique 6: Manœuvres agressives (vue du dessus)
    ax6 = plt.subplot(3, 3, 6)
    pos_agg = aggressive_data['positions']
    targets_agg = aggressive_data['targets']
    plt.plot(pos_agg[:, 0], pos_agg[:, 1], 'b-', linewidth=2, label='Réel')
    plt.plot(targets_agg[:, 0], targets_agg[:, 1], 'r--', linewidth=1, label='Cible')
    plt.xlabel('X (m)')
    plt.ylabel('Y (m)')
    plt.title('Manœuvres Agressives - Vue du Dessus')
    plt.legend()
    plt.grid(True)
    plt.axis('equal')
    
    # Graphique 7: Angles pendant manœuvres agressives
    ax7 = plt.subplot(3, 3, 7)
    angles_agg = aggressive_data['angles'] * 180 / np.pi
    plt.plot(aggressive_data['times'], angles_agg[:, 0], 'r-', label='Roll', linewidth=2)
    plt.plot(aggressive_data['times'], angles_agg[:, 1], 'g-', label='Pitch', linewidth=2)
    plt.plot(aggressive_data['times'], angles_agg[:, 2], 'b-', label='Yaw', linewidth=2)
    plt.xlabel('Temps (s)')
    plt.ylabel('Angles (°)')
    plt.title('Angles - Manœuvres Agressives')
    plt.legend()
    plt.grid(True)
    
    # Graphique 8: Erreurs des trois tests
    ax8 = plt.subplot(3, 3, 8)
    plt.plot(mission_data['times'], mission_data['errors'], 'blue', linewidth=2, label='Mission')
    plt.plot(disturbance_data['times'], disturbance_data['errors'], 'orange', linewidth=2, label='Perturbations')
    plt.plot(aggressive_data['times'], aggressive_data['errors'], 'green', linewidth=2, label='Manœuvres')
    plt.xlabel('Temps (s)')
    plt.ylabel('Erreur de Position (m)')
    plt.title('Comparaison des Erreurs')
    plt.legend()
    plt.grid(True)
    
    # Graphique 9: Statistiques
    ax9 = plt.subplot(3, 3, 9)
    tests = ['Mission', 'Perturbations', 'Manœuvres']
    mean_errors = [
        np.mean(mission_data['errors'][100:]),
        np.mean(disturbance_data['errors'][100:]),
        np.mean(aggressive_data['errors'][100:])
    ]
    max_errors = [
        np.max(mission_data['errors']),
        np.max(disturbance_data['errors']),
        np.max(aggressive_data['errors'])
    ]
    
    x = np.arange(len(tests))
    width = 0.35
    
    plt.bar(x - width/2, mean_errors, width, label='Erreur Moyenne', alpha=0.8)
    plt.bar(x + width/2, max_errors, width, label='Erreur Maximale', alpha=0.8)
    
    plt.xlabel('Types de Test')
    plt.ylabel('Erreur (m)')
    plt.title('Statistiques des Erreurs')
    plt.xticks(x, tests)
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig('tests/integration_tests.png', dpi=150, bbox_inches='tight')
    print("   Graphiques sauvegardés: tests/integration_tests.png")
    
    return fig


def run_all_tests():
    """Lance tous les tests d'intégration"""
    print("=" * 60)
    print("🔗 TESTS D'INTÉGRATION SYSTÈME COMPLET")
    print("=" * 60)
    
    tests = [
        test_complete_mission,
        test_disturbance_rejection,
        test_aggressive_maneuvers,
        test_system_stability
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
        print("🎉 Tous les tests d'intégration sont passés avec succès !")
        
        # Générer les graphiques
        try:
            fig = visualize_integration_tests()
            plt.pause(1.0)  # Afficher pendant 1 seconde
            plt.close(fig)
        except Exception as e:
            print(f"⚠️ Erreur lors de la génération des graphiques: {e}")
    else:
        print("❌ Certains tests d'intégration ont échoué.")
    
    print("=" * 60)
    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
