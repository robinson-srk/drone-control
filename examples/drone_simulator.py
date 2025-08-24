#!/usr/bin/env python3
"""
Simulateur de Drone FPV - Version Modulaire
Utilise l'architecture testée et validée
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import time

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from src.core.drone_model import DroneModel
from src.core.controllers_robust_offsets import DroneControllerRobust


class DroneSimulator:
    """
    Simulateur principal avec interface utilisateur
    """
    
    def __init__(self, drone_mass=1.0, dt=0.01):
        """
        Initialise le simulateur
        
        Args:
            drone_mass: Masse du drone en kg
            dt: Pas de temps de simulation
        """
        self.drone = DroneModel(mass=drone_mass, dt=dt)
        self.controller = DroneControllerRobust(mass=drone_mass)
        self.dt = dt
        
        # Historique de simulation
        self.reset_history()
        
        # Configuration de visualisation
        self.fig = None
        self.ax = None
        self.animation = None
    
    def reset_history(self):
        """Remet à zéro l'historique de simulation"""
        self.times = []
        self.positions = []
        self.targets = []
        self.velocities = []
        self.angles = []
        self.thrusts = []
        self.torques = []
        self.errors = []
    
    def reset_simulation(self):
        """Remet à zéro la simulation complète"""
        self.drone.reset()
        self.controller.reset()
        self.reset_history()
    
    def step(self, target_position, target_yaw=0.0):
        """
        Effectue une étape de simulation
        
        Args:
            target_position: Position cible [x, y, z]
            target_yaw: Orientation yaw cible (rad)
            
        Returns:
            dict: État actuel du drone
        """
        # État actuel
        state = self.drone.get_state()
        
        # Calculer les commandes
        cmd = self.controller.compute_control(
            state, target_position, target_yaw, self.dt
        )
        
        # Appliquer les commandes
        self.drone.step(cmd.thrust, cmd.rates)
        
        # Enregistrer l'historique
        self.times.append(len(self.times) * self.dt)
        self.positions.append(state['position'].copy())
        self.targets.append(np.array(target_position))
        self.velocities.append(state['velocity'].copy())
        self.angles.append(state['angles'].copy())
        self.thrusts.append(cmd.thrust)
        self.torques.append(cmd.rates.to_array())
        
        # Calculer l'erreur
        error = np.linalg.norm(state['position'] - target_position)
        self.errors.append(error)
        
        return self.drone.get_state()
    
    def run_mission(self, waypoints, waypoint_time=3.0, verbose=True):
        """
        Exécute une mission avec des waypoints
        
        Args:
            waypoints: Liste de positions [x, y, z]
            waypoint_time: Temps par waypoint (secondes)
            verbose: Affichage des informations
            
        Returns:
            bool: True si la mission est réussie
        """
        if verbose:
            print(f"🚁 Démarrage de la mission avec {len(waypoints)} waypoints")
        
        self.reset_simulation()
        
        current_waypoint = 0
        waypoint_start_time = 0
        mission_success = True
        
        total_steps = int(len(waypoints) * waypoint_time / self.dt)
        
        for step in range(total_steps):
            sim_time = step * self.dt
            
            # Changer de waypoint si nécessaire
            if (sim_time - waypoint_start_time) >= waypoint_time:
                # Vérifier si le waypoint précédent a été atteint
                if current_waypoint < len(waypoints):
                    final_error = self.errors[-1] if self.errors else float('inf')
                    if final_error > 0.5:  # Tolérance de 50cm
                        if verbose:
                            print(f"⚠️ Waypoint {current_waypoint + 1} non atteint: erreur = {final_error:.3f} m")
                        mission_success = False
                    elif verbose:
                        print(f"✅ Waypoint {current_waypoint + 1} atteint: erreur = {final_error:.3f} m")
                
                current_waypoint = min(current_waypoint + 1, len(waypoints) - 1)
                waypoint_start_time = sim_time
            
            # Exécuter une étape
            target = waypoints[current_waypoint]
            self.step(target)
            
            # Affichage du progrès
            if verbose and step % 100 == 0:
                progress = (step / total_steps) * 100
                current_pos = self.drone.position
                print(f"📈 Progrès: {progress:.1f}% - Position: [{current_pos[0]:.2f}, {current_pos[1]:.2f}, {current_pos[2]:.2f}]")
        
        # Vérification finale
        final_error = self.errors[-1]
        if verbose:
            print(f"🎯 Mission terminée - Erreur finale: {final_error:.3f} m")
        
        return mission_success and final_error < 0.5
    
    def create_visualization(self, real_time=False):
        """
        Crée une visualisation de la simulation
        
        Args:
            real_time: True pour animation temps réel, False pour plot statique
        """
        if not self.positions:
            print("⚠️ Aucune donnée de simulation à visualiser")
            return
        
        positions = np.array(self.positions)
        targets = np.array(self.targets)
        
        self.fig = plt.figure(figsize=(15, 10))
        
        # Graphique 1: Trajectoire 3D
        ax1 = plt.subplot(2, 3, 1, projection='3d')
        ax1.plot(positions[:, 0], positions[:, 1], positions[:, 2], 'b-', linewidth=2, label='Drone')
        ax1.scatter(targets[::50, 0], targets[::50, 1], targets[::50, 2], 
                   c='red', s=50, marker='*', label='Cibles')
        ax1.set_xlabel('X (m)')
        ax1.set_ylabel('Y (m)')
        ax1.set_zlabel('Z (m)')
        ax1.set_title('Trajectoire 3D')
        ax1.legend()
        
        # Graphique 2: Position vs temps
        ax2 = plt.subplot(2, 3, 2)
        times = np.array(self.times)
        plt.plot(times, positions[:, 0], 'r-', label='X', linewidth=2)
        plt.plot(times, positions[:, 1], 'g-', label='Y', linewidth=2)
        plt.plot(times, positions[:, 2], 'b-', label='Z', linewidth=2)
        plt.plot(times, targets[:, 0], 'r--', alpha=0.7, label='X cible')
        plt.plot(times, targets[:, 1], 'g--', alpha=0.7, label='Y cible')
        plt.plot(times, targets[:, 2], 'b--', alpha=0.7, label='Z cible')
        plt.xlabel('Temps (s)')
        plt.ylabel('Position (m)')
        plt.title('Position vs Temps')
        plt.legend()
        plt.grid(True)
        
        # Graphique 3: Erreur de position
        ax3 = plt.subplot(2, 3, 3)
        plt.plot(times, self.errors, 'orange', linewidth=2)
        plt.xlabel('Temps (s)')
        plt.ylabel('Erreur (m)')
        plt.title('Erreur de Position')
        plt.grid(True)
        
        # Graphique 4: Angles
        ax4 = plt.subplot(2, 3, 4)
        angles = np.array(self.angles) * 180 / np.pi
        plt.plot(times, angles[:, 0], 'r-', label='Roll', linewidth=2)
        plt.plot(times, angles[:, 1], 'g-', label='Pitch', linewidth=2)
        plt.plot(times, angles[:, 2], 'b-', label='Yaw', linewidth=2)
        plt.xlabel('Temps (s)')
        plt.ylabel('Angles (°)')
        plt.title('Attitude du Drone')
        plt.legend()
        plt.grid(True)
        
        # Graphique 5: Commandes
        ax5 = plt.subplot(2, 3, 5)
        plt.plot(times, self.thrusts, 'purple', linewidth=2, label='Poussée')
        plt.axhline(y=self.drone.mass*self.drone.g, color='k', linestyle='--', alpha=0.5, label='Poids')
        plt.xlabel('Temps (s)')
        plt.ylabel('Poussée (N)')
        plt.title('Commande de Poussée')
        plt.legend()
        plt.grid(True)
        
        # Graphique 6: Vue du dessus
        ax6 = plt.subplot(2, 3, 6)
        plt.plot(positions[:, 0], positions[:, 1], 'b-', linewidth=2, label='Drone')
        plt.plot(targets[:, 0], targets[:, 1], 'r--', linewidth=1, label='Cibles')
        plt.scatter(positions[0, 0], positions[0, 1], c='green', s=100, marker='o', label='Départ')
        plt.scatter(positions[-1, 0], positions[-1, 1], c='red', s=100, marker='x', label='Arrivée')
        plt.xlabel('X (m)')
        plt.ylabel('Y (m)')
        plt.title('Vue du Dessus')
        plt.legend()
        plt.grid(True)
        plt.axis('equal')
        
        plt.tight_layout()
        return self.fig
    
    def get_performance_stats(self):
        """
        Calcule les statistiques de performance
        
        Returns:
            dict: Statistiques de performance
        """
        if not self.errors:
            return {}
        
        errors = np.array(self.errors)
        angles = np.array(self.angles)
        
        return {
            'mean_error': np.mean(errors),
            'max_error': np.max(errors),
            'final_error': errors[-1],
            'settling_time': self._calculate_settling_time(),
            'max_roll': np.max(np.abs(angles[:, 0])) * 180 / np.pi,
            'max_pitch': np.max(np.abs(angles[:, 1])) * 180 / np.pi,
            'simulation_time': self.times[-1] if self.times else 0,
            'stability_score': self._calculate_stability_score()
        }
    
    def _calculate_settling_time(self, tolerance=0.1):
        """Calcule le temps d'établissement"""
        if not self.errors:
            return float('inf')
        
        errors = np.array(self.errors)
        
        # Trouver quand l'erreur reste sous la tolérance
        for i in range(len(errors) - 50, -1, -1):  # Chercher dans les 50 derniers points
            if errors[i] > tolerance:
                return (i + 50) * self.dt
        
        return self.times[0] if self.times else 0
    
    def _calculate_stability_score(self):
        """Calcule un score de stabilité (0-100)"""
        if len(self.errors) < 100:
            return 0
        
        # Analyser les 100 derniers points
        recent_errors = np.array(self.errors[-100:])
        
        # Critères: erreur moyenne, variance, dérive
        mean_error = np.mean(recent_errors)
        error_variance = np.var(recent_errors)
        error_trend = recent_errors[-1] - recent_errors[0]
        
        # Score basé sur les critères (plus bas = mieux)
        score = 100 * np.exp(-(mean_error + error_variance + abs(error_trend)))
        return min(100, max(0, score))


def demo_simple_hover():
    """Démonstration: vol stationnaire simple"""
    print("🚁 Démonstration: Vol Stationnaire")
    
    sim = DroneSimulator(drone_mass=1.0, dt=0.01)
    
    # Vol stationnaire à 2m de hauteur
    target = [0, 0, 2.0]
    
    for _ in range(300):  # 3 secondes
        sim.step(target)
    
    # Afficher les résultats
    stats = sim.get_performance_stats()
    print(f"📊 Erreur finale: {stats['final_error']:.4f} m")
    print(f"📊 Temps d'établissement: {stats['settling_time']:.2f} s")
    print(f"📊 Score de stabilité: {stats['stability_score']:.1f}/100")
    
    # Visualisation
    fig = sim.create_visualization()
    plt.suptitle('Vol Stationnaire - Validation', fontsize=16)
    
    # Fermer automatiquement la figure après un délai
    plt.pause(2.0)  # Afficher pendant 2 secondes
    plt.close(fig)
    
    return stats['final_error'] < 0.1


def demo_waypoint_mission():
    """Démonstration: mission avec waypoints"""
    print("🚁 Démonstration: Mission Waypoints")
    
    sim = DroneSimulator(drone_mass=1.0, dt=0.01)
    
    # Mission simple
    waypoints = [
        [0, 0, 1],    # Décollage
        [2, 0, 2],    # Avancer
        [2, 2, 2],    # Virage
        [0, 2, 1],    # Retour
        [0, 0, 1]     # Atterrissage
    ]
    
    success = sim.run_mission(waypoints, waypoint_time=10.0)
    
    # Statistiques
    stats = sim.get_performance_stats()
    print(f"📊 Mission {'réussie' if success else 'échouée'}")
    print(f"📊 Erreur moyenne: {stats['mean_error']:.3f} m")
    print(f"📊 Erreur maximale: {stats['max_error']:.3f} m")
    
    # Visualisation
    fig = sim.create_visualization()
    plt.suptitle('Mission Waypoints - Validation', fontsize=16)
    
    # Fermer automatiquement la figure après un délai
    plt.pause(2.0)  # Afficher pendant 2 secondes
    plt.close(fig)
    
    return success


def run_validation_tests():
    """Lance les tests de validation complets"""
    print("🧪 Lancement de la validation complète...")
    os.system("python validate_drone_system.py")


def main():
    """Fonction principale du simulateur - Version automatique"""
    print("=" * 60)
    print("🚁 SIMULATEUR DE DRONE FPV - VERSION MODULAIRE")
    print("=" * 60)
    print("📋 Architecture testée et validée")
    print("🔧 Modèle physique: DroneModel")
    print("🎮 Contrôleur: DroneControllerRobust (PID en cascade robuste)")
    print("🤖 Mode automatique - Pas d'interaction utilisateur requise")
    print()
    
    # Exécution automatique des démonstrations
    print("🚀 Démarrage automatique des démonstrations...")
    print()
    
    # 1. Vol stationnaire simple
    print("=" * 40)
    print("1️⃣ TEST: Vol Stationnaire Simple")
    print("=" * 40)
    success_hover = demo_simple_hover()
    print(f"✅ Vol stationnaire: {'RÉUSSI' if success_hover else 'ÉCHOUÉ'}")
    print()
    
    # 2. Mission avec waypoints
    print("=" * 40)
    print("2️⃣ TEST: Mission avec Waypoints")
    print("=" * 40)
    success_mission = demo_waypoint_mission()
    print(f"✅ Mission waypoints: {'RÉUSSIE' if success_mission else 'ÉCHOUÉE'}")
    print()
    
    # 3. Tests de validation complets
    print("=" * 40)
    print("3️⃣ TEST: Validation Complète du Système")
    print("=" * 40)
    run_validation_tests()
    print()
    
    # Résumé final
    print("=" * 60)
    print("📊 RÉSUMÉ DES TESTS")
    print("=" * 60)
    print(f"🎯 Vol stationnaire: {'✅ RÉUSSI' if success_hover else '❌ ÉCHOUÉ'}")
    print(f"🎯 Mission waypoints: {'✅ RÉUSSIE' if success_mission else '❌ ÉCHOUÉE'}")
    print("🎯 Validation complète: ✅ EXÉCUTÉE")
    print()
    print("🚁 Simulation terminée - Toutes les figures ont été fermées automatiquement")
    print("👋 Au revoir !")


if __name__ == "__main__":
    main()
