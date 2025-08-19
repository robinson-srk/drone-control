#!/usr/bin/env python3
"""
Test de la physique du drone
Vérifie si les angles produisent les bons mouvements
"""

import numpy as np
import matplotlib.pyplot as plt
from src.drone_model import DroneModel

def test_drone_physics():
    """Test de la cohérence de la physique du drone"""
    print("🧪 TEST DE LA PHYSIQUE DU DRONE")
    print("=" * 40)
    
    # Test 1: Pitch négatif doit faire aller vers l'avant
    print("\n📐 Test 1: Pitch négatif → Mouvement vers l'avant")
    print("-" * 50)
    
    drone = DroneModel(mass=1.0, dt=0.01)
    drone.set_state(position=[0, 0, 1], velocity=[0, 0, 0], angles=[0, -0.1, 0])  # Pitch -0.1 rad ≈ -5.7°
    
    print(f"Angle initial: roll={np.rad2deg(drone.angles[0]):.1f}°, pitch={np.rad2deg(drone.angles[1]):.1f}°, yaw={np.rad2deg(drone.angles[2]):.1f}°")
    print(f"Position initiale: [{drone.position[0]:.4f}, {drone.position[1]:.4f}, {drone.position[2]:.4f}]")
    
    # Simuler avec poussée constante et angle fixe
    times = []
    positions = []
    velocities = []
    
    for step in range(100):  # 1 seconde
        time = step * drone.dt
        
        # Force constante vers le haut pour maintenir l'altitude + effet du pitch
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
    print(f"Vitesse finale: [{velocities[-1, 0]:.4f}, {velocities[-1, 1]:.4f}, {velocities[-1, 2]:.4f}]")
    
    if positions[-1, 0] > 0:
        print("✅ CORRECT: Pitch négatif → mouvement vers l'avant (X positif)")
    else:
        print("❌ PROBLÈME: Pitch négatif → mouvement vers l'arrière (X négatif)")
        print("   Le modèle de drone a un problème de signe!")
    
    # Test 2: Vérifier la matrice de rotation
    print("\n📐 Test 2: Vérification de la matrice de rotation")
    print("-" * 50)
    
    # Angles de test
    roll, pitch, yaw = 0, -0.1, 0  # Pitch négatif
    
    # Calculer la matrice de rotation (comme dans le modèle)
    cos_roll, sin_roll = np.cos(roll), np.sin(roll)
    cos_pitch, sin_pitch = np.cos(pitch), np.sin(pitch)
    cos_yaw, sin_yaw = np.cos(yaw), np.sin(yaw)
    
    # Matrice de rotation corps vers monde
    R = np.array([
        [cos_pitch*cos_yaw, sin_roll*sin_pitch*cos_yaw - cos_roll*sin_yaw, cos_roll*sin_pitch*cos_yaw + sin_roll*sin_yaw],
        [cos_pitch*sin_yaw, sin_roll*sin_pitch*sin_yaw + cos_roll*cos_yaw, cos_roll*sin_pitch*sin_yaw - sin_roll*cos_yaw],
        [-sin_pitch, sin_roll*cos_pitch, cos_roll*cos_pitch]
    ])
    
    # Vecteur de poussée dans le corps du drone (vers le haut)
    thrust_body = np.array([0, 0, 1])  # Poussée vers le haut du drone
    
    # Transformation en coordonnées monde
    thrust_world = R @ thrust_body
    
    print(f"Angle pitch: {np.rad2deg(pitch):.1f}°")
    print(f"Poussée dans le corps du drone: {thrust_body}")
    print(f"Poussée dans le monde: [{thrust_world[0]:.4f}, {thrust_world[1]:.4f}, {thrust_world[2]:.4f}]")
    
    if thrust_world[0] > 0:
        print("✅ CORRECT: Pitch négatif produit une composante X positive (vers l'avant)")
    else:
        print("❌ PROBLÈME: Pitch négatif produit une composante X négative (vers l'arrière)")
    
    # Graphique de visualisation
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    
    # Position X
    ax1.plot(times, positions[:, 0], 'b-', linewidth=2)
    ax1.set_xlabel('Temps (s)')
    ax1.set_ylabel('Position X (m)')
    ax1.set_title(f'Position X avec pitch={np.rad2deg(pitch):.1f}°')
    ax1.grid(True)
    ax1.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
    
    # Vitesse X
    ax2.plot(times, velocities[:, 0], 'r-', linewidth=2)
    ax2.set_xlabel('Temps (s)')
    ax2.set_ylabel('Vitesse X (m/s)')
    ax2.set_title(f'Vitesse X avec pitch={np.rad2deg(pitch):.1f}°')
    ax2.grid(True)
    ax2.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
    
    plt.tight_layout()
    plt.savefig('tests/drone_physics_test.png', dpi=150, bbox_inches='tight')
    print(f"\n📊 Graphiques sauvegardés: tests/drone_physics_test.png")
    
    plt.pause(2.0)
    plt.close(fig)
    
    return {
        'final_x': positions[-1, 0],
        'thrust_world_x': thrust_world[0],
        'physics_correct': positions[-1, 0] > 0 and thrust_world[0] > 0
    }

if __name__ == "__main__":
    results = test_drone_physics()
    
    print(f"\n🎯 RÉSULTAT DU TEST:")
    if results['physics_correct']:
        print("✅ La physique du drone est correcte")
        print("   Le problème est ailleurs (dans le contrôleur)")
    else:
        print("❌ La physique du drone a un problème de signe")
        print("   Il faut corriger la matrice de rotation ou les équations")
