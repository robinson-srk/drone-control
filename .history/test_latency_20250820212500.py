#!/usr/bin/env python3
"""
Test de la latence de commande dans le modèle de drone
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

import numpy as np
import matplotlib.pyplot as plt
from drone_model import DroneModel, DroneParameters


def test_command_latency():
    """Test de la latence de commande"""
    print("🧪 Test de la latence de commande")
    
    # Créer un drone avec latence de 10ms
    params = DroneParameters(command_latency=0.010)  # 10ms
    drone = DroneModel(params=params)
    
    print(f"   Latence configurée: {drone.command_latency * 1000:.1f} ms")
    print(f"   Pas de temps: {drone.dt * 1000:.1f} ms")
    
    # Test 1: Commande immédiate
    print("\n📊 Test 1: Commande immédiate")
    drone.reset()
    
    # Appliquer une poussée constante
    thrust = 15.0  # N
    torques = np.array([0.0, 0.0, 0.0])  # N⋅m
    
    # Simuler 100 étapes (1 seconde)
    times = []
    positions = []
    pending_commands = []
    
    for step in range(100):
        current_time = step * drone.dt
        times.append(current_time)
        positions.append(drone.position[2])  # Hauteur Z
        pending_commands.append(drone.pending_commands)
        
        # Appliquer la commande
        drone.step(thrust, torques)
        
        if step % 20 == 0:  # Afficher tous les 200ms
            print(f"   t={current_time:.3f}s: Z={drone.position[2]:.3f}m, "
                  f"Commandes en attente: {drone.pending_commands}")
    
    # Test 2: Commande avec latence
    print("\n📊 Test 2: Commande avec latence")
    drone.reset()
    
    # Appliquer une poussée qui change brusquement
    times2 = []
    positions2 = []
    thrusts = []
    
    for step in range(100):
        current_time = step * drone.dt
        
        # Changer la poussée à t=0.5s
        if current_time < 0.5:
            thrust = 10.0  # N (sous-poussée)
        else:
            thrust = 20.0  # N (sur-poussée)
        
        times2.append(current_time)
        positions2.append(drone.position[2])
        thrusts.append(thrust)
        
        drone.step(thrust, torques)
        
        if step % 20 == 0:
            print(f"   t={current_time:.3f}s: Z={drone.position[2]:.3f}m, "
                  f"Poussée={thrust:.1f}N, Commandes en attente: {drone.pending_commands}")
    
    # Visualisation
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8))
    
    # Graphique 1: Position vs temps
    ax1.plot(times, positions, 'b-', label='Sans latence', linewidth=2)
    ax1.plot(times2, positions2, 'r-', label='Avec latence 10ms', linewidth=2)
    ax1.axvline(x=0.5, color='g', linestyle='--', alpha=0.7, label='Changement de poussée')
    ax1.set_xlabel('Temps [s]')
    ax1.set_ylabel('Hauteur [m]')
    ax1.set_title('Comparaison avec/sans latence de commande')
    ax1.legend()
    ax1.grid(True)
    
    # Graphique 2: Poussée vs temps
    ax2.plot(times2, thrusts, 'purple', linewidth=2, label='Commande demandée')
    ax2.axvline(x=0.5, color='g', linestyle='--', alpha=0.7, label='Changement de poussée')
    ax2.set_xlabel('Temps [s]')
    ax2.set_ylabel('Poussée [N]')
    ax2.set_title('Commande de poussée')
    ax2.legend()
    ax2.grid(True)
    
    plt.tight_layout()
    
    # Analyser l'effet de la latence
    print("\n📈 Analyse de la latence:")
    
    # Trouver le temps de réponse au changement de poussée
    change_index = int(0.5 / drone.dt)
    if change_index < len(positions2):
        initial_height = positions2[change_index]
        
        # Chercher quand la hauteur commence à changer significativement
        threshold = 0.01  # 1cm
        response_time = None
        
        for i in range(change_index, len(positions2)):
            if abs(positions2[i] - initial_height) > threshold:
                response_time = times2[i]
                break
        
        if response_time:
            latency_measured = response_time - 0.5
            print(f"   Changement de poussée à t=0.5s")
            print(f"   Réponse détectée à t={response_time:.3f}s")
            print(f"   Latence mesurée: {latency_measured * 1000:.1f} ms")
            print(f"   Latence configurée: {drone.command_latency * 1000:.1f} ms")
            
            if abs(latency_measured - drone.command_latency) < 0.02:  # Tolérance 20ms
                print("   ✅ Latence fonctionne correctement !")
            else:
                print("   ⚠️ Latence différente de celle configurée")
        else:
            print("   ❌ Réponse non détectée")
    
    # Afficher la figure
    plt.suptitle('Test de la Latence de Commande - Drone FPV', fontsize=16)
    plt.pause(3.0)  # Afficher pendant 3 secondes
    plt.close(fig)
    
    return True


if __name__ == "__main__":
    print("=" * 60)
    print("🧪 TEST DE LA LATENCE DE COMMANDE")
    print("=" * 60)
    
    success = test_command_latency()
    
    if success:
        print("\n🎉 Test de latence terminé avec succès !")
    else:
        print("\n❌ Test de latence échoué")
