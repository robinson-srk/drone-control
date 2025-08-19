#!/usr/bin/env python3
"""
Génère l'image du test de mouvement vers l'avant
MÊME en cas d'échec du test pour visualiser le problème
"""

import matplotlib.pyplot as plt
import numpy as np
from src.drone_model import DroneModel
from src.controllers import DroneController

def create_forward_movement_visualization():
    """Crée la visualisation du mouvement vers l'avant (avec gestion d'erreurs)"""
    print("🖼️  GÉNÉRATION DE LA VISUALISATION DU MOUVEMENT VERS L'AVANT")
    print("=" * 60)
    
    try:
        # Test 1: Vol stationnaire (référence)
        print("🧪 Simulation vol stationnaire...")
        drone_hover = DroneModel(mass=1.0, dt=0.01)
        controller_hover = DroneController(mass=1.0)
        drone_hover.set_state(position=[0, 0, 0.5])
        target_hover = np.array([0, 0, 1.0])
        
        times_hover = []
        positions_hover = []
        errors_hover = []
        
        for step in range(1000):
            time = step * drone_hover.dt
            state = drone_hover.get_state()
            thrust, torques = controller_hover.compute_control(state, target_hover, dt=drone_hover.dt)
            drone_hover.step(thrust, torques)
            
            times_hover.append(time)
            positions_hover.append(state['position'].copy())
            errors_hover.append(np.linalg.norm(state['position'] - target_hover))
        
        # Test 2: Mouvement vers l'avant (CAPTURE L'ERREUR)
        print("🧪 Simulation mouvement vers l'avant...")
        drone_forward = DroneModel(mass=1.0, dt=0.01)
        controller_forward = DroneController(mass=1.0)
        drone_forward.set_state(position=[0, 0, 1.0])
        target_forward = np.array([1.0, 0, 1.0])
        
        times_forward = []
        positions_forward = []
        errors_forward = []
        
        for step in range(1000):
            time = step * drone_forward.dt
            state = drone_forward.get_state()
            thrust, torques = controller_forward.compute_control(state, target_forward, dt=drone_forward.dt)
            drone_forward.step(thrust, torques)
            
            times_forward.append(time)
            positions_forward.append(state['position'].copy())
            errors_forward.append(np.linalg.norm(state['position'] - target_forward))
        
        # Conversion en arrays
        times_hover = np.array(times_hover)
        times_forward = np.array(times_forward)
        positions_hover = np.array(positions_hover)
        positions_forward = np.array(positions_forward)
        errors_hover = np.array(errors_hover)
        errors_forward = np.array(errors_forward)
        
        # Génération du graphique
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))
        
        # Graphique 1: Position X (horizontal)
        ax1.plot(times_hover, positions_hover[:, 0], 'b-', label='Vol stationnaire X', linewidth=2)
        ax1.plot(times_forward, positions_forward[:, 0], 'r-', label='Mouvement avant X', linewidth=2)
        ax1.axhline(y=0, color='b', linestyle='--', alpha=0.7, label='Cible vol stationnaire (0m)')
        ax1.axhline(y=1.0, color='r', linestyle='--', alpha=0.7, label='Cible mouvement avant (1m)')
        ax1.set_xlabel('Temps (s)')
        ax1.set_ylabel('Position X (m)')
        ax1.set_title('Position Horizontale X - DIVERGENCE VISIBLE!')
        ax1.legend()
        ax1.grid(True)
        
        # Graphique 2: Position Z (altitude)
        ax2.plot(times_hover, positions_hover[:, 2], 'b-', label='Vol stationnaire Z', linewidth=2)
        ax2.plot(times_forward, positions_forward[:, 2], 'r-', label='Mouvement avant Z', linewidth=2)
        ax2.axhline(y=1.0, color='gray', linestyle='--', alpha=0.7, label='Cible altitude (1m)')
        ax2.set_xlabel('Temps (s)')
        ax2.set_ylabel('Position Z (m)')
        ax2.set_title('Position Verticale Z (Altitude)')
        ax2.legend()
        ax2.grid(True)
        
        # Graphique 3: Erreurs (LOG SCALE pour voir la différence énorme)
        ax3.semilogy(times_hover, errors_hover, 'b-', label='Erreur vol stationnaire', linewidth=2)
        ax3.semilogy(times_forward, errors_forward, 'r-', label='Erreur mouvement avant', linewidth=2)
        ax3.axhline(y=0.1, color='gray', linestyle='--', alpha=0.7, label='Seuil acceptable (10cm)')
        ax3.set_xlabel('Temps (s)')
        ax3.set_ylabel('Erreur (m) - Échelle logarithmique')
        ax3.set_title('Erreurs - DIVERGENCE EXPONENTIELLE!')
        ax3.legend()
        ax3.grid(True)
        
        # Graphique 4: Trajectoire 2D (vue du dessus)
        ax4.plot(positions_hover[:, 0], positions_hover[:, 1], 'b-', label='Trajectoire vol stationnaire', linewidth=2)
        ax4.plot(positions_forward[:, 0], positions_forward[:, 1], 'r-', label='Trajectoire mouvement avant', linewidth=2)
        ax4.plot(0, 0, 'bo', markersize=10, label='Départ vol stationnaire')
        ax4.plot(0, 0, 'ro', markersize=10, label='Départ mouvement avant')
        ax4.plot(0, 0, 'b^', markersize=12, label='Cible vol stationnaire')
        ax4.plot(1, 0, 'r^', markersize=12, label='Cible mouvement avant')
        ax4.set_xlabel('Position X (m)')
        ax4.set_ylabel('Position Y (m)')
        ax4.set_title('Trajectoires (Vue du dessus) - DIVERGENCE VERS L\'ARRIÈRE!')
        ax4.legend()
        ax4.grid(True)
        ax4.axis('equal')
        
        plt.tight_layout()
        
        # Sauvegarde
        plt.savefig('tests/forward_movement_comparison.png', dpi=150, bbox_inches='tight')
        print("   ✅ Image générée: tests/forward_movement_comparison.png")
        
        # Affichage et fermeture
        plt.pause(3.0)
        plt.close(fig)
        
        # Statistiques
        print(f"\n📊 STATISTIQUES:")
        print(f"   Vol stationnaire - Erreur finale: {errors_hover[-1]:.4f}m")
        print(f"   Mouvement avant - Erreur finale: {errors_forward[-1]:.4f}m")
        print(f"   Position finale X (avant): {positions_forward[-1, 0]:.2f}m")
        print(f"   Différence de performance: {errors_forward[-1]/errors_hover[-1]:.0f}x pire")
        
        return True
        
    except Exception as e:
        print(f"❌ Erreur lors de la génération: {e}")
        return False

if __name__ == "__main__":
    success = create_forward_movement_visualization()
    if success:
        print("\n🎯 IMAGE GÉNÉRÉE AVEC SUCCÈS!")
        print("   L'image montre clairement la DIVERGENCE du mouvement vers l'avant")
    else:
        print("\n❌ Échec de la génération de l'image")
