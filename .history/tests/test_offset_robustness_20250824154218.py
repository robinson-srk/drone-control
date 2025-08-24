#!/usr/bin/env python3
"""
Tests de robustesse du contrôleur PID face aux offsets de capteurs
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

import numpy as np
import matplotlib.pyplot as plt
from src.core.controllers import DroneController, DroneControllerRobust
from src.core.drone_model import DroneModel, DroneParameters


def test_pitch_offset_robustness():
    """
    Test la robustesse du contrôleur face à un offset de pitch de 10°
    Le drone doit pouvoir atteindre sa cible malgré l'offset
    """
    print("🧪 Test : Robustesse face à un offset de pitch de 10°")
    
    # Paramètres de test
    dt = 0.01  # 10ms
    simulation_time = 10.0  # 10 secondes
    steps = int(simulation_time / dt)
    
    # Créer le drone avec un offset de pitch de 10° (≈ 0.175 rad)
    pitch_offset_rad = np.radians(10.0)
    params = DroneParameters(dt=dt)
    drone = DroneModel(params=params)
    drone.set_angle_offset(roll_offset=0.0, pitch_offset=pitch_offset_rad, yaw_offset=0.0)
    
    # Créer le contrôleur
    controller = DroneController(mass=drone.mass)
    controller.reset()
    
    # État initial
    initial_position = np.array([0.0, 0.0, 0.0])
    target_position = np.array([5.0, 3.0, 2.0])  # Cible éloignée pour tester la robustesse
    target_yaw = 0.0
    
    drone.set_state(position=initial_position)
    
    # Stockage des données pour analyse
    times = []
    positions = []
    velocities = []
    angles = []
    perceived_angles = []
    thrusts = []
    torques = []
    position_errors = []
    
    print(f"   Cible: {target_position}")
    print(f"   Offset de pitch: {np.degrees(pitch_offset_rad):.1f}°")
    
    # Simulation
    for step in range(steps):
        time = step * dt
        times.append(time)
        
        # Obtenir l'état perçu (avec bruit et offset)
        perceived_state = drone.get_perceived_state()
        
        # Calculer la commande de contrôle
        thrust, torques_cmd = controller.compute_control(
            perceived_state, target_position, target_yaw, dt
        )
        
        # Appliquer la commande au drone
        drone.step(thrust, torques_cmd)
        
        # Stocker les données
        real_state = drone.get_state()
        positions.append(real_state['position'].copy())
        velocities.append(real_state['velocity'].copy())
        angles.append(real_state['angles'].copy())
        perceived_angles.append(perceived_state['angles'].copy())
        thrusts.append(thrust)
        torques.append(torques_cmd.copy())
        
        # Erreur de position
        pos_error = np.linalg.norm(target_position - real_state['position'])
        position_errors.append(pos_error)
        
        # Afficher le progrès
        if step % 100 == 0:
            current_pos = real_state['position']
            print(f"   t={time:.1f}s: pos=({current_pos[0]:.2f}, {current_pos[1]:.2f}, {current_pos[2]:.2f})")
    
    # Analyse des résultats
    final_position = positions[-1]
    final_error = np.linalg.norm(target_position - final_position)
    max_error = max(position_errors)
    
    print(f"\n📊 Résultats:")
    print(f"   Position finale: {final_position}")
    print(f"   Erreur finale: {final_error:.3f} m")
    print(f"   Erreur maximale: {max_error:.3f} m")
    print(f"   Angle de pitch final: {np.degrees(angles[-1][1]):.2f}°")
    print(f"   Angle de pitch perçu final: {np.degrees(perceived_angles[-1][1]):.2f}°")
    
    # Critères de réussite
    success_criteria = []
    
    # 1. Le drone doit atteindre la cible avec une précision raisonnable
    position_tolerance = 0.5  # 50cm
    if final_error < position_tolerance:
        success_criteria.append(f"✅ Position atteinte avec précision: {final_error:.3f}m < {position_tolerance}m")
    else:
        success_criteria.append(f"❌ Position non atteinte: {final_error:.3f}m >= {position_tolerance}m")
    
    # 2. L'erreur doit être stable (pas d'oscillations excessives)
    stable_threshold = 1.0  # 1m
    stable_errors = position_errors[-100:]  # Dernières 100 mesures
    max_recent_error = max(stable_errors)
    if max_recent_error < stable_threshold:
        success_criteria.append(f"✅ Système stable: erreur max récente {max_recent_error:.3f}m < {stable_threshold}m")
    else:
        success_criteria.append(f"❌ Système instable: erreur max récente {max_recent_error:.3f}m >= {stable_threshold}m")
    
    # 3. Le drone ne doit pas s'écraser (z > 0)
    min_altitude = 0.1  # 10cm minimum
    min_z = min(pos[2] for pos in positions)
    if min_z > min_altitude:
        success_criteria.append(f"✅ Altitude maintenue: min_z = {min_z:.3f}m > {min_altitude}m")
    else:
        success_criteria.append(f"❌ Crash détecté: min_z = {min_z:.3f}m <= {min_altitude}m")
    
    # 4. Les angles doivent rester dans des limites raisonnables
    max_angle_deg = 30  # 30° maximum
    max_roll = max(abs(angles[i][0]) for i in range(len(angles)))
    max_pitch = max(abs(angles[i][1]) for i in range(len(angles)))
    max_yaw = max(abs(angles[i][2]) for i in range(len(angles)))
    
    if np.degrees(max_roll) < max_angle_deg:
        success_criteria.append(f"✅ Roll contrôlé: max_roll = {np.degrees(max_roll):.1f}° < {max_angle_deg}°")
    else:
        success_criteria.append(f"❌ Roll excessif: max_roll = {np.degrees(max_roll):.1f}° >= {max_angle_deg}°")
    
    if np.degrees(max_pitch) < max_angle_deg:
        success_criteria.append(f"✅ Pitch contrôlé: max_pitch = {np.degrees(max_pitch):.1f}° < {max_angle_deg}°")
    else:
        success_criteria.append(f"❌ Pitch excessif: max_pitch = {np.degrees(max_pitch):.1f}° >= {max_angle_deg}°")
    
    # Affichage des critères
    print("\n📋 Critères de robustesse:")
    for criterion in success_criteria:
        print(f"   {criterion}")
    
    # Test réussi si tous les critères sont satisfaits
    test_passed = all("✅" in criterion for criterion in success_criteria)
    
    if test_passed:
        print("\n🎉 Test de robustesse RÉUSSI: Le contrôleur gère bien l'offset de pitch!")
    else:
        print("\n⚠️  Test de robustesse ÉCHOUÉ: Le contrôleur a des difficultés avec l'offset de pitch")
    
    # Créer un graphique de l'évolution
    create_offset_robustness_plot(times, positions, angles, perceived_angles, 
                                 position_errors, target_position, pitch_offset_rad)
    
    return test_passed


def test_controller_comparison():
    """
    Compare les performances du contrôleur classique vs robuste
    """
    print("\n🧪 Test : Comparaison contrôleur classique vs robuste")
    
    # Paramètres de test
    dt = 0.01
    simulation_time = 8.0
    steps = int(simulation_time / dt)
    pitch_offset_rad = np.radians(10.0)
    
    # Cible de test
    target_position = np.array([3.0, 2.0, 1.5])
    
    # Test 1: Contrôleur classique
    print("\n   📊 Test avec contrôleur classique...")
    drone1 = DroneModel(params=DroneParameters(dt=dt))
    drone1.set_angle_offset(roll_offset=0.0, pitch_offset=pitch_offset_rad, yaw_offset=0.0)
    drone1.set_state(position=np.array([0.0, 0.0, 0.0]))
    
    controller1 = DroneController(mass=drone1.mass)
    controller1.reset()
    
    classic_errors = []
    classic_positions = []
    
    for step in range(steps):
        perceived_state = drone1.get_perceived_state()
        thrust, torques = controller1.compute_control(perceived_state, target_position, 0.0, dt)
        drone1.step(thrust, torques)
        
        if step > steps // 2:
            real_state = drone1.get_state()
            error = np.linalg.norm(target_position - real_state['position'])
            classic_errors.append(error)
            classic_positions.append(real_state['position'].copy())
    
    avg_classic_error = np.mean(classic_errors[-50:]) if classic_errors else float('inf')
    print(f"      Erreur finale moyenne: {avg_classic_error:.3f} m")
    
    # Test 2: Contrôleur robuste
    print("\n   📊 Test avec contrôleur robuste...")
    drone2 = DroneModel(params=DroneParameters(dt=dt))
    drone2.set_angle_offset(roll_offset=0.0, pitch_offset=pitch_offset_rad, yaw_offset=0.0)
    drone2.set_state(position=np.array([0.0, 0.0, 0.0]))
    
    controller2 = DroneControllerRobust(mass=drone2.mass, enable_offset_estimation=True)
    controller2.reset()
    
    # Option 1: Offset connu a priori
    controller2.set_estimated_offset(pitch_offset=pitch_offset_rad)
    print(f"      Offset estimé défini: {np.degrees(pitch_offset_rad):.1f}°")
    
    robust_errors = []
    robust_positions = []
    
    for step in range(steps):
        perceived_state = drone2.get_perceived_state()
        
        # Mettre à jour l'estimation d'offset (avec les angles réels si disponibles)
        real_state = drone2.get_state()
        controller2.estimate_angle_offset(perceived_state['angles'], real_state['angles'], dt)
        
        thrust, torques = controller2.compute_control(perceived_state, target_position, 0.0, dt)
        drone2.step(thrust, torques)
        
        if step > steps // 2:
            real_state = drone2.get_state()
            error = np.linalg.norm(target_position - real_state['position'])
            robust_errors.append(error)
            robust_positions.append(real_state['position'].copy())
    
    avg_robust_error = np.mean(robust_errors[-50:]) if robust_errors else float('inf')
    print(f"      Erreur finale moyenne: {avg_robust_error:.3f} m")
    
    # Comparaison des résultats
    print(f"\n📊 Comparaison des contrôleurs:")
    print(f"   Contrôleur classique: {avg_classic_error:.3f} m")
    print(f"   Contrôleur robuste:   {avg_robust_error:.3f} m")
    
    if avg_robust_error < avg_classic_error:
        improvement = (avg_classic_error - avg_robust_error) / avg_classic_error * 100
        print(f"   ✅ Amélioration: {improvement:.1f}%")
    else:
        degradation = (avg_robust_error - avg_classic_error) / avg_classic_error * 100
        print(f"   ⚠️  Dégradation: {degradation:.1f}%")
    
    # Test 3: Contrôleur robuste avec estimation automatique
    print("\n   📊 Test avec contrôleur robuste (estimation automatique)...")
    drone3 = DroneModel(params=DroneParameters(dt=dt))
    drone3.set_angle_offset(roll_offset=0.0, pitch_offset=pitch_offset_rad, yaw_offset=0.0)
    drone3.set_state(position=np.array([0.0, 0.0, 0.0]))
    
    controller3 = DroneControllerRobust(mass=drone3.mass, enable_offset_estimation=True)
    controller3.reset()
    
    auto_errors = []
    auto_positions = []
    estimated_offsets = []
    
    for step in range(steps):
        perceived_state = drone3.get_perceived_state()
        
        # Estimation automatique de l'offset
        real_state = drone3.get_state()
        controller3.estimate_angle_offset(perceived_state['angles'], real_state['angles'], dt)
        
        thrust, torques = controller3.compute_control(perceived_state, target_position, 0.0, dt)
        drone3.step(thrust, torques)
        
        # Stocker l'offset estimé
        estimated_offsets.append(controller3.estimated_angle_offset.copy())
        
        if step > steps // 2:
            real_state = drone3.get_state()
            error = np.linalg.norm(target_position - real_state['position'])
            auto_errors.append(error)
            auto_positions.append(real_state['position'].copy())
    
    avg_auto_error = np.mean(auto_errors[-50:]) if auto_errors else float('inf')
    final_estimated_offset = np.degrees(estimated_offsets[-1])
    print(f"      Erreur finale moyenne: {avg_auto_error:.3f} m")
    print(f"      Offset estimé final: pitch={final_estimated_offset[1]:.2f}°")
    
    # Résumé final
    print(f"\n📋 Résumé de la comparaison:")
    print(f"   Classique:     {avg_classic_error:.3f} m")
    print(f"   Robuste (connu): {avg_robust_error:.3f} m")
    print(f"   Robuste (auto):  {avg_auto_error:.3f} m")
    
    # Créer un graphique de comparaison
    create_controller_comparison_plot(classic_errors, robust_errors, auto_errors, 
                                     classic_positions, robust_positions, auto_positions,
                                     estimated_offsets, target_position, pitch_offset_rad)
    
    return avg_robust_error < avg_classic_error or avg_auto_error < avg_classic_error


def create_controller_comparison_plot(classic_errors, robust_errors, auto_errors,
                                     classic_positions, robust_positions, auto_positions,
                                     estimated_offsets, target_position, pitch_offset):
    """Crée un graphique de comparaison des contrôleurs"""
    
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    fig.suptitle(f'Comparaison des contrôleurs - Offset de pitch: {np.degrees(pitch_offset):.1f}°', fontsize=16)
    
    # 1. Comparaison des erreurs
    ax1 = axes[0, 0]
    times_classic = np.linspace(0, len(classic_errors) * 0.01, len(classic_errors))
    times_robust = np.linspace(0, len(robust_errors) * 0.01, len(robust_errors))
    times_auto = np.linspace(0, len(auto_errors) * 0.01, len(auto_errors))
    
    ax1.plot(times_classic, classic_errors, 'r-', label='Contrôleur classique', linewidth=2)
    ax1.plot(times_robust, robust_errors, 'b-', label='Contrôleur robuste (connu)', linewidth=2)
    ax1.plot(times_auto, auto_errors, 'g-', label='Contrôleur robuste (auto)', linewidth=2)
    ax1.axhline(y=0.5, color='orange', linestyle='--', alpha=0.7, label='Tolérance 50cm')
    ax1.set_xlabel('Temps [s]')
    ax1.set_ylabel('Erreur [m]')
    ax1.set_title('Évolution de l\'erreur de position')
    ax1.legend()
    ax1.grid(True)
    
    # 2. Trajectoires horizontales
    ax2 = axes[0, 1]
    ax2.plot([p[0] for p in classic_positions], [p[1] for p in classic_positions], 'r-', 
              label='Classique', linewidth=2)
    ax2.plot([p[0] for p in robust_positions], [p[1] for p in robust_positions], 'b-', 
              label='Robuste (connu)', linewidth=2)
    ax2.plot([p[0] for p in auto_positions], [p[1] for p in auto_positions], 'g-', 
              label='Robuste (auto)', linewidth=2)
    ax2.plot(target_position[0], target_position[1], 'k*', markersize=15, label='Cible')
    ax2.set_xlabel('X [m]')
    ax2.set_ylabel('Y [m]')
    ax2.set_title('Trajectoires horizontales')
    ax2.legend()
    ax2.grid(True)
    ax2.axis('equal')
    
    # 3. Évolution de l'offset estimé
    ax3 = axes[1, 0]
    times_offset = np.linspace(0, len(estimated_offsets) * 0.01, len(estimated_offsets))
    ax3.plot(times_offset, [np.degrees(offset[1]) for offset in estimated_offsets], 'g-', 
             label='Offset estimé (pitch)', linewidth=2)
    ax3.axhline(y=np.degrees(pitch_offset), color='k', linestyle='--', alpha=0.7, 
                label=f'Offset réel: {np.degrees(pitch_offset):.1f}°')
    ax3.set_xlabel('Temps [s]')
    ax3.set_ylabel('Offset estimé [°]')
    ax3.set_title('Évolution de l\'estimation d\'offset')
    ax3.legend()
    ax3.grid(True)
    
    # 4. Comparaison des performances finales
    ax4 = axes[1, 1]
    controllers = ['Classique', 'Robuste\n(connu)', 'Robuste\n(auto)']
    final_errors = [
        np.mean(classic_errors[-20:]) if classic_errors else float('inf'),
        np.mean(robust_errors[-20:]) if robust_errors else float('inf'),
        np.mean(auto_errors[-20:]) if auto_errors else float('inf')
    ]
    
    colors = ['red', 'blue', 'green']
    bars = ax4.bar(controllers, final_errors, color=colors, alpha=0.7)
    ax4.set_ylabel('Erreur finale moyenne [m]')
    ax4.set_title('Comparaison des performances finales')
    ax4.grid(True, axis='y')
    
    # Ajouter les valeurs sur les barres
    for bar, error in zip(bars, final_errors):
        height = bar.get_height()
        ax4.text(bar.get_x() + bar.get_width()/2., height + 0.1,
                f'{error:.3f}m', ha='center', va='bottom')
    
    plt.tight_layout()
    plt.savefig('tests/controller_comparison_test.png', dpi=300, bbox_inches='tight')
    print(f"   📊 Graphique de comparaison sauvegardé: tests/controller_comparison_test.png")
    plt.close()


def create_offset_robustness_plot(times, positions, angles, perceived_angles, 
                                 position_errors, target_position, pitch_offset):
    """Crée un graphique d'analyse de la robustesse"""
    
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    fig.suptitle(f'Test de robustesse - Offset de pitch: {np.degrees(pitch_offset):.1f}°', fontsize=16)
    
    # 1. Trajectoire 3D
    ax1 = axes[0, 0]
    ax1.plot([p[0] for p in positions], [p[1] for p in positions], 'b-', label='Trajectoire')
    ax1.plot(target_position[0], target_position[1], 'r*', markersize=15, label='Cible')
    ax1.plot(positions[0][0], positions[0][1], 'go', markersize=10, label='Départ')
    ax1.set_xlabel('X [m]')
    ax1.set_ylabel('Y [m]')
    ax1.set_title('Trajectoire horizontale')
    ax1.legend()
    ax1.grid(True)
    ax1.axis('equal')
    
    # 2. Évolution de la position Z
    ax2 = axes[0, 1]
    ax2.plot(times, [p[2] for p in positions], 'g-', label='Altitude réelle')
    ax2.axhline(y=target_position[2], color='r', linestyle='--', label='Cible Z')
    ax2.axhline(y=0, color='k', linestyle=':', alpha=0.5, label='Sol')
    ax2.set_xlabel('Temps [s]')
    ax2.set_ylabel('Altitude [m]')
    ax2.set_title('Évolution de l\'altitude')
    ax2.legend()
    ax2.grid(True)
    
    # 3. Erreur de position
    ax3 = axes[1, 0]
    ax3.plot(times, position_errors, 'r-', label='Erreur de position')
    ax3.axhline(y=0.5, color='orange', linestyle='--', alpha=0.7, label='Tolérance 50cm')
    ax3.set_xlabel('Temps [s]')
    ax3.set_ylabel('Erreur [m]')
    ax3.set_title('Évolution de l\'erreur de position')
    ax3.legend()
    ax3.grid(True)
    
    # 4. Comparaison angles réels vs perçus
    ax4 = axes[1, 1]
    ax4.plot(times, [np.degrees(a[1]) for a in angles], 'b-', label='Pitch réel')
    ax4.plot(times, [np.degrees(a[1]) for a in perceived_angles], 'r--', label='Pitch perçu')
    ax4.axhline(y=np.degrees(pitch_offset), color='g', linestyle=':', alpha=0.7, label=f'Offset: {np.degrees(pitch_offset):.1f}°')
    ax4.set_xlabel('Temps [s]')
    ax4.set_ylabel('Pitch [°]')
    ax4.set_title('Comparaison pitch réel vs perçu')
    ax4.legend()
    ax4.grid(True)
    
    plt.tight_layout()
    plt.savefig('tests/pitch_offset_robustness_test.png', dpi=300, bbox_inches='tight')
    print(f"   📊 Graphique sauvegardé: tests/pitch_offset_robustness_test.png")
    plt.close()


def test_multiple_pitch_offsets():
    """
    Test la robustesse avec différents offsets de pitch
    """
    print("\n🧪 Test : Robustesse avec différents offsets de pitch")
    
    offsets_deg = [0, 5, 10, 15, 20]  # Différents offsets à tester
    results = {}
    
    for offset_deg in offsets_deg:
        print(f"\n   Test avec offset de {offset_deg}°...")
        
        # Paramètres de test
        dt = 0.01
        simulation_time = 8.0  # Plus court pour les tests multiples
        steps = int(simulation_time / dt)
        
        # Créer le drone avec l'offset
        pitch_offset_rad = np.radians(offset_deg)
        params = DroneParameters(dt=dt)
        drone = DroneModel(params=params)
        drone.set_angle_offset(roll_offset=0.0, pitch_offset=pitch_offset_rad, yaw_offset=0.0)
        
        # Contrôleur
        controller = DroneController(mass=drone.mass)
        controller.reset()
        
        # Test simple: aller à une cible
        target_position = np.array([3.0, 2.0, 1.5])
        drone.set_state(position=np.array([0.0, 0.0, 0.0]))
        
        final_errors = []
        
        for step in range(steps):
            perceived_state = drone.get_perceived_state()
            thrust, torques = controller.compute_control(perceived_state, target_position, 0.0, dt)
            drone.step(thrust, torques)
            
            if step > steps // 2:  # Mesurer l'erreur sur la seconde moitié
                real_state = drone.get_state()
                error = np.linalg.norm(target_position - real_state['position'])
                final_errors.append(error)
        
        # Résultat moyen sur la fin de la simulation
        avg_final_error = np.mean(final_errors[-50:]) if final_errors else float('inf')
        results[offset_deg] = avg_final_error
        
        print(f"      Erreur finale moyenne: {avg_final_error:.3f} m")
    
    # Analyse des résultats
    print(f"\n📊 Résultats par offset:")
    for offset_deg, error in results.items():
        status = "✅" if error < 0.5 else "❌"
        print(f"   {offset_deg:2d}°: {error:.3f}m {status}")
    
    # Test réussi si la performance ne se dégrade pas trop avec l'offset
    max_acceptable_degradation = 2.0  # L'erreur ne doit pas doubler
    baseline_error = results[0]  # Erreur sans offset
    test_passed = True
    
    for offset_deg, error in results.items():
        if offset_deg > 0:  # Ignorer le cas sans offset
            degradation = error / baseline_error if baseline_error > 0 else float('inf')
            if degradation > max_acceptable_degradation:
                print(f"   ⚠️  Dégradation excessive à {offset_deg}°: {degradation:.1f}x")
                test_passed = False
    
    if test_passed:
        print("\n🎉 Test multi-offsets RÉUSSI: Le contrôleur reste robuste!")
    else:
        print("\n⚠️  Test multi-offsets ÉCHOUÉ: Dégradation excessive avec l'offset")
    
    return test_passed


if __name__ == "__main__":
    print("🚁 Tests de robustesse du contrôleur PID face aux offsets de pitch")
    print("=" * 70)
    
    # Test principal
    test1_passed = test_pitch_offset_robustness()
    
    # Test avec différents offsets
    test2_passed = test_multiple_pitch_offsets()
    
    # Test de comparaison des contrôleurs
    test3_passed = test_controller_comparison()
    
    # Résumé final
    print("\n" + "=" * 70)
    print("📋 RÉSUMÉ DES TESTS")
    print("=" * 70)
    print(f"   Test de robustesse principal: {'✅ RÉUSSI' if test1_passed else '❌ ÉCHOUÉ'}")
    print(f"   Test multi-offsets: {'✅ RÉUSSI' if test2_passed else '❌ ÉCHOUÉ'}")
    print(f"   Test de comparaison: {'✅ RÉUSSI' if test3_passed else '❌ ÉCHOUÉ'}")
    
    if test1_passed and test2_passed and test3_passed:
        print("\n🎉 TOUS LES TESTS SONT RÉUSSIS!")
        print("   Le contrôleur PID est robuste aux offsets de pitch")
    else:
        print("\n⚠️  CERTAINS TESTS ONT ÉCHOUÉ")
        print("   Le contrôleur PID peut avoir des difficultés avec les offsets de pitch")
    
    print("\n💡 Recommandations:")
    if not test1_passed:
        print("   - Vérifier les gains PID pour la stabilité")
        print("   - Considérer l'ajout d'un estimateur d'offset")
    if not test2_passed:
        print("   - Optimiser les gains pour différents offsets")
        print("   - Implémenter une adaptation automatique des gains")
    if test3_passed:
        print("   - Le contrôleur robuste améliore significativement les performances")
        print("   - Considérer l'utilisation du contrôleur robuste en production")
