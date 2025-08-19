#!/usr/bin/env python3
"""
Debug du contrôle du roll (mouvement gauche/droite)
Analyse pourquoi le drone diverge sur l'axe Y
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import matplotlib.pyplot as plt
from src.drone_model import DroneModel
from src.controllers import DroneController

def debug_roll_control():
    """Debug du contrôle du roll étape par étape"""
    print("🔍 DEBUG DU CONTRÔLE DU ROLL (MOUVEMENT GAUCHE/DROITE)")
    print("=" * 60)
    
    # Test simple: mouvement vers la droite
    drone = DroneModel(mass=1.0, dt=0.01)
    controller = DroneController(mass=1.0)
    drone.set_state(position=[0, 0, 1.0], velocity=[0, 0, 0], angles=[0, 0, 0])
    target = np.array([0, 1.0, 1.0])  # 1m vers la droite
    
    print(f"🎯 OBJECTIF:")
    print(f"   Position initiale: [0, 0, 1]")
    print(f"   Position cible: [0, 1, 1]")
    print(f"   Mouvement requis: +1m vers la droite (axe Y)")
    
    # Simulation détaillée sur les premiers pas
    times = []
    positions = []
    velocities = []
    angles = []
    thrusts = []
    torques_list = []
    
    print(f"\n📊 ANALYSE DES PREMIERS PAS DE SIMULATION:")
    print("=" * 50)
    
    for step in range(100):  # Analyser les 100 premiers pas (1 seconde)
        time = step * drone.dt
        state = drone.get_state()
        
        # ANALYSER LE CONTRÔLEUR ÉTAPE PAR ÉTAPE
        print(f"\n--- ÉTAPE {step} (t={time:.2f}s) ---")
        print(f"Position actuelle: [{state['position'][0]:.4f}, {state['position'][1]:.4f}, {state['position'][2]:.4f}]")
        print(f"Vitesse actuelle: [{state['velocity'][0]:.4f}, {state['velocity'][1]:.4f}, {state['velocity'][2]:.4f}]")
        
        # 1. Erreur de position
        pos_error = target - state['position']
        print(f"Erreur de position: [{pos_error[0]:.4f}, {pos_error[1]:.4f}, {pos_error[2]:.4f}]")
        print(f"  -> Y positif = besoin d'aller vers la droite: {pos_error[1]:.4f}")
        
        # 2. Commandes du contrôleur
        thrust, torques = controller.compute_control(state, target, dt=drone.dt)
        
        # 3. Analyser les commandes PID internes
        pos_y_cmd = controller.pos_y_controller.update(pos_error[1], dt=drone.dt)
        vel_y_cmd = controller.vel_y_controller.update(state['velocity'][1], dt=drone.dt)
        
        print(f"Commande PID position Y: {pos_y_cmd:.4f}")
        print(f"Commande PID vitesse Y: {vel_y_cmd:.4f}")
        print(f"Poussée générée: {thrust:.4f} N")
        print(f"Couples générés: [{torques[0]:.4f}, {torques[1]:.4f}, {torques[2]:.4f}]")
        
        # 4. Vérification de cohérence
        if pos_error[1] > 0:  # Besoin d'aller vers la droite
            if torques[0] > 0:  # Roll positif = inclinaison droite = mouvement droite
                print(f"  ✅ OK: Erreur Y+ et roll+ (correct)")
            else:
                print(f"  ⚠️  PROBLÈME: Erreur Y+ mais roll- (devrait être roll+)")
        
        # Appliquer les commandes
        drone.step(thrust, torques)
        
        # Enregistrement
        times.append(time)
        positions.append(state['position'].copy())
        velocities.append(state['velocity'].copy())
        angles.append(state['angles'].copy())
        thrusts.append(thrust)
        torques_list.append(torques.copy())
        
        # Arrêter l'analyse détaillée après les 5 premiers pas
        if step >= 4:
            print(f"\n... (analyse détaillée arrêtée, simulation continue)")
            break
    
    # Continuer la simulation sans log détaillé
    for step in range(5, 100):
        time = step * drone.dt
        state = drone.get_state()
        thrust, torques = controller.compute_control(state, target, dt=drone.dt)
        drone.step(thrust, torques)
        
        times.append(time)
        positions.append(state['position'].copy())
        velocities.append(state['velocity'].copy())
        angles.append(state['angles'].copy())
        thrusts.append(thrust)
        torques_list.append(torques.copy())
    
    # Conversion en arrays
    times = np.array(times)
    positions = np.array(positions)
    velocities = np.array(velocities)
    angles = np.array(angles)
    thrusts = np.array(thrusts)
    torques_list = np.array(torques_list)
    
    # Analyse des résultats
    print(f"\n📈 RÉSULTATS APRÈS 1 SECONDE:")
    print("=" * 40)
    print(f"Position finale: [{positions[-1, 0]:.4f}, {positions[-1, 1]:.4f}, {positions[-1, 2]:.4f}]")
    print(f"Vitesse finale: [{velocities[-1, 0]:.4f}, {velocities[-1, 1]:.4f}, {velocities[-1, 2]:.4f}]")
    print(f"Angles finaux (degrés): [{np.rad2deg(angles[-1, 0]):.2f}, {np.rad2deg(angles[-1, 1]):.2f}, {np.rad2deg(angles[-1, 2]):.2f}]")
    
    if positions[-1, 1] < 0:
        print(f"  ❌ PROBLÈME: Le drone va vers la GAUCHE au lieu d'aller vers la DROITE!")
    elif positions[-1, 1] > 0.1:
        print(f"  ✅ OK: Le drone va vers la droite comme attendu")
    else:
        print(f"  ⚠️  Le drone ne bouge presque pas")
    
    # Générer les graphiques d'analyse
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))
    
    # Graphique 1: Position Y (latérale)
    ax1.plot(times, positions[:, 1], 'g-', label='Position Y réelle', linewidth=2)
    ax1.axhline(y=1.0, color='r', linestyle='--', label='Cible Y (1m)')
    ax1.axhline(y=0.0, color='g', linestyle='--', alpha=0.5, label='Position initiale')
    ax1.set_xlabel('Temps (s)')
    ax1.set_ylabel('Position Y (m)')
    ax1.set_title('Position Y - Mouvement latéral')
    ax1.legend()
    ax1.grid(True)
    
    # Graphique 2: Vitesse Y
    ax2.plot(times, velocities[:, 1], 'g-', label='Vitesse Y', linewidth=2)
    ax2.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
    ax2.set_xlabel('Temps (s)')
    ax2.set_ylabel('Vitesse Y (m/s)')
    ax2.set_title('Vitesse Y - Sens du mouvement latéral')
    ax2.legend()
    ax2.grid(True)
    
    # Graphique 3: Angle de roll (contrôle du mouvement gauche/droite)
    ax3.plot(times, np.rad2deg(angles[:, 0]), 'r-', label='Angle Roll', linewidth=2)
    ax3.axhline(y=0, color='gray', linestyle='--', alpha=0.5, label='Neutre')
    ax3.set_xlabel('Temps (s)')
    ax3.set_ylabel('Angle Roll (degrés)')
    ax3.set_title('Angle Roll - Contrôle gauche/droite')
    ax3.legend()
    ax3.grid(True)
    
    # Graphique 4: Couple de roll (commande)
    ax4.plot(times, torques_list[:, 0], 'm-', label='Couple Roll', linewidth=2)
    ax4.axhline(y=0, color='gray', linestyle='--', alpha=0.5, label='Neutre')
    ax4.set_xlabel('Temps (s)')
    ax4.set_ylabel('Couple Roll (N.m)')
    ax4.set_title('Couple Roll - Commande de direction latérale')
    ax4.legend()
    ax4.grid(True)
    
    plt.tight_layout()
    plt.savefig('tests/roll_control_debug.png', dpi=150, bbox_inches='tight')
    print(f"\n📊 Graphiques sauvegardés: tests/roll_control_debug.png")
    
    plt.pause(2.0)
    plt.close(fig)
    
    return {
        'final_position': positions[-1],
        'final_velocity': velocities[-1],
        'final_angles': angles[-1],
        'moves_right': positions[-1, 1] > 0.1,
        'moves_left': positions[-1, 1] < -0.1
    }

def test_roll_physics():
    """Test de la physique du roll (comme pour le pitch)"""
    print("\n🧪 TEST DE LA PHYSIQUE DU ROLL")
    print("=" * 40)
    
    # Test: Roll positif doit faire aller vers la droite
    drone = DroneModel(mass=1.0, dt=0.01)
    drone.set_state(position=[0, 0, 1], velocity=[0, 0, 0], angles=[0.1, 0, 0])  # Roll 0.1 rad ≈ 5.7°
    
    print(f"Angle initial: roll={np.rad2deg(drone.angles[0]):.1f}°, pitch={np.rad2deg(drone.angles[1]):.1f}°, yaw={np.rad2deg(drone.angles[2]):.1f}°")
    print(f"Position initiale: [{drone.position[0]:.4f}, {drone.position[1]:.4f}, {drone.position[2]:.4f}]")
    
    # Simuler avec poussée constante et angle fixe
    times = []
    positions = []
    velocities = []
    
    for step in range(100):  # 1 seconde
        time = step * drone.dt
        
        # Force constante vers le haut pour maintenir l'altitude + effet du roll
        thrust = 9.81  # Compenser la gravité
        torques = [0, 0, 0]  # Pas de couple, garder l'angle fixe
        
        drone.step(thrust, torques)
        
        times.append(time)
        positions.append(drone.position.copy())
        velocities.append(drone.velocity.copy())
    
    times = np.array(times)
    positions = np.array(positions)
    velocities = np.array(velocities)
    
    print(f"Position finale: [{positions[-1, 0]:.4f}, {positions[-1, 1]:.4f}, {positions[-1, 2]:.4f}]")
    print(f"Vitesse finale: [{velocities[-1, 1]:.4f}, {velocities[-1, 1]:.4f}, {velocities[-1, 2]:.4f}]")
    
    if positions[-1, 1] > 0:
        print("✅ CORRECT: Roll positif → mouvement vers la droite (Y positif)")
    else:
        print("❌ PROBLÈME: Roll positif → mouvement vers la gauche (Y négatif)")
        print("   Le modèle de drone a un problème de signe avec le roll!")
    
    return positions[-1, 1] > 0

if __name__ == "__main__":
    print("🔍 DEBUG COMPLET DU CONTRÔLE DU ROLL")
    print("=" * 50)
    
    # Test 1: Debug du contrôleur
    results = debug_roll_control()
    
    # Test 2: Physique du roll
    roll_physics_ok = test_roll_physics()
    
    print(f"\n🎯 DIAGNOSTIC FINAL:")
    if results['moves_left']:
        print("❌ Le contrôleur fait aller le drone vers la GAUCHE au lieu de la droite")
        if not roll_physics_ok:
            print("   Problème probable: signe inversé dans le calcul du roll (matrice de rotation)")
        else:
            print("   Problème probable: logique du contrôleur pour le roll")
    elif results['moves_right']:
        print("✅ Le contrôleur fait aller le drone vers la DROITE comme attendu")
    else:
        print("⚠️  Le contrôleur ne génère pas assez de mouvement latéral")
