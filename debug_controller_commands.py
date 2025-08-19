#!/usr/bin/env python3
"""
Analyse détaillée des commandes du contrôleur
Vérifie la cohérence des directions et des signes
"""

import numpy as np
import matplotlib.pyplot as plt
from src.drone_model import DroneModel
from src.controllers import DroneController

def analyze_controller_commands():
    """Analyse détaillée des commandes du contrôleur"""
    print("🔍 ANALYSE DÉTAILLÉE DES COMMANDES DU CONTRÔLEUR")
    print("=" * 60)
    
    # Test simple: mouvement vers l'avant
    drone = DroneModel(mass=1.0, dt=0.01)
    controller = DroneController(mass=1.0)
    
    # Position initiale stable
    drone.set_state(position=[0, 0, 1.0], velocity=[0, 0, 0], angles=[0, 0, 0])
    target = np.array([1.0, 0, 1.0])  # 1m vers l'avant
    
    print(f"🎯 OBJECTIF:")
    print(f"   Position initiale: [0, 0, 1]")
    print(f"   Position cible: [1, 0, 1]")
    print(f"   Mouvement requis: +1m vers l'avant (axe X)")
    
    # Simulation détaillée sur les premiers pas
    times = []
    positions = []
    velocities = []
    angles = []
    thrusts = []
    torques_list = []
    
    # Variables de contrôle détaillées
    position_errors = []
    velocity_errors = []
    desired_accelerations = []
    desired_angles = []
    angle_errors = []
    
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
        print(f"  -> X positif = besoin d'aller vers l'avant: {pos_error[0]:.4f}")
        
        # 2. Commandes du contrôleur
        thrust, torques = controller.compute_control(state, target, dt=drone.dt)
        
        # 3. Analyser les commandes PID internes
        # Accéder aux contrôleurs PID internes
        pos_x_cmd = controller.pos_x_controller.update(pos_error[0], dt=drone.dt)
        vel_x_cmd = controller.vel_x_controller.update(state['velocity'][0], dt=drone.dt)
        
        print(f"Commande PID position X: {pos_x_cmd:.4f}")
        print(f"Commande PID vitesse X: {vel_x_cmd:.4f}")
        print(f"Poussée générée: {thrust:.4f} N")
        print(f"Couples générés: [{torques[0]:.4f}, {torques[1]:.4f}, {torques[2]:.4f}]")
        
        # 4. Vérification de cohérence
        if pos_error[0] > 0:  # Besoin d'aller vers l'avant
            if torques[1] > 0:  # Pitch positif = nez vers le haut = recul
                print(f"  ⚠️  PROBLÈME: Erreur X+ mais pitch+ (devrait être pitch-)")
            else:
                print(f"  ✅ OK: Erreur X+ et pitch- (correct)")
        
        # Appliquer les commandes
        drone.step(thrust, torques)
        
        # Enregistrement
        times.append(time)
        positions.append(state['position'].copy())
        velocities.append(state['velocity'].copy())
        angles.append(state['angles'].copy())
        thrusts.append(thrust)
        torques_list.append(torques.copy())
        position_errors.append(pos_error.copy())
        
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
        position_errors.append((target - state['position']).copy())
    
    # Conversion en arrays
    times = np.array(times)
    positions = np.array(positions)
    velocities = np.array(velocities)
    angles = np.array(angles)
    thrusts = np.array(thrusts)
    torques_list = np.array(torques_list)
    position_errors = np.array(position_errors)
    
    # Analyse des résultats
    print(f"\n📈 RÉSULTATS APRÈS 1 SECONDE:")
    print("=" * 40)
    print(f"Position finale: [{positions[-1, 0]:.4f}, {positions[-1, 1]:.4f}, {positions[-1, 2]:.4f}]")
    print(f"Vitesse finale: [{velocities[-1, 0]:.4f}, {velocities[-1, 1]:.4f}, {velocities[-1, 2]:.4f}]")
    print(f"Angles finaux (degrés): [{np.rad2deg(angles[-1, 0]):.2f}, {np.rad2deg(angles[-1, 1]):.2f}, {np.rad2deg(angles[-1, 2]):.2f}]")
    
    if positions[-1, 0] < 0:
        print(f"  ❌ PROBLÈME: Le drone va vers l'arrière au lieu d'aller vers l'avant!")
    elif positions[-1, 0] > 0.1:
        print(f"  ✅ OK: Le drone va vers l'avant comme attendu")
    else:
        print(f"  ⚠️  Le drone ne bouge presque pas")
    
    # Générer les graphiques d'analyse
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))
    
    # Graphique 1: Position X et erreur
    ax1.plot(times, positions[:, 0], 'b-', label='Position X réelle', linewidth=2)
    ax1.axhline(y=1.0, color='r', linestyle='--', label='Cible X (1m)')
    ax1.axhline(y=0.0, color='g', linestyle='--', alpha=0.5, label='Position initiale')
    ax1.set_xlabel('Temps (s)')
    ax1.set_ylabel('Position X (m)')
    ax1.set_title('Position X - Direction du mouvement')
    ax1.legend()
    ax1.grid(True)
    
    # Graphique 2: Vitesse X
    ax2.plot(times, velocities[:, 0], 'g-', label='Vitesse X', linewidth=2)
    ax2.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
    ax2.set_xlabel('Temps (s)')
    ax2.set_ylabel('Vitesse X (m/s)')
    ax2.set_title('Vitesse X - Sens du mouvement')
    ax2.legend()
    ax2.grid(True)
    
    # Graphique 3: Angle de pitch (contrôle du mouvement avant/arrière)
    ax3.plot(times, np.rad2deg(angles[:, 1]), 'r-', label='Angle Pitch', linewidth=2)
    ax3.axhline(y=0, color='gray', linestyle='--', alpha=0.5, label='Neutre')
    ax3.set_xlabel('Temps (s)')
    ax3.set_ylabel('Angle Pitch (degrés)')
    ax3.set_title('Angle Pitch - Contrôle avant/arrière')
    ax3.legend()
    ax3.grid(True)
    
    # Graphique 4: Couple de pitch (commande)
    ax4.plot(times, torques_list[:, 1], 'm-', label='Couple Pitch', linewidth=2)
    ax4.axhline(y=0, color='gray', linestyle='--', alpha=0.5, label='Neutre')
    ax4.set_xlabel('Temps (s)')
    ax4.set_ylabel('Couple Pitch (N.m)')
    ax4.set_title('Couple Pitch - Commande de direction')
    ax4.legend()
    ax4.grid(True)
    
    plt.tight_layout()
    plt.savefig('tests/controller_command_analysis.png', dpi=150, bbox_inches='tight')
    print(f"\n📊 Graphiques sauvegardés: tests/controller_command_analysis.png")
    
    plt.pause(2.0)
    plt.close(fig)
    
    return {
        'final_position': positions[-1],
        'final_velocity': velocities[-1],
        'final_angles': angles[-1],
        'moves_forward': positions[-1, 0] > 0.1,
        'moves_backward': positions[-1, 0] < -0.1
    }

if __name__ == "__main__":
    results = analyze_controller_commands()
    
    print(f"\n🎯 DIAGNOSTIC:")
    if results['moves_backward']:
        print("❌ Le contrôleur fait aller le drone vers l'ARRIÈRE au lieu de l'avant")
        print("   Problème probable: signe inversé dans le calcul du pitch")
    elif results['moves_forward']:
        print("✅ Le contrôleur fait aller le drone vers l'AVANT comme attendu")
    else:
        print("⚠️  Le contrôleur ne génère pas assez de mouvement")
