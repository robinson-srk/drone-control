#!/usr/bin/env python3
"""
Simulation de Contrôle de Drone FPV avec Modèle Quadricoptère
Simulation en temps réel avec contrôleur PID en cascade
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import time


# ==============================
#  Simulation: Modèle Quadricoptère
# ==============================
class QuadSim:
    def __init__(self, mass=1.0, dt=0.01):
        self.mass = mass
        self.g = 9.81
        self.dt = dt

        # État: position, vitesse, angles, taux de rotation
        self.pos = np.zeros(3)      # [x, y, z]
        self.vel = np.zeros(3)      # [vx, vy, vz]
        self.angles = np.zeros(3)   # [roll, pitch, yaw]
        self.rates = np.zeros(3)    # [p, q, r]

    def step(self, thrust_cmd, rate_cmd):
        """
        Étape de simulation
        
        Args:
            thrust_cmd: Poussée en Newton [N]
            rate_cmd: Taux de rotation désirés [p, q, r] rad/s
        """
        # --- Suivi des taux de rotation (dynamique du 1er ordre)
        tau = 0.05  # temps de réponse
        self.rates += (rate_cmd - self.rates) * self.dt / tau

        # Intégration des angles
        self.angles += self.rates * self.dt

        # --- Poussée dans l'axe Z du corps
        R = self.rotation_matrix(self.angles)
        thrust_world = R @ np.array([0, 0, thrust_cmd])

        # Dynamique
        acc = thrust_world / self.mass - np.array([0, 0, self.g])
        self.vel += acc * self.dt
        self.pos += self.vel * self.dt

    def rotation_matrix(self, angles):
        """Matrice de rotation ZYX (yaw, pitch, roll)"""
        phi, theta, psi = angles
        
        # Rotation Z (yaw)
        Rz = np.array([[np.cos(psi), -np.sin(psi), 0],
                       [np.sin(psi), np.cos(psi), 0],
                       [0, 0, 1]])
        
        # Rotation Y (pitch)
        Ry = np.array([[np.cos(theta), 0, np.sin(theta)],
                       [0, 1, 0],
                       [-np.sin(theta), 0, np.cos(theta)]])
        
        # Rotation X (roll)
        Rx = np.array([[1, 0, 0],
                       [0, np.cos(phi), -np.sin(phi)],
                       [0, np.sin(phi), np.cos(phi)]])
        
        return Rz @ Ry @ Rx

    def get_state(self):
        """Retourne l'état complet du drone"""
        return (self.pos.copy(), self.vel.copy(), 
                self.angles.copy(), self.rates.copy())


# ==============================
#  Contrôle: PID en Cascade
# ==============================
class PID:
    def __init__(self, kp, ki, kd, limit=np.inf):
        self.kp, self.ki, self.kd = kp, ki, kd
        self.integral = 0
        self.prev_err = 0
        self.limit = limit

    def reset(self):
        """Remet à zéro l'intégrateur et l'erreur précédente"""
        self.integral = 0
        self.prev_err = 0

    def update(self, error, dt):
        """Met à jour le contrôleur PID"""
        self.integral += error * dt
        deriv = (error - self.prev_err) / dt if dt > 0 else 0
        
        out = self.kp * error + self.ki * self.integral + self.kd * deriv
        self.prev_err = error
        
        return np.clip(out, -self.limit, self.limit)


class CascadedController:
    def __init__(self, mass=1.0):
        self.mass = mass
        self.g = 9.81

        # Boucle externe (position) - Gains plus conservateurs
        self.pid_pos = [PID(0.5, 0.0, 0.1, 1.0) for _ in range(3)]
        self.pid_vel = [PID(2.0, 0.0, 0.3, 3.0) for _ in range(3)]

        # Contrôle d'attitude - Gains plus stables
        self.pid_att = [PID(3.0, 0.0, 0.3, 2.0) for _ in range(2)]  # roll, pitch
        self.pid_yaw = PID(2.0, 0.0, 0.1, 1.5)

    def update(self, state, target, dt):
        """
        Met à jour le contrôleur
        
        Args:
            state: (pos, vel, angles, rates)
            target: position cible [x, y, z]
            dt: pas de temps
        
        Returns:
            thrust_cmd: commande de poussée
            rates_cmd: commandes de taux de rotation
        """
        pos, vel, angles, rates = state

        # --- Position vers vitesse
        v_cmd = np.zeros(3)
        for i in range(3):
            v_cmd[i] = self.pid_pos[i].update(target[i] - pos[i], dt)

        # --- Vitesse vers accélération
        a_cmd = np.zeros(3)
        for i in range(3):
            a_cmd[i] = self.pid_vel[i].update(v_cmd[i] - vel[i], dt)

        # --- Roll/pitch désirés à partir de a_cmd XY (avec limitation)
        phi_c = np.clip(a_cmd[1] / self.g, -0.3, 0.3)      # roll ≈ ay/g (limité)
        theta_c = np.clip(-a_cmd[0] / self.g, -0.3, 0.3)   # pitch ≈ -ax/g (limité)
        thrust_c = np.clip(self.mass * (self.g + a_cmd[2]), 0.5 * self.mass * self.g, 2.0 * self.mass * self.g)

        # --- Attitude vers taux de rotation
        p_c = self.pid_att[0].update(phi_c - angles[0], dt)
        q_c = self.pid_att[1].update(theta_c - angles[1], dt)
        r_c = self.pid_yaw.update(0 - angles[2], dt)  # Yaw maintenu à 0

        return thrust_c, np.array([p_c, q_c, r_c])


# ==============================
#  Visualisation 3D
# ==============================
class DroneVisualizer:
    def __init__(self):
        self.fig = plt.figure(figsize=(12, 8))
        self.ax = self.fig.add_subplot(111, projection='3d')
        self.traj = []
        self.target = None
        
    def update_plot(self, pos, target):
        """Met à jour la visualisation"""
        self.traj.append(pos.copy())
        self.target = target
        
        # Nettoyer le graphique
        self.ax.clear()
        
        # Tracer la trajectoire
        if len(self.traj) > 1:
            traj_array = np.array(self.traj)
            self.ax.plot3D(traj_array[:, 0], traj_array[:, 1], traj_array[:, 2], 
                          'b-', linewidth=2, label="Trajectoire du Drone")
        
        # Marquer la position actuelle
        self.ax.scatter([pos[0]], [pos[1]], [pos[2]], c='g', s=100, 
                       marker='o', label="Position Actuelle")
        
        # Marquer la cible
        self.ax.scatter([target[0]], [target[1]], [target[2]], c='r', s=100, 
                       marker='*', label="Cible")
        
        # Configuration du graphique
        self.ax.set_xlabel('X [m]')
        self.ax.set_ylabel('Y [m]')
        self.ax.set_zlabel('Z [m]')
        self.ax.set_title('Simulation de Drone FPV - Contrôle PID en Cascade')
        self.ax.legend()
        
        # Limites du graphique
        max_range = max(2.0, np.max(np.abs(pos)), np.max(np.abs(target)))
        self.ax.set_xlim([-max_range, max_range])
        self.ax.set_ylim([-max_range, max_range])
        self.ax.set_zlim([0, max_range * 1.5])
        
        plt.tight_layout()


# ==============================
#  Boucle de simulation principale
# ==============================
def run_simulation():
    """Lance la simulation complète"""
    print("🚁 Démarrage de la simulation de drone FPV...")
    
    # Initialisation
    sim = QuadSim(mass=1.0, dt=0.01)
    ctrl = CascadedController(mass=1.0)
    viz = DroneVisualizer()
    
    # Paramètres de simulation
    dt = 0.01
    T = 15.0  # Durée de simulation
    steps = int(T / dt)
    
    # Cible de position - Plus proche pour une meilleure stabilité
    target = np.array([1.5, 1.0, 2.0])  # [x, y, z]
    
    print(f"🎯 Cible: {target}")
    print(f"⏱️  Durée: {T} secondes")
    print(f"📊 Pas de temps: {dt} secondes")
    
    # Boucle de simulation
    start_time = time.time()
    
    for step in range(steps):
        # Mise à jour du contrôleur
        state = sim.get_state()
        thrust, rates_cmd = ctrl.update(state, target, dt)
        
        # Étape de simulation
        sim.step(thrust, rates_cmd)
        
        # Mise à jour de la visualisation
        if step % 10 == 0:  # Mise à jour tous les 10 pas
            viz.update_plot(sim.pos, target)
            plt.pause(0.001)
        
        # Affichage du progrès
        if step % 100 == 0:
            progress = (step / steps) * 100
            print(f"📈 Progrès: {progress:.1f}% - Position: {sim.pos}")
    
    # Finalisation
    end_time = time.time()
    print(f"✅ Simulation terminée en {end_time - start_time:.2f} secondes")
    print(f"🎯 Position finale: {sim.pos}")
    print(f"🎯 Cible: {target}")
    print(f"📏 Erreur finale: {np.linalg.norm(sim.pos - target):.3f} m")
    
    # Affichage final
    viz.update_plot(sim.pos, target)
    plt.show()


def run_quick_sim():
    """Simulation rapide sans animation (pour tests)"""
    print("🚁 Simulation rapide en cours...")
    
    sim = QuadSim()
    ctrl = CascadedController()
    
    dt = 0.01
    T = 10.0
    steps = int(T / dt)
    
    target = np.array([2.0, 2.0, 2.0])
    traj = []
    
    for _ in range(steps):
        state = (sim.pos, sim.vel, sim.angles, sim.rates)
        thrust, rates_cmd = ctrl.update(state, target, dt)
        sim.step(thrust, rates_cmd)
        traj.append(sim.pos.copy())
    
    # Visualisation finale
    traj = np.array(traj)
    plt.figure(figsize=(10, 8))
    ax = plt.axes(projection='3d')
    ax.plot3D(traj[:, 0], traj[:, 1], traj[:, 2], 'b-', linewidth=2, label="Trajectoire")
    ax.scatter([target[0]], [target[1]], [target[2]], c="r", s=100, marker='*', label="Cible")
    ax.scatter([traj[0, 0]], [traj[0, 1]], [traj[0, 2]], c="g", s=100, marker='o', label="Départ")
    ax.set_xlabel('X [m]')
    ax.set_ylabel('Y [m]')
    ax.set_zlabel('Z [m]')
    ax.set_title('Simulation de Drone FPV - Résultat Final')
    ax.legend()
    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    print("=" * 60)
    print("🚁 SIMULATEUR DE DRONE FPV - CONTRÔLE PID EN CASCADE")
    print("=" * 60)
    print()
    
    try:
        # Simulation complète avec visualisation en temps réel
        run_simulation()
    except KeyboardInterrupt:
        print("\n⏹️  Simulation interrompue par l'utilisateur")
    except Exception as e:
        print(f"\n❌ Erreur: {e}")
        print("🔄 Tentative de simulation rapide...")
        run_quick_sim()
