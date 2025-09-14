#!/usr/bin/env python3
"""
Test spécifique pour diagnostiquer la stabilité du suivi de waypoints
Identifie les causes de divergence et teste des corrections
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

import numpy as np
import pytest
import matplotlib.pyplot as plt

from src.core.drone_model import DroneModel
from src.core.controllers_robust_offsets import DroneControllerRobust, PIDController


@pytest.mark.integration
def test_waypoint_stability():
    """Test de stabilité du suivi de waypoints avec diagnostic détaillé"""
    print("🔍 TEST DE STABILITÉ DU SUIVI DE WAYPOINTS")
    print("=" * 50)
    
    # Configuration de test
    drone = DroneModel(mass=0.390, dt=0.01)
    controller = DroneControllerRobust(mass=0.390)
    
    # Waypoints simples pour test
    waypoints = [
        [0, 0, 1],      # Décollage
        [2, 0, 1.5],    # Avancer
        [2, 2, 1.5],    # Virage
        [0, 2, 1],      # Retour
        [0, 0, 1]       # Atterrissage
    ]
    
    # Données de diagnostic
    times = []
    positions = []
    velocities = []
    angles = []
    targets = []
    errors = []
    thrusts = []
    torques_list = []
    
    current_waypoint_idx = 0
    waypoint_start_time = 0
    waypoint_time = 2.0
    
    print("🎬 Simulation de diagnostic en cours...")
    
    # Simulation avec diagnostic
    for step in range(1000):  # 10 secondes
        sim_time = step * drone.dt
        
        # Changer de waypoint
        if (sim_time - waypoint_start_time) >= waypoint_time:
            if current_waypoint_idx < len(waypoints) - 1:
                current_waypoint_idx += 1
                waypoint_start_time = sim_time
                print(f"   🔄 Changement vers waypoint {current_waypoint_idx + 1}: {waypoints[current_waypoint_idx]}")
        
        # Waypoint actuel
        current_waypoint = waypoints[min(current_waypoint_idx, len(waypoints) - 1)]
        
        # État et contrôle
        state = drone.get_state()
        cmd = controller.compute_control(
            state, current_waypoint, target_yaw=0.0, dt=drone.dt
        )
        
        # Vérifier la stabilité avant d'appliquer
        position = state.translation.to_array()
        velocity = state.velocity.to_array()
        angles_current = state.rotation.to_euler_rpy()
        
        # Détecter la divergence
        if np.any(np.abs(position) > 100) or np.any(np.abs(velocity) > 50) or np.any(np.abs(angles_current) > np.pi):
            print(f"   ⚠️ DIVERGENCE DÉTECTÉE à t={sim_time:.2f}s!")
            print(f"      Position: {position}")
            print(f"      Vitesse: {velocity}")
            print(f"      Angles: {angles_current}")
            print(f"      Poussée: {cmd.thrust}")
            print(f"      Rates: p={cmd.rates.p:.2f}, q={cmd.rates.q:.2f}, r={cmd.rates.r:.2f}")
            break
        
        # Appliquer les commandes
        drone.step(cmd.thrust, cmd.rates)
        
        # Enregistrer
        times.append(sim_time)
        positions.append(position.copy())
        velocities.append(velocity.copy())
        angles.append(np.array(angles_current))
        targets.append(np.array(current_waypoint))
        errors.append(np.linalg.norm(position - current_waypoint))
        thrusts.append(cmd.thrust)
        torques_list.append(cmd.rates.to_array())
        
        # Afficher les problèmes potentiels
        if step % 100 == 0:  # Toutes les secondes
            error = errors[-1]
            if error > 10:
                print(f"   ⚠️ Erreur élevée à t={sim_time:.1f}s: {error:.2f}m")
                print(f"      Position: {position}")
                print(f"      Cible: {current_waypoint}")
    
    # Convertir en arrays
    times = np.array(times)
    positions = np.array(positions)
    velocities = np.array(velocities)
    angles = np.array(angles)
    targets = np.array(targets)
    errors = np.array(errors)
    thrusts = np.array(thrusts)
    torques_list = np.array(torques_list)
    
    # Analyse des résultats
    print(f"\n📊 ANALYSE DES RÉSULTATS:")
    print(f"   - Durée simulée: {times[-1]:.1f}s")
    print(f"   - Erreur moyenne: {np.mean(errors):.3f}m")
    print(f"   - Erreur maximale: {np.max(errors):.3f}m")
    print(f"   - Erreur finale: {errors[-1]:.3f}m")
    print(f"   - Waypoints traités: {current_waypoint_idx + 1}/{len(waypoints)}")
    
    # Détecter les instabilités
    if np.max(errors) > 50:
        print("   ❌ DIVERGENCE SÉVÈRE détectée!")
    elif np.max(errors) > 20:
        print("   ⚠️ Instabilité modérée détectée")
    elif np.max(errors) > 10:
        print("   ⚠️ Instabilité légère détectée")
    else:
        print("   ✅ Système stable")
    
    # Analyser les causes
    print(f"\n🔍 DIAGNOSTIC:")
    
    # 1. Analyse des vitesses
    max_velocity = np.max(np.linalg.norm(velocities, axis=1))
    print(f"   - Vitesse maximale: {max_velocity:.2f} m/s")
    if max_velocity > 20:
        print("      ⚠️ Vitesses trop élevées - possible instabilité")
    
    # 2. Analyse des angles
    max_angles = np.max(np.abs(angles), axis=0)
    print(f"   - Angles maximaux: Roll={np.degrees(max_angles[0]):.1f}°, Pitch={np.degrees(max_angles[1]):.1f}°, Yaw={np.degrees(max_angles[2]):.1f}°")
    if np.any(max_angles > np.pi/4):  # 45°
        print("      ⚠️ Angles trop élevés - possible instabilité")
    
    # 3. Analyse des commandes
    max_thrust = np.max(thrusts)
    min_thrust = np.min(thrusts)
    print(f"   - Poussée: min={min_thrust:.2f}N, max={max_thrust:.2f}N")
    if max_thrust > 25 or min_thrust < 0:
        print("      ⚠️ Poussée hors limites - possible instabilité")
    
    max_rates = np.max(np.abs(torques_list), axis=0)
    print(f"   - Rates maximaux: Roll={max_rates[0]:.2f}rad/s, Pitch={max_rates[1]:.2f}rad/s, Yaw={max_rates[2]:.2f}rad/s")
    
    # 4. Analyse temporelle
    if len(errors) > 100:
        recent_errors = errors[-100:]  # Dernières 100 mesures
        error_trend = np.polyfit(range(len(recent_errors)), recent_errors, 1)[0]
        print(f"   - Tendance d'erreur récente: {error_trend:.4f} m/step")
        if error_trend > 0.1:
            print("      ⚠️ Erreur croissante - divergence en cours")
        elif error_trend < -0.01:
            print("      ✅ Erreur décroissante - convergence")
        else:
            print("      ⚠️ Erreur stable mais élevée")
    
    return {
        'times': times,
        'positions': positions,
        'errors': errors,
        'max_error': np.max(errors),
        'mean_error': np.mean(errors),
        'final_error': errors[-1] if len(errors) > 0 else 0,
        'diverged': np.max(errors) > 50
    }


@pytest.mark.integration
def test_improved_controller():
    """Test avec un contrôleur amélioré"""
    print("\n🔧 TEST AVEC CONTRÔLEUR AMÉLIORÉ")
    print("=" * 40)
    
    # Créer un contrôleur avec des gains plus conservateurs
    drone = DroneModel(mass=0.390, dt=0.01)
    
    # Contrôleur temporaire avec gains ajustés
    from src.core.controllers_robust_offsets import DroneControllerRobust, PIDController
    
    # Contrôleur de position plus conservateur
    pos_x_controller = PIDController(kp=0.2, ki=0.01, kd=0.1, output_limit=1.0)
    pos_y_controller = PIDController(kp=0.2, ki=0.01, kd=0.1, output_limit=1.0)
    pos_z_controller = PIDController(kp=0.4, ki=0.02, kd=0.15, output_limit=2.0)
    
    # Contrôleur de vitesse plus conservateur
    vel_x_controller = PIDController(kp=0.3, ki=0.0, kd=0.1, output_limit=1.5)
    vel_y_controller = PIDController(kp=0.3, ki=0.0, kd=0.1, output_limit=1.5)
    vel_z_controller = PIDController(kp=0.6, ki=0.05, kd=0.15, output_limit=2.5)
    
    # Contrôleur d'attitude plus conservateur
    roll_controller = PIDController(kp=1.5, ki=0.0, kd=0.4, output_limit=1.5)
    pitch_controller = PIDController(kp=1.5, ki=0.0, kd=0.4, output_limit=1.5)
    yaw_controller = PIDController(kp=1.0, ki=0.0, kd=0.2, output_limit=1.0)
    
    # Waypoints plus simples
    waypoints = [
        [0, 0, 1],      # Décollage
        [1, 0, 1.2],    # Avancer doucement
        [1, 1, 1.2],    # Virage doux
        [0, 1, 1],      # Retour doux
        [0, 0, 1]       # Atterrissage
    ]
    
    # Simulation avec contrôleur amélioré
    times = []
    positions = []
    errors = []
    
    current_waypoint_idx = 0
    waypoint_start_time = 0
    waypoint_time = 3.0  # Plus de temps par waypoint
    
    for step in range(1000):
        sim_time = step * drone.dt
        
        # Changer de waypoint
        if (sim_time - waypoint_start_time) >= waypoint_time:
            if current_waypoint_idx < len(waypoints) - 1:
                current_waypoint_idx += 1
                waypoint_start_time = sim_time
        
        current_waypoint = waypoints[min(current_waypoint_idx, len(waypoints) - 1)]
        state = drone.get_state()
        
        # Calcul manuel des commandes avec gains conservateurs
        pos_error = current_waypoint - state.translation.to_array()
        vel_error = -state.velocity.to_array()  # Vitesse cible = 0
        
        # Contrôle de position
        acc_x_desired = pos_x_controller.update(pos_error[0], dt=drone.dt)
        acc_y_desired = pos_y_controller.update(pos_error[1], dt=drone.dt)
        acc_z_desired = pos_z_controller.update(pos_error[2], dt=drone.dt)
        
        # Contrôle de vitesse
        acc_x_desired += vel_x_controller.update(vel_error[0], dt=drone.dt)
        acc_y_desired += vel_y_controller.update(vel_error[1], dt=drone.dt)
        acc_z_desired += vel_z_controller.update(vel_error[2], dt=drone.dt)
        
        # Calcul des angles désirés (très conservateurs)
        roll_desired = np.clip(acc_y_desired / drone.g, -0.2, 0.2)  # ±11.5°
        pitch_desired = np.clip(-acc_x_desired / drone.g, -0.2, 0.2)  # ±11.5°
        yaw_desired = 0.0
        
        # Contrôle d'attitude
        angle_error = np.array([roll_desired, pitch_desired, yaw_desired]) - state.rotation.to_euler_rpy()
        angular_rate_error = -state.angular_velocity.to_array()
        
        roll_torque = roll_controller.update(angle_error[0], dt=drone.dt)
        pitch_torque = pitch_controller.update(angle_error[1], dt=drone.dt)
        yaw_torque = yaw_controller.update(angle_error[2], dt=drone.dt)
        
        # Ajouter le contrôle de vitesse angulaire
        roll_torque += 0.3 * angular_rate_error[0]
        pitch_torque += 0.3 * angular_rate_error[1]
        yaw_torque += 0.2 * angular_rate_error[2]
        
        # Calcul de la poussée
        thrust = drone.mass * (drone.g + acc_z_desired)
        thrust = np.clip(thrust, 0.5 * drone.mass * drone.g, 2.0 * drone.mass * drone.g)
        
        torques = np.array([roll_torque, pitch_torque, yaw_torque])
        
        # Appliquer
        drone.step(thrust, torques)
        
        # Enregistrer
        times.append(sim_time)
        positions.append(state.translation.to_array().copy())
        errors.append(np.linalg.norm(state.translation.to_array() - current_waypoint))
        
        # Vérifier la divergence
        if np.any(np.abs(state.translation.to_array()) > 50):
            print(f"   ⚠️ Divergence détectée à t={sim_time:.2f}s")
            break
    
    # Résultats
    times = np.array(times)
    positions = np.array(positions)
    errors = np.array(errors)
    
    print(f"   - Erreur moyenne: {np.mean(errors):.3f}m")
    print(f"   - Erreur maximale: {np.max(errors):.3f}m")
    print(f"   - Erreur finale: {errors[-1]:.3f}m")
    
    if np.max(errors) < 10:
        print("   ✅ Contrôleur amélioré stable!")
    else:
        print("   ⚠️ Contrôleur amélioré encore instable")
    
    return {
        'times': times,
        'positions': positions,
        'errors': errors,
        'max_error': np.max(errors),
        'mean_error': np.mean(errors)
    }


def main():
    """Fonction principale"""
    print("🔍 DIAGNOSTIC DE STABILITÉ DU SYSTÈME DRONE")
    print("=" * 60)
    
    # Test 1: Diagnostic du contrôleur actuel
    results1 = test_waypoint_stability()
    
    # Test 2: Test avec contrôleur amélioré
    results2 = test_improved_controller()
    
    # Comparaison
    print(f"\n📊 COMPARAISON DES RÉSULTATS:")
    print(f"   Contrôleur actuel: erreur max={results1['max_error']:.2f}m, moyenne={results1['mean_error']:.2f}m")
    print(f"   Contrôleur amélioré: erreur max={results2['max_error']:.2f}m, moyenne={results2['mean_error']:.2f}m")
    
    improvement = (results1['max_error'] - results2['max_error']) / results1['max_error'] * 100
    print(f"   Amélioration: {improvement:.1f}%")
    
    if improvement > 50:
        print("   🎉 Amélioration significative!")
    elif improvement > 20:
        print("   ✅ Amélioration modérée")
    else:
        print("   ⚠️ Amélioration limitée")
    
    print("\n🎯 RECOMMANDATIONS:")
    if results1['diverged']:
        print("   ❌ Le contrôleur actuel diverge - gains trop agressifs")
        print("   🔧 Utiliser des gains plus conservateurs")
        print("   📏 Réduire les limites de sortie")
        print("   ⏱️ Augmenter le temps par waypoint")
    
    if results2['max_error'] < 10:
        print("   ✅ Le contrôleur amélioré est stable")
        print("   🔧 Intégrer ces gains dans le système principal")
    
    print("\n🎉 Diagnostic terminé!")


if __name__ == "__main__":
    main()
