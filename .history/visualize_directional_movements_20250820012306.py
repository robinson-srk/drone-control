#!/usr/bin/env python3
"""
Visualisation des mouvements directionnels du drone
Montre tous les tests de direction dans un graphique 3D
"""

import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.drone_model import DroneModel
from src.controllers import DroneController

def simulate_directional_movement(start_pos, target, duration=8.0):
    """Simule un mouvement directionnel et retourne la trajectoire"""
    drone = DroneModel(mass=1.0, dt=0.01)
    controller = DroneController(mass=1.0)
    drone.set_state(position=start_pos)
    
    steps = int(duration / drone.dt)
    positions = []
    
    for step in range(steps):
        state = drone.get_state()
        thrust, torques = controller.compute_control(state, target, dt=drone.dt)
        drone.step(thrust, torques)
        positions.append(state['position'].copy())
    
    return np.array(positions)

def create_directional_visualization():
    """Crée la visualisation 3D de tous les mouvements directionnels"""
    print("🎨 CRÉATION DE LA VISUALISATION 3D DES MOUVEMENTS DIRECTIONNELS")
    print("=" * 70)
    
    # Définir tous les tests de mouvement
    movements = [
        # (position_départ, position_cible, couleur, nom, durée)
        ([0, 0, 1.0], [1.0, 0, 1.0], 'red', 'Avant (X+)', 8.0),
        ([0, 0, 1.0], [-1.0, 0, 1.0], 'blue', 'Arrière (X-)', 8.0),
        ([0, 0, 1.0], [0, -1.0, 1.0], 'green', 'Gauche (Y-)', 8.0),
        ([0, 0, 1.0], [0, 1.0, 1.0], 'orange', 'Droite (Y+)', 8.0),
        ([0, 0, 1.0], [0, 0, 2.0], 'purple', 'Haut (Z+)', 8.0),
        ([0, 0, 2.0], [0, 0, 1.0], 'brown', 'Bas (Z-)', 8.0),
        ([0, 0, 1.0], [1.0, 1.0, 1.0], 'magenta', 'Diagonal (X+, Y+)', 10.0),
        ([0, 0, 1.0], [-1.0, -1.0, 1.0], 'cyan', 'Diagonal (X-, Y-)', 10.0),
    ]
    
    # Créer la figure 3D
    fig = plt.figure(figsize=(16, 12))
    ax = fig.add_subplot(111, projection='3d')
    
    # Point de départ central
    ax.scatter([0], [0], [1.0], color='black', s=100, marker='o', label='Point de départ')
    
    # Simuler et tracer chaque mouvement
    all_trajectories = []
    all_targets = []
    
    for start_pos, target, color, name, duration in movements:
        print(f"   🚁 Simulating: {name}")
        
        # Simuler le mouvement
        trajectory = simulate_directional_movement(start_pos, target, duration)
        all_trajectories.append(trajectory)
        all_targets.append(target)
        
        # Tracer la trajectoire
        ax.plot(trajectory[:, 0], trajectory[:, 1], trajectory[:, 2], 
                color=color, linewidth=2, label=name)
        
        # Marquer la cible
        ax.scatter([target[0]], [target[1]], [target[2]], 
                   color=color, s=80, marker='^', alpha=0.8)
    
    # Configuration du graphique
    ax.set_xlabel('Position X (m) - Avant/Arrière')
    ax.set_ylabel('Position Y (m) - Gauche/Droite')
    ax.set_zlabel('Position Z (m) - Haut/Bas')
    ax.set_title('🚁 Tests de Mouvement Directionnel du Drone\nAprès correction de la matrice de rotation', 
                 fontsize=14, fontweight='bold')
    
    # Limites des axes
    ax.set_xlim(-1.5, 1.5)
    ax.set_ylim(-1.5, 1.5)
    ax.set_zlim(0.5, 2.5)
    
    # Grille et légende
    ax.grid(True, alpha=0.3)
    ax.legend(bbox_to_anchor=(1.15, 1), loc='upper left')
    
    # Ajouter des annotations pour les axes
    ax.text(1.5, 0, 1.0, 'AVANT', fontsize=12, fontweight='bold', color='red')
    ax.text(-1.5, 0, 1.0, 'ARRIÈRE', fontsize=12, fontweight='bold', color='blue')
    ax.text(0, -1.5, 1.0, 'GAUCHE', fontsize=12, fontweight='bold', color='green')
    ax.text(0, 1.5, 1.0, 'DROITE', fontsize=12, fontweight='bold', color='orange')
    ax.text(0, 0, 2.5, 'HAUT', fontsize=12, fontweight='bold', color='purple')
    ax.text(0, 0, 0.5, 'BAS', fontsize=12, fontweight='bold', color='brown')
    
    plt.tight_layout()
    
    # Sauvegarder
    plt.savefig('tests/directional_movements_3d.png', dpi=150, bbox_inches='tight')
    print(f"   ✅ Image 3D sauvegardée: tests/directional_movements_3d.png")
    
    # Créer aussi un graphique 2D (vue du dessus)
    fig2, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 8))
    
    # Vue du dessus (XY)
    for i, (start_pos, target, color, name, duration) in enumerate(movements):
        trajectory = all_trajectories[i]
        ax1.plot(trajectory[:, 0], trajectory[:, 1], color=color, linewidth=2, label=name)
        ax1.scatter([target[0]], [target[1]], color=color, s=80, marker='^', alpha=0.8)
    
    ax1.scatter([0], [0], color='black', s=100, marker='o', label='Départ')
    ax1.set_xlabel('Position X (m) - Avant/Arrière')
    ax1.set_ylabel('Position Y (m) - Gauche/Droite')
    ax1.set_title('Vue du dessus (XY) - Mouvements horizontaux')
    ax1.grid(True, alpha=0.3)
    ax1.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
    ax1.set_xlim(-1.5, 1.5)
    ax1.set_ylim(-1.5, 1.5)
    ax1.axis('equal')
    
    # Vue de profil (XZ)
    for i, (start_pos, target, color, name, duration) in enumerate(movements):
        trajectory = all_trajectories[i]
        ax2.plot(trajectory[:, 0], trajectory[:, 2], color=color, linewidth=2, label=name)
        ax2.scatter([target[0]], [target[2]], color=color, s=80, marker='^', alpha=0.8)
    
    ax2.scatter([0], [1.0], color='black', s=100, marker='o', label='Départ')
    ax2.set_xlabel('Position X (m) - Avant/Arrière')
    ax2.set_ylabel('Position Z (m) - Haut/Bas')
    ax2.set_title('Vue de profil (XZ) - Mouvements avant/arrière et vertical')
    ax2.grid(True, alpha=0.3)
    ax2.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
    ax2.set_xlim(-1.5, 1.5)
    ax2.set_ylim(0.5, 2.5)
    
    plt.tight_layout()
    plt.savefig('tests/directional_movements_2d.png', dpi=150, bbox_inches='tight')
    print(f"   ✅ Images 2D sauvegardées: tests/directional_movements_2d.png")
    
    # Affichage et fermeture
    plt.pause(3.0)
    plt.close(fig)
    plt.close(fig2)
    
    # Analyse des performances
    print(f"\n📊 ANALYSE DES PERFORMANCES DIRECTIONNELLES:")
    print("=" * 50)
    
    for i, (start_pos, target, color, name, duration) in enumerate(movements):
        trajectory = all_trajectories[i]
        final_pos = trajectory[-1]
        final_error = np.linalg.norm(final_pos - target)
        
        # Vérifier la direction
        expected_direction = target - np.array(start_pos)
        actual_direction = final_pos - np.array(start_pos)
        
        if np.linalg.norm(expected_direction) > 0.01:
            expected_unit = expected_direction / np.linalg.norm(expected_direction)
            actual_unit = actual_direction / np.linalg.norm(actual_direction)
            direction_accuracy = np.dot(expected_unit, actual_unit)
        else:
            direction_accuracy = 1.0
        
        print(f"   {name:20}: erreur={final_error:.3f}m, précision={direction_accuracy:.3f}")
    
    return all_trajectories

if __name__ == "__main__":
    trajectories = create_directional_visualization()
    print(f"\n🎯 VISUALISATION TERMINÉE!")
    print("   Les images montrent tous les mouvements directionnels du drone")
    print("   Après correction de la matrice de rotation")
