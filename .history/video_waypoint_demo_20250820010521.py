#!/usr/bin/env python3
"""
Générateur de vidéo pour démonstration du suivi de waypoints
Crée une animation en temps réel du drone suivant des waypoints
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


class WaypointVideoDemo:
    """
    Générateur de vidéo pour le suivi de waypoints
    """
    
    def __init__(self, drone_mass=1.0, dt=0.01):
        """
        Initialise la démonstration vidéo
        
        Args:
            drone_mass: Masse du drone en kg
            dt: Pas de temps de simulation
        """
        self.drone = DroneModel(mass=drone_mass, dt=dt)
        self.controller = DroneController(mass=drone_mass)
        self.dt = dt
        
        # Waypoints de la mission (plus nombreux pour une vidéo plus longue)
        self.waypoints = [
            [0, 0, 1],      # Point de départ (décollage)
            [2, 0, 1.5],    # Avancer doucement
            [4, 0, 2],      # Continuer
            [4, 2, 2],      # Premier virage
            [4, 4, 2.5],    # Deuxième virage
            [2, 4, 2.5],    # Troisième virage
            [0, 4, 2],      # Quatrième virage
            [0, 2, 1.5],    # Retour
            [0, 0, 1],      # Retour au point de départ
            [0, 0, 0.5]     # Atterrissage
        ]
        
        # Données de simulation
        self.reset_data()
        
        # Configuration d'animation
        self.fig = None
        self.axes = []
        self.lines = []
        self.points = []
        
        # Barre de progression
        self.progress_bar = None
        
    def reset_data(self):
        """Remet à zéro les données de simulation"""
        self.times = []
        self.positions = []
        self.velocities = []
        self.angles = []
        self.targets = []
        self.errors = []
        self.thrusts = []
        self.current_waypoint_idx = 0
        self.waypoint_start_time = 0
        self.waypoint_time = 3.0  # 3 secondes par waypoint (plus dynamique)
        
    def simulate_step(self, sim_time):
        """
        Effectue une étape de simulation
        
        Args:
            sim_time: Temps de simulation actuel
            
        Returns:
            dict: État actuel pour l'animation
        """
        # Gestion des waypoints
        if (sim_time - self.waypoint_start_time) >= self.waypoint_time:
            if self.current_waypoint_idx < len(self.waypoints) - 1:
                self.current_waypoint_idx += 1
                self.waypoint_start_time = sim_time
        
        # Waypoint actuel
        current_waypoint = self.waypoints[min(self.current_waypoint_idx, len(self.waypoints) - 1)]
        
        # État actuel du drone
        state = self.drone.get_state()
        
        # Calcul des commandes
        thrust, torques = self.controller.compute_control(
            state, current_waypoint, target_yaw=0.0, dt=self.dt
        )
        
        # Appliquer les commandes
        self.drone.step(thrust, torques)
        
        # Enregistrer les données
        self.times.append(sim_time)
        self.positions.append(state['position'].copy())
        self.velocities.append(state['velocity'].copy())
        self.angles.append(state['angles'].copy())
        self.targets.append(np.array(current_waypoint))
        self.thrusts.append(thrust)
        
        # Calculer l'erreur
        error = np.linalg.norm(state['position'] - current_waypoint)
        self.errors.append(error)
        
        return {
            'position': state['position'],
            'target': current_waypoint,
            'waypoint_idx': self.current_waypoint_idx,
            'error': error,
            'thrust': thrust,
            'angles': state['angles'],
            'time': sim_time
        }
    
    def setup_animation(self):
        """Configure la figure et les axes pour l'animation"""
        self.fig = plt.figure(figsize=(16, 10))
        self.fig.suptitle('Suivi de Waypoints - Drone FPV', fontsize=16, fontweight='bold')
        
        # Graphique principal: trajectoire 3D
        self.ax_3d = plt.subplot(2, 3, 1, projection='3d')
        self.ax_3d.set_xlabel('X (m)')
        self.ax_3d.set_ylabel('Y (m)')
        self.ax_3d.set_zlabel('Z (m)')
        self.ax_3d.set_title('Trajectoire 3D')
        
        # Définir les limites (étendues pour plus de waypoints)
        self.ax_3d.set_xlim(-1, 5)
        self.ax_3d.set_ylim(-1, 5)
        self.ax_3d.set_zlim(0, 3)
        
        # Waypoints fixes
        waypoints_array = np.array(self.waypoints)
        self.ax_3d.scatter(waypoints_array[:, 0], waypoints_array[:, 1], waypoints_array[:, 2], 
                          c='red', s=100, marker='*', label='Waypoints', alpha=0.8)
        
        # Trajectoire du drone
        self.drone_trajectory, = self.ax_3d.plot([], [], [], 'b-', linewidth=2, label='Drone')
        self.drone_position = self.ax_3d.scatter([], [], [], c='blue', s=150, marker='o')
        self.target_line, = self.ax_3d.plot([], [], [], 'r--', linewidth=2, alpha=0.7)
        
        self.ax_3d.legend()
        
        # Graphique 2: Position vs temps
        self.ax_pos = plt.subplot(2, 3, 2)
        self.ax_pos.set_xlabel('Temps (s)')
        self.ax_pos.set_ylabel('Position (m)')
        self.ax_pos.set_title('Position vs Temps')
        self.ax_pos.grid(True)
        self.ax_pos.set_xlim(0, 31)  # Ajusté pour 30 secondes
        self.ax_pos.set_ylim(-1, 5)
        
        self.pos_x_line, = self.ax_pos.plot([], [], 'r-', label='X', linewidth=2)
        self.pos_y_line, = self.ax_pos.plot([], [], 'g-', label='Y', linewidth=2)
        self.pos_z_line, = self.ax_pos.plot([], [], 'b-', label='Z', linewidth=2)
        
        self.target_x_line, = self.ax_pos.plot([], [], 'r--', alpha=0.7, label='X cible')
        self.target_y_line, = self.ax_pos.plot([], [], 'g--', alpha=0.7, label='Y cible')
        self.target_z_line, = self.ax_pos.plot([], [], 'b--', alpha=0.7, label='Z cible')
        
        self.ax_pos.legend()
        
        # Graphique 3: Erreur de position
        self.ax_error = plt.subplot(2, 3, 3)
        self.ax_error.set_xlabel('Temps (s)')
        self.ax_error.set_ylabel('Erreur (m)')
        self.ax_error.set_title('Erreur de Position')
        self.ax_error.grid(True)
        self.ax_error.set_xlim(0, 31)  # Ajusté pour 30 secondes
        self.ax_error.set_ylim(0, 5)
        
        self.error_line, = self.ax_error.plot([], [], 'orange', linewidth=2)
        
        # Vue du dessus
        self.ax_top = plt.subplot(2, 3, 4)
        self.ax_top.set_xlabel('X (m)')
        self.ax_top.set_ylabel('Y (m)')
        self.ax_top.set_title('Vue du Dessus')
        self.ax_top.grid(True)
        self.ax_top.set_xlim(-1, 5)
        self.ax_top.set_ylim(-1, 5)
        self.ax_top.set_aspect('equal')
        
        # Waypoints sur vue du dessus
        self.ax_top.scatter(waypoints_array[:, 0], waypoints_array[:, 1], 
                           c='red', s=100, marker='*', alpha=0.8)
        
        self.top_trajectory, = self.ax_top.plot([], [], 'b-', linewidth=2)
        self.top_position = self.ax_top.scatter([], [], c='blue', s=150, marker='o')
        
        # Graphique 5: Commandes
        self.ax_thrust = plt.subplot(2, 3, 5)
        self.ax_thrust.set_xlabel('Temps (s)')
        self.ax_thrust.set_ylabel('Poussée (N)')
        self.ax_thrust.set_title('Commande de Poussée')
        self.ax_thrust.grid(True)
        self.ax_thrust.set_xlim(0, 31)  # Ajusté pour 30 secondes
        self.ax_thrust.set_ylim(8, 14)
        
        self.thrust_line, = self.ax_thrust.plot([], [], 'purple', linewidth=2)
        self.ax_thrust.axhline(y=self.drone.mass*self.drone.g, color='k', linestyle='--', alpha=0.5, label='Poids')
        self.ax_thrust.legend()
        
        # Graphique 6: Informations temps réel
        self.ax_info = plt.subplot(2, 3, 6)
        self.ax_info.set_xlim(0, 1)
        self.ax_info.set_ylim(0, 1)
        self.ax_info.axis('off')
        self.ax_info.set_title('Informations Temps Réel')
        
        # Texte d'information
        self.info_text = self.ax_info.text(0.05, 0.9, '', fontsize=12, verticalalignment='top',
                                          bbox=dict(boxstyle="round,pad=0.3", facecolor="lightblue"))
        
        plt.tight_layout()
        
    def animate(self, frame):
        """
        Fonction d'animation appelée à chaque frame (optimisée)
        
        Args:
            frame: Numéro de la frame
        """
        # Mettre à jour la barre de progression
        if self.progress_bar is not None:
            self.progress_bar.update(1)
        
        sim_time = frame * self.dt
        
        # Limiter la durée de la simulation (plus longue pour la démo)
        if sim_time > 30.0:  # 30 secondes max pour une démo complète
            return self.get_all_artists()
        
        # Simulation
        current_state = self.simulate_step(sim_time)
        
        if len(self.positions) < 2:
            return self.get_all_artists()
        
        # Convertir en arrays pour l'affichage
        positions = np.array(self.positions)
        targets = np.array(self.targets)
        times = np.array(self.times)
        errors = np.array(self.errors)
        thrusts = np.array(self.thrusts)
        
        # Mise à jour trajectoire 3D
        self.drone_trajectory.set_data_3d(positions[:, 0], positions[:, 1], positions[:, 2])
        
        # Position actuelle du drone
        current_pos = positions[-1]
        self.drone_position._offsets3d = ([current_pos[0]], [current_pos[1]], [current_pos[2]])
        
        # Ligne vers la cible
        current_target = targets[-1]
        self.target_line.set_data_3d([current_pos[0], current_target[0]], 
                                    [current_pos[1], current_target[1]], 
                                    [current_pos[2], current_target[2]])
        
        # Graphiques 2D (optimisés pour la vitesse)
        if len(times) > 0:
            self.pos_x_line.set_data(times, positions[:, 0])
            self.pos_y_line.set_data(times, positions[:, 1])
            self.pos_z_line.set_data(times, positions[:, 2])
            
            self.target_x_line.set_data(times, targets[:, 0])
            self.target_y_line.set_data(times, targets[:, 1])
            self.target_z_line.set_data(times, targets[:, 2])
            
            # Erreur
            self.error_line.set_data(times, errors)
            
            # Vue du dessus
            self.top_trajectory.set_data(positions[:, 0], positions[:, 1])
            self.top_position.set_offsets(np.array([[current_pos[0], current_pos[1]]]))
            
            # Poussée
            self.thrust_line.set_data(times, thrusts)
        
        # Informations temps réel
        waypoint_info = f"Waypoint {current_state['waypoint_idx'] + 1}/{len(self.waypoints)}"
        target_info = f"Cible: [{current_target[0]:.1f}, {current_target[1]:.1f}, {current_target[2]:.1f}]"
        position_info = f"Position: [{current_pos[0]:.2f}, {current_pos[1]:.2f}, {current_pos[2]:.2f}]"
        error_info = f"Erreur: {current_state['error']:.3f} m"
        time_info = f"Temps: {sim_time:.1f} s"
        
        info_text = f"{waypoint_info}\n{target_info}\n{position_info}\n{error_info}\n{time_info}"
        self.info_text.set_text(info_text)
        
        return self.get_all_artists()
    
    def get_all_artists(self):
        """Retourne tous les éléments graphiques pour l'animation"""
        return [
            self.drone_trajectory, self.drone_position, self.target_line,
            self.pos_x_line, self.pos_y_line, self.pos_z_line,
            self.target_x_line, self.target_y_line, self.target_z_line,
            self.error_line, self.top_trajectory, self.top_position,
            self.thrust_line, self.info_text
        ]
    
    def create_video(self, filename='waypoint_demo.gif', fps=15, duration=30):
        """
        Crée la vidéo d'animation (optimisée pour la démonstration)
        
        Args:
            filename: Nom du fichier de sortie
            fps: Images par seconde (plus fluide)
            duration: Durée en secondes (plus longue pour la démo)
        """
        print("🎬 Création de la vidéo d'animation...")
        print(f"📁 Fichier de sortie: {filename}")
        print(f"⏱️  Durée: {duration} secondes à {fps} FPS")
        
        self.setup_animation()
        
        # Calculer le nombre de frames (plus de frames pour une vidéo fluide)
        frames = int(duration * fps)
        interval = 1000 / fps  # Intervalle en millisecondes
        
        print(f"🎞️  Génération de {frames} frames...")
        print(f"⏱️  Temps estimé: {frames/100:.1f} minutes")
        
        # Initialiser la barre de progression
        self.progress_bar = tqdm(
            total=frames, 
            desc="⏳ Génération des frames", 
            unit="frame",
            bar_format="{l_bar}{bar}| {n_fmt}/{total_fmt} frames [{elapsed}<{remaining}, {rate_fmt}]"
        )
        
        try:
            # Créer l'animation
            anim = FuncAnimation(
                self.fig, 
                self.animate, 
                frames=frames,
                interval=interval,
                blit=False,
                repeat=False
            )
            
            # Fermer la barre de progression des frames
            self.progress_bar.close()
            
            # Sauvegarder avec des paramètres optimisés
            print("💾 Sauvegarde en cours...")
            writer = PillowWriter(fps=fps)
            writer.optimize = True  # Optimisation Pillow
            
            # Barre de progression pour la sauvegarde
            with tqdm(desc="💾 Sauvegarde de la vidéo", unit="frame") as save_pbar:
                # Hook pour suivre la progression de sauvegarde
                original_grab_frame = writer.grab_frame
                def progress_grab_frame(*args, **kwargs):
                    save_pbar.update(1)
                    return original_grab_frame(*args, **kwargs)
                writer.grab_frame = progress_grab_frame
                save_pbar.total = frames
                
                anim.save(filename, writer=writer, dpi=72)  # DPI réduit pour la vitesse
        
        finally:
            # S'assurer que la barre de progression est fermée même en cas d'erreur
            if self.progress_bar is not None:
                self.progress_bar.close()
        
        print(f"✅ Vidéo sauvegardée: {filename}")
        print(f"📊 Statistiques finales:")
        if len(self.errors) > 0:
            print(f"   - Erreur moyenne: {np.mean(self.errors):.3f} m")
            print(f"   - Erreur maximale: {np.max(self.errors):.3f} m")
            print(f"   - Waypoints traités: {self.current_waypoint_idx + 1}/{len(self.waypoints)}")
        
        # Fermer la figure
        plt.close(self.fig)


def main():
    """Fonction principale"""
    print("🚁 GÉNÉRATEUR DE VIDÉO - SUIVI DE WAYPOINTS")
    print("=" * 50)
    
    # Créer la démonstration
    demo = WaypointVideoDemo(drone_mass=1.0, dt=0.01)
    
    # Générer la vidéo avec des paramètres optimisés pour la démonstration
    demo.create_video(
        filename='waypoint_demo.gif',
        fps=15,  # 15 FPS pour la fluidité
        duration=30  # 30 secondes pour une démo complète
    )
    
    print("\n🎉 Animation terminée !")
    print("💡 Vous pouvez maintenant ouvrir 'waypoint_demo.gif' pour voir l'animation")


if __name__ == "__main__":
    main()
