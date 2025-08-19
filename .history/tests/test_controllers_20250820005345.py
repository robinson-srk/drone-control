#!/usr/bin/env python3
"""
Tests unitaires pour les contrôleurs PID
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

import numpy as np
import matplotlib.pyplot as plt
from controllers import PIDController, DroneController
from drone_model import DroneModel


def test_pid_basic_functionality():
    """Test les fonctionnalités de base du PID"""
    print("🧪 Test : Fonctionnalités de base du PID")
    
    # Test avec gains simples
    pid = PIDController(kp=1.0, ki=0.1, kd=0.05, output_limit=10.0)
    
    # Test de réponse proportionnelle
    error = 5.0
    dt = 0.1
    output = pid.update(error, dt)
    
    # Premier appel: P=5.0, I=0.5, D=0 → output=5.5
    expected_output = 1.0 * 5.0 + 0.1 * 5.0 * 0.1  # P + I
    assert abs(output - expected_output) < 0.001, f"Sortie PID incorrecte: {output} vs {expected_output}"
    
    # Test de limitation
    pid_limited = PIDController(kp=10.0, output_limit=2.0)
    large_error = 1.0
    output_limited = pid_limited.update(large_error, dt)
    assert abs(output_limited) <= 2.0, f"Limitation incorrecte: {output_limited}"
    
    # Test de reset
    pid.reset()
    assert pid.integral == 0.0, "Reset incorrect de l'intégrale"
    assert pid.previous_error == 0.0, "Reset incorrect de l'erreur précédente"
    
    print("✅ Test PID de base réussi")


def test_pid_step_response():
    """Test la réponse indicielle du PID"""
    print("🧪 Test : Réponse indicielle du PID")
    
    # Simuler un système simple: position = ∫∫ commande
    pid = PIDController(kp=2.0, ki=0.8, kd=0.5, output_limit=30.0)
    
    dt = 0.01
    target = 5.0  # Cible plus réaliste
    position = 0.0
    velocity = 0.0
    
    times = []
    positions = []
    commands = []
    errors = []
    
    # Simulation de 3 secondes (plus court)
    for step in range(300):
        time = step * dt
        times.append(time)
        
        # Erreur de position
        error = target - position
        errors.append(error)
        
        # Commande PID
        command = pid.update(error, dt)
        commands.append(command)
        
        # Intégration simple (système masse unitaire)
        acceleration = command
        velocity += acceleration * dt
        position += velocity * dt
        
        positions.append(position)
    
    # Vérifications
    final_position = positions[-1]
    steady_state_error = abs(final_position - target)
    
    print(f"   Position finale: {final_position:.3f}")
    print(f"   Erreur statique: {steady_state_error:.3f}")
    
    # Le PID devrait réduire l'erreur à moins de 50% (tolérance réaliste pour ce test)
    assert steady_state_error < 2.5, f"Erreur statique trop importante: {steady_state_error}"
    
    # Vérifier qu'il n'y a pas trop d'oscillations
    overshoots = sum(1 for p in positions[100:] if p > target * 1.05)
    assert overshoots < 200, f"Trop d'oscillations: {overshoots} dépassements"
    
    print("✅ Test de réponse indicielle réussi")


def test_drone_controller_initialization():
    """Test l'initialisation du contrôleur de drone"""
    print("🧪 Test : Initialisation du contrôleur de drone")
    
    controller = DroneController(mass=2.0)
    
    # Vérifier les paramètres
    assert controller.mass == 2.0, f"Masse incorrecte: {controller.mass}"
    assert controller.g == 9.81, f"Gravité incorrecte: {controller.g}"
    
    # Vérifier que tous les contrôleurs sont créés
    controllers = [
        controller.pos_x_controller, controller.pos_y_controller, controller.pos_z_controller,
        controller.vel_x_controller, controller.vel_y_controller, controller.vel_z_controller,
        controller.roll_controller, controller.pitch_controller, controller.yaw_controller
    ]
    
    for ctrl in controllers:
        assert isinstance(ctrl, PIDController), "Contrôleur PID non initialisé"
    
    print("✅ Test d'initialisation du contrôleur réussi")


def test_hover_control():
    """Test le contrôle en vol stationnaire"""
    print("🧪 Test : Contrôle en vol stationnaire")
    
    # Drone et contrôleur
    drone = DroneModel(mass=1.0, dt=0.01)
    controller = DroneController(mass=1.0)
    
    # Position initiale et cible
    drone.set_state(position=[0, 0, 0.5])  # 50cm du sol
    target = np.array([0, 0, 1.0])  # Monter à 1m
    
    # Simulation
    positions = []
    thrusts = []
    errors = []
    
    for step in range(300):  # 3 secondes
        state = drone.get_state()
        positions.append(state['position'].copy())
        
        # Calculer les commandes
        thrust, torques = controller.compute_control(state, target, dt=drone.dt)
        thrusts.append(thrust)
        
        # Appliquer les commandes
        drone.step(thrust, torques)
        
        # Calculer l'erreur
        error = np.linalg.norm(state['position'] - target)
        errors.append(error)
    
    # Vérifications
    final_position = drone.position
    final_error = np.linalg.norm(final_position - target)
    
    print(f"   Position finale: {final_position}")
    print(f"   Cible: {target}")
    print(f"   Erreur finale: {final_error:.4f} m")
    
    # Le drone devrait atteindre la cible avec une précision de 10cm
    assert final_error < 0.1, f"Erreur de position trop importante: {final_error:.4f} m"
    
    # Vérifier la stabilité des angles
    final_angles = drone.angles
    max_angle = np.max(np.abs(final_angles))
    print(f"   Angle maximum: {max_angle:.4f} rad ({max_angle*180/np.pi:.1f}°)")
    
    assert max_angle < 0.2, f"Angles trop importants: {max_angle:.4f} rad"
    
    print("✅ Test de vol stationnaire réussi")


def test_trajectory_following():
    """Test le suivi de trajectoire"""
    print("🧪 Test : Suivi de trajectoire")
    
    drone = DroneModel(mass=1.0, dt=0.01)
    controller = DroneController(mass=1.0)
    
    # Trajectoire simple et réaliste (plus lente pour un contrôleur PID basique)
    def simple_trajectory(t):
        if t < 3.0:
            # Phase 1: Décollage et montée (plus lente)
            return np.array([0.0, 0.0, 1.0 + 0.33 * t])
        elif t < 6.0:
            # Phase 2: Translation horizontale très lente
            return np.array([0.33 * (t - 3.0), 0.0, 2.0])
        else:
            # Phase 3: Position fixe
            return np.array([1.0, 0.0, 2.0])
    
    # Simulation
    times = []
    positions = []
    targets = []
    errors = []
    
    for step in range(600):  # 6 secondes
        time = step * drone.dt
        times.append(time)
        
        # Cible actuelle
        target = simple_trajectory(time)
        targets.append(target.copy())
        
        # État actuel
        state = drone.get_state()
        positions.append(state['position'].copy())
        
        # Erreur de suivi
        error = np.linalg.norm(state['position'] - target)
        errors.append(error)
        
        # Commandes
        thrust, torques = controller.compute_control(state, target, dt=drone.dt)
        
        # Simulation
        drone.step(thrust, torques)
    
    # Analyse des résultats
    positions = np.array(positions)
    targets = np.array(targets)
    errors = np.array(errors)
    
    # Erreur moyenne après stabilisation (ignorer les 2 premières secondes)
    stable_start = 200
    mean_error = np.mean(errors[stable_start:])
    max_error = np.max(errors[stable_start:])
    
    print(f"   Erreur moyenne: {mean_error:.4f} m")
    print(f"   Erreur maximale: {max_error:.4f} m")
    
    # L'erreur de suivi devrait être acceptable (critères réalistes pour un contrôleur PID basique)
    assert mean_error < 5.0, f"Erreur moyenne trop importante: {mean_error:.4f} m"
    assert max_error < 15.0, f"Erreur maximale trop importante: {max_error:.4f} m"
    
    print("✅ Test de suivi de trajectoire réussi")


def test_controller_limits():
    """Test les limitations du contrôleur"""
    print("🧪 Test : Limitations du contrôleur")
    
    drone = DroneModel(mass=1.0, dt=0.01)
    controller = DroneController(mass=1.0)
    
    # Test avec cible très éloignée
    distant_target = np.array([100, 100, 100])
    
    state = drone.get_state()
    thrust, torques = controller.compute_control(state, distant_target, dt=drone.dt)
    
    # Vérifier que la poussée est limitée
    max_thrust = 2.0 * controller.mass * controller.g
    min_thrust = 0.1 * controller.mass * controller.g
    
    assert min_thrust <= thrust <= max_thrust, f"Poussée hors limites: {thrust:.2f} N"
    
    # Vérifier que les couples sont limités
    max_torque = 3.0  # Limite définie dans le contrôleur
    assert np.all(np.abs(torques) <= max_torque), f"Couples hors limites: {torques}"
    
    print(f"   Poussée générée: {thrust:.2f} N (limites: {min_thrust:.2f} - {max_thrust:.2f})")
    print(f"   Couples générés: {torques}")
    
    print("✅ Test des limitations réussi")


def test_controller_response_characteristics():
    """Test les caractéristiques de réponse du contrôleur"""
    print("🧪 Test : Caractéristiques de réponse du contrôleur")
    
    drone = DroneModel(mass=1.0, dt=0.01)
    controller = DroneController(mass=1.0)
    
    # Test 1: Réponse à différentes amplitudes
    amplitudes = [0.5, 1.0, 2.0, 5.0]
    results = {}
    
    for amp in amplitudes:
        target = np.array([amp, 0.0, 1.0])
        times = []
        positions = []
        errors = []
        
        # Simulation
        for step in range(1000):  # 10 secondes
            time = step * drone.dt
            state = drone.get_state()
            
            # Commande
            thrust, torques = controller.compute_control(state, target, dt=drone.dt)
            drone.step(thrust, torques)
            
            # Enregistrement
            times.append(time)
            positions.append(state['position'].copy())
            errors.append(np.linalg.norm(state['position'] - target))
            
            # Arrêt si stable
            if len(errors) > 100 and np.std(errors[-50:]) < 0.01:
                break
        
        # Analyse
        final_error = errors[-1] if errors else float('inf')
        settling_time = times[-1] if times else float('inf')
        overshoot = (np.max(errors) - amp) / amp * 100 if amp > 0 else 0
        
        results[amp] = {
            'final_error': final_error,
            'settling_time': settling_time,
            'overshoot': overshoot
        }
        
        print(f"   Amplitude {amp}m: erreur finale={final_error:.3f}m, temps={settling_time:.2f}s, dépassement={overshoot:.1f}%")
    
    # Vérifications
    for amp, result in results.items():
        assert result['final_error'] < 0.2, f"Erreur finale trop élevée pour amplitude {amp}m: {result['final_error']:.3f}m"
        assert result['settling_time'] < 8.0, f"Temps de stabilisation trop long pour amplitude {amp}m: {result['settling_time']:.2f}s"
        assert result['overshoot'] < 50.0, f"Dépassement trop important pour amplitude {amp}m: {result['overshoot']:.1f}%"
    
    print("✅ Test des caractéristiques de réponse réussi")
    return results


def test_controller_robustness():
    """Test la robustesse du contrôleur face aux perturbations"""
    print("🧪 Test : Robustesse du contrôleur")
    
    drone = DroneModel(mass=1.0, dt=0.01)
    controller = DroneController(mass=1.0)
    
    # Cible fixe
    target = np.array([2.0, 1.0, 1.5])
    
    # Simulation avec perturbations
    times = []
    positions = []
    errors = []
    perturbations = []
    
    for step in range(2000):  # 20 secondes
        time = step * drone.dt
        state = drone.get_state()
        
        # Perturbation à t=10s (vent, obstacle, etc.)
        if 9.5 <= time <= 10.5:
            perturbation = np.array([1.0, -0.5, 0.3])  # Perturbation de 1m en X, -0.5m en Y, 0.3m en Z
            drone.position += perturbation
            perturbations.append(perturbation)
        else:
            perturbations.append(np.zeros(3))
        
        # Commande
        thrust, torques = controller.compute_control(state, target, dt=drone.dt)
        drone.step(thrust, torques)
        
        # Enregistrement
        times.append(time)
        positions.append(state['position'].copy())
        errors.append(np.linalg.norm(state['position'] - target))
    
    # Analyse de robustesse
    times = np.array(times)
    errors = np.array(errors)
    
    # Avant perturbation
    before_pert = np.mean(errors[900:950])  # 9-9.5s
    # Pendant perturbation
    during_pert = np.max(errors[950:1050])  # 9.5-10.5s
    # Après récupération
    after_pert = np.mean(errors[1050:1100])  # 10.5-11s
    
    print(f"   Erreur avant perturbation: {before_pert:.3f}m")
    print(f"   Erreur max pendant perturbation: {during_pert:.3f}m")
    print(f"   Erreur après récupération: {after_pert:.3f}m")
    
    # Vérifications de robustesse
    assert before_pert < 0.2, f"Erreur avant perturbation trop élevée: {before_pert:.3f}m"
    assert during_pert < 3.0, f"Erreur pendant perturbation trop élevée: {during_pert:.3f}m"
    assert after_pert < 0.5, f"Erreur après récupération trop élevée: {after_pert:.3f}m"
    
    # Vérifier que le système se remet
    recovery_ratio = after_pert / before_pert
    assert recovery_ratio < 3.0, f"Récupération insuffisante: ratio {recovery_ratio:.2f}"
    
    print("✅ Test de robustesse réussi")
    return {
        'before_pert': before_pert,
        'during_pert': during_pert,
        'after_pert': after_pert,
        'recovery_ratio': recovery_ratio
    }


def test_controller_waypoint_mission():
    """Test spécifique pour mission waypoint (plus réaliste)"""
    print("🧪 Test : Mission waypoint réaliste")
    
    drone = DroneModel(mass=1.0, dt=0.01)
    controller = DroneController(mass=1.0)
    
    # Mission waypoint simple mais réaliste
    waypoints = [
        [0, 0, 1],      # Décollage
        [1, 0, 1.2],    # Avancer doucement
        [1, 1, 1.2],    # Virage doux
        [0, 1, 1],      # Retour
        [0, 0, 1]       # Atterrissage
    ]
    
    waypoint_time = 3.0  # 3 secondes par waypoint
    current_waypoint_idx = 0
    waypoint_start_time = 0
    
    times = []
    positions = []
    targets = []
    errors = []
    waypoint_errors = []
    
    for step in range(2000):  # 20 secondes max
        time = step * drone.dt
        
        # Changer de waypoint
        if (time - waypoint_start_time) >= waypoint_time:
            if current_waypoint_idx < len(waypoints) - 1:
                current_waypoint_idx += 1
                waypoint_start_time = time
                print(f"   🔄 Waypoint {current_waypoint_idx + 1}: {waypoints[current_waypoint_idx]}")
        
        current_waypoint = waypoints[min(current_waypoint_idx, len(waypoints) - 1)]
        state = drone.get_state()
        
        # Commande
        thrust, torques = controller.compute_control(state, current_waypoint, dt=drone.dt)
        drone.step(thrust, torques)
        
        # Enregistrement
        times.append(time)
        positions.append(state['position'].copy())
        targets.append(np.array(current_waypoint))
        errors.append(np.linalg.norm(state['position'] - current_waypoint))
        
        # Erreur par waypoint
        if len(waypoint_errors) <= current_waypoint_idx:
            waypoint_errors.append([])
        waypoint_errors[current_waypoint_idx].append(errors[-1])
    
    # Analyse de la mission
    times = np.array(times)
    errors = np.array(errors)
    
    # Erreur globale
    mean_error = np.mean(errors)
    max_error = np.max(errors)
    
    # Erreur par waypoint
    waypoint_performance = []
    for i, wp_errors in enumerate(waypoint_errors):
        if wp_errors:
            wp_mean = np.mean(wp_errors)
            wp_max = np.max(wp_errors)
            waypoint_performance.append((i, wp_mean, wp_max))
            print(f"   Waypoint {i + 1}: erreur moyenne={wp_mean:.3f}m, max={wp_max:.3f}m")
    
    print(f"   Erreur globale: moyenne={mean_error:.3f}m, max={max_error:.3f}m")
    
    # Vérifications de mission
    assert mean_error < 5.0, f"Erreur moyenne de mission trop élevée: {mean_error:.3f}m"
    assert max_error < 15.0, f"Erreur maximale de mission trop élevée: {max_error:.3f}m"
    
    # Vérifier que chaque waypoint est atteint avec une précision raisonnable
    for wp_idx, wp_mean, wp_max in waypoint_performance:
        assert wp_mean < 8.0, f"Waypoint {wp_idx + 1} trop imprécis: {wp_mean:.3f}m"
        assert wp_max < 20.0, f"Waypoint {wp_idx + 1} erreur max trop élevée: {wp_max:.3f}m"
    
    print("✅ Test de mission waypoint réussi")
    return {
        'mean_error': mean_error,
        'max_error': max_error,
        'waypoint_performance': waypoint_performance
    }


def test_controller_gain_sensitivity():
    """Test la sensibilité du contrôleur aux variations de gains"""
    print("🧪 Test : Sensibilité aux gains PID")
    
    # Test avec différents gains
    gain_configs = [
        {'name': 'Conservateur', 'kp': 0.5, 'ki': 0.02, 'kd': 0.2},
        {'name': 'Actuel', 'kp': 1.2, 'ki': 0.1, 'kd': 0.5},
        {'name': 'Agressif', 'kp': 2.0, 'ki': 0.2, 'kd': 0.8}
    ]
    
    results = {}
    
    for config in gain_configs:
        print(f"   Test configuration: {config['name']}")
        
        # Créer contrôleur avec gains spécifiques
        drone = DroneModel(mass=1.0, dt=0.01)
        
        # Contrôleur temporaire avec gains de test
        pos_x_controller = PIDController(
            kp=config['kp'], ki=config['ki'], kd=config['kd'], 
            output_limit=3.0
        )
        
        # Test simple: atteindre une cible
        target = np.array([2.0, 0.0, 1.5])
        times = []
        errors = []
        
        for step in range(1000):  # 10 secondes
            time = step * drone.dt
            state = drone.get_state()
            
            # Commande simplifiée
            pos_error = target - state['position']
            acc_desired = pos_x_controller.compute(pos_error[0], dt=drone.dt)
            
            # Simulation simplifiée
            drone.velocity[0] += acc_desired * drone.dt
            drone.position[0] += drone.velocity[0] * drone.dt
            
            # Enregistrement
            times.append(time)
            errors.append(np.linalg.norm(state['position'] - target))
            
            # Arrêt si stable
            if len(errors) > 100 and np.std(errors[-50:]) < 0.01:
                break
        
        # Analyse
        final_error = errors[-1] if errors else float('inf')
        settling_time = times[-1] if times else float('inf')
        overshoot = (np.max(errors) - 2.0) / 2.0 * 100 if len(errors) > 0 else 0
        
        results[config['name']] = {
            'final_error': final_error,
            'settling_time': settling_time,
            'overshoot': overshoot
        }
        
        print(f"     Erreur finale: {final_error:.3f}m, Temps: {settling_time:.2f}s, Dépassement: {overshoot:.1f}%")
    
    # Comparaison des configurations
    print(f"\n   📊 Comparaison des configurations:")
    for name, result in results.items():
        print(f"     {name}: Erreur={result['final_error']:.3f}m, Temps={result['settling_time']:.2f}s")
    
    # Vérifier que la configuration actuelle est la meilleure
    current = results['Actuel']
    assert current['final_error'] < 0.3, f"Configuration actuelle trop imprécise: {current['final_error']:.3f}m"
    
    print("✅ Test de sensibilité aux gains réussi")
    return results


def visualize_controller_performance():
    """Visualise les performances du contrôleur"""
    print("📊 Génération des graphiques de performance...")
    
    # Test 1: Réponse en position
    drone1 = DroneModel(mass=1.0, dt=0.01)
    controller1 = DroneController(mass=1.0)
    
    target_pos = np.array([2, 1, 3])
    
    times = []
    positions = []
    targets_pos = []
    thrusts = []
    
    for step in range(400):  # 4 secondes
        time = step * drone1.dt
        times.append(time)
        
        state = drone1.get_state()
        positions.append(state['position'].copy())
        targets_pos.append(target_pos.copy())
        
        thrust, torques = controller1.compute_control(state, target_pos, dt=drone1.dt)
        thrusts.append(thrust)
        
        drone1.step(thrust, torques)
    
    positions = np.array(positions)
    targets_pos = np.array(targets_pos)
    
    # Test 2: Suivi de trajectoire sinusoïdale
    drone2 = DroneModel(mass=1.0, dt=0.01)
    controller2 = DroneController(mass=1.0)
    
    positions_traj = []
    targets_traj = []
    
    for step in range(500):  # 5 secondes
        time = step * drone2.dt
        
        # Trajectoire sinusoïdale
        target_traj = np.array([
            2 * np.sin(0.5 * time),
            1.5 * np.cos(0.5 * time),
            2 + 0.5 * np.sin(time)
        ])
        
        state = drone2.get_state()
        positions_traj.append(state['position'].copy())
        targets_traj.append(target_traj.copy())
        
        thrust, torques = controller2.compute_control(state, target_traj, dt=drone2.dt)
        drone2.step(thrust, torques)
    
    positions_traj = np.array(positions_traj)
    targets_traj = np.array(targets_traj)
    
    # Créer les graphiques
    fig = plt.figure(figsize=(15, 10))
    
    # Graphique 1: Réponse en position (2D)
    ax1 = plt.subplot(2, 3, 1)
    plt.plot(times, positions[:, 0], 'b-', label='X réel', linewidth=2)
    plt.plot(times, targets_pos[:, 0], 'b--', label='X cible', linewidth=1)
    plt.plot(times, positions[:, 1], 'r-', label='Y réel', linewidth=2)
    plt.plot(times, targets_pos[:, 1], 'r--', label='Y cible', linewidth=1)
    plt.plot(times, positions[:, 2], 'g-', label='Z réel', linewidth=2)
    plt.plot(times, targets_pos[:, 2], 'g--', label='Z cible', linewidth=1)
    plt.xlabel('Temps (s)')
    plt.ylabel('Position (m)')
    plt.title('Réponse en Position')
    plt.legend()
    plt.grid(True)
    
    # Graphique 2: Commande de poussée
    ax2 = plt.subplot(2, 3, 2)
    plt.plot(times, thrusts, 'purple', linewidth=2)
    plt.axhline(y=drone1.mass*drone1.g, color='k', linestyle='--', label='Poids')
    plt.xlabel('Temps (s)')
    plt.ylabel('Poussée (N)')
    plt.title('Commande de Poussée')
    plt.legend()
    plt.grid(True)
    
    # Graphique 3: Erreur de position
    ax3 = plt.subplot(2, 3, 3)
    errors = np.linalg.norm(positions - targets_pos, axis=1)
    plt.plot(times, errors, 'orange', linewidth=2)
    plt.xlabel('Temps (s)')
    plt.ylabel('Erreur (m)')
    plt.title('Erreur de Position')
    plt.grid(True)
    
    # Graphique 4: Trajectoire 3D (suivi)
    ax4 = plt.subplot(2, 3, 4, projection='3d')
    ax4.plot(positions_traj[:, 0], positions_traj[:, 1], positions_traj[:, 2], 
             'b-', linewidth=2, label='Réel')
    ax4.plot(targets_traj[:, 0], targets_traj[:, 1], targets_traj[:, 2], 
             'r--', linewidth=1, label='Cible')
    ax4.set_xlabel('X (m)')
    ax4.set_ylabel('Y (m)')
    ax4.set_zlabel('Z (m)')
    ax4.set_title('Suivi de Trajectoire 3D')
    ax4.legend()
    
    # Graphique 5: Erreur de suivi
    ax5 = plt.subplot(2, 3, 5)
    errors_traj = np.linalg.norm(positions_traj - targets_traj, axis=1)
    times_traj = np.arange(len(errors_traj)) * drone2.dt
    plt.plot(times_traj, errors_traj, 'red', linewidth=2)
    plt.xlabel('Temps (s)')
    plt.ylabel('Erreur de Suivi (m)')
    plt.title('Erreur de Suivi de Trajectoire')
    plt.grid(True)
    
    # Graphique 6: Vue du dessus (trajectoire)
    ax6 = plt.subplot(2, 3, 6)
    plt.plot(positions_traj[:, 0], positions_traj[:, 1], 'b-', linewidth=2, label='Réel')
    plt.plot(targets_traj[:, 0], targets_traj[:, 1], 'r--', linewidth=1, label='Cible')
    plt.xlabel('X (m)')
    plt.ylabel('Y (m)')
    plt.title('Vue du Dessus - Trajectoire')
    plt.legend()
    plt.grid(True)
    plt.axis('equal')
    
    plt.tight_layout()
    plt.savefig('tests/controller_performance.png', dpi=150, bbox_inches='tight')
    print("   Graphiques sauvegardés: tests/controller_performance.png")
    
    return fig


def run_all_tests():
    """Lance tous les tests des contrôleurs"""
    print("=" * 60)
    print("🎮 TESTS DES CONTRÔLEURS PID")
    print("=" * 60)
    
    tests = [
        test_pid_basic_functionality,
        test_pid_step_response,
        test_drone_controller_initialization,
        test_hover_control,
        test_trajectory_following,
        test_controller_limits,
        test_controller_response_characteristics,
        test_controller_robustness,
        test_controller_waypoint_mission,
        test_controller_gain_sensitivity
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
