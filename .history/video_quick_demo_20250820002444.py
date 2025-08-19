#!/usr/bin/env python3
"""
Version rapide du générateur de vidéo pour démonstration du suivi de waypoints
Version optimisée pour les tests rapides
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from mpl_toolkits.mplot3d import Axes3D
from tqdm import tqdm

from drone_model import DroneModel
from controllers import DroneController


def create_quick_video():
    """Créer une vidéo rapide pour démonstration"""
    print("🚁 GÉNÉRATEUR DE VIDÉO RAPIDE - SUIVI DE WAYPOINTS")
    print("=" * 55)
    
    # Configuration optimisée pour la vitesse
    drone = DroneModel(mass=1.0, dt=0.02)  # dt plus grand pour moins de frames
    controller = DroneController(mass=1.0)
    
    # Waypoints simples
    waypoints = [
        [0, 0, 1],      # Décollage
        [2, 0, 1.5],    # Avancer
        [2, 2, 1.5],    # Virage
        [0, 2, 1],      # Retour
        [0, 0, 1]       # Atterrissage
    ]
    
    # Données de simulation
    times = []
    positions = []
    targets = []
    errors = []
    
    current_waypoint_idx = 0
    waypoint_start_time = 0
    waypoint_time = 2.0  # 2 secondes par waypoint (plus rapide)
    
    print("🎬 Simulation en cours...")
    
    # Simulation rapide
    for step in tqdm(range(500), desc="📊 Simulation"):  # 10 secondes max
        sim_time = step * drone.dt
        
        # Changer de waypoint
        if (sim_time - waypoint_start_time) >= waypoint_time:
            if current_waypoint_idx < len(waypoints) - 1:
                current_waypoint_idx += 1
                waypoint_start_time = sim_time
        
        # Waypoint actuel
        current_waypoint = waypoints[min(current_waypoint_idx, len(waypoints) - 1)]
        
        # État et contrôle
        state = drone.get_state()
        thrust, torques = controller.compute_control(
            state, current_waypoint, target_yaw=0.0, dt=drone.dt
        )
        drone.step(thrust, torques)
        
        # Enregistrer
        times.append(sim_time)
        positions.append(state['position'].copy())
        targets.append(np.array(current_waypoint))
        errors.append(np.linalg.norm(state['position'] - current_waypoint))
    
    # Convertir en arrays
    times = np.array(times)
    positions = np.array(positions)
    targets = np.array(targets)
    errors = np.array(errors)
    waypoints_array = np.array(waypoints)
    
    print("🎨 Création de l'animation...")
    
    # Figure simple et efficace
    fig = plt.figure(figsize=(12, 8))
    fig.suptitle('Suivi de Waypoints - Drone FPV (Version Rapide)', fontsize=14, fontweight='bold')
    
    # 1. Trajectoire 3D
    ax1 = plt.subplot(2, 2, 1, projection='3d')
    ax1.plot(positions[:, 0], positions[:, 1], positions[:, 2], 'b-', linewidth=2, label='Drone')
    ax1.scatter(waypoints_array[:, 0], waypoints_array[:, 1], waypoints_array[:, 2], 
               c='red', s=100, marker='*', label='Waypoints')
    ax1.set_xlabel('X (m)')
    ax1.set_ylabel('Y (m)')
    ax1.set_zlabel('Z (m)')
    ax1.set_title('Trajectoire 3D')
    ax1.legend()
    
    # 2. Position vs temps
    ax2 = plt.subplot(2, 2, 2)
    ax2.plot(times, positions[:, 0], 'r-', label='X', linewidth=2)
    ax2.plot(times, positions[:, 1], 'g-', label='Y', linewidth=2)
    ax2.plot(times, positions[:, 2], 'b-', label='Z', linewidth=2)
    ax2.plot(times, targets[:, 0], 'r--', alpha=0.7, label='X cible')
    ax2.plot(times, targets[:, 1], 'g--', alpha=0.7, label='Y cible')
    ax2.plot(times, targets[:, 2], 'b--', alpha=0.7, label='Z cible')
    ax2.set_xlabel('Temps (s)')
    ax2.set_ylabel('Position (m)')
    ax2.set_title('Position vs Temps')
    ax2.legend()
    ax2.grid(True)
    
    # 3. Erreur
    ax3 = plt.subplot(2, 2, 3)
    ax3.plot(times, errors, 'orange', linewidth=2)
    ax3.set_xlabel('Temps (s)')
    ax3.set_ylabel('Erreur (m)')
    ax3.set_title('Erreur de Position')
    ax3.grid(True)
    
    # 4. Vue du dessus
    ax4 = plt.subplot(2, 2, 4)
    ax4.plot(positions[:, 0], positions[:, 1], 'b-', linewidth=2, label='Drone')
    ax4.scatter(waypoints_array[:, 0], waypoints_array[:, 1], 
               c='red', s=100, marker='*', label='Waypoints')
    ax4.plot(targets[:, 0], targets[:, 1], 'r--', alpha=0.7, label='Cibles')
    ax4.set_xlabel('X (m)')
    ax4.set_ylabel('Y (m)')
    ax4.set_title('Vue du Dessus')
    ax4.legend()
    ax4.grid(True)
    ax4.set_aspect('equal')
    
    plt.tight_layout()
    
    # Sauvegarder l'image statique
    plt.savefig('waypoint_analysis.png', dpi=150, bbox_inches='tight')
    print(f"✅ Analyse statique sauvegardée: waypoint_analysis.png")
    
    # Afficher brièvement et fermer
    plt.pause(1.0)
    plt.close()
    
    # Statistiques
    print("📊 Statistiques finales:")
    print(f"   - Durée de simulation: {times[-1]:.1f} s")
    print(f"   - Erreur moyenne: {np.mean(errors):.3f} m")
    print(f"   - Erreur maximale: {np.max(errors):.3f} m")
    print(f"   - Waypoints traités: {current_waypoint_idx + 1}/{len(waypoints)}")
    print(f"   - Points de données: {len(positions)}")
    
    return {
        'times': times,
        'positions': positions,
        'targets': targets,
        'errors': errors,
        'waypoints': waypoints,
        'mean_error': np.mean(errors),
        'max_error': np.max(errors)
    }


if __name__ == "__main__":
    results = create_quick_video()
    print("\n🎉 Analyse rapide terminée !")
    print("💡 Consultez 'waypoint_analysis.png' pour voir les résultats")
