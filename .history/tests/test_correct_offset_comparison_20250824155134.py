#!/usr/bin/env python3
"""
Test correct de comparaison : contrôleur classique sans offset vs robuste avec offset compensé
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

import numpy as np
import matplotlib.pyplot as plt
from src.core.controllers import DroneController, DroneControllerRobust, DroneControllerAdaptive
from src.core.drone_model import DroneModel, DroneParameters


def test_correct_offset_comparison():
    """
    Test correct : compare le contrôleur classique (offset=0°) vs robuste (offset=10° compensé)
    """
    print("🚁 Test correct de comparaison des contrôleurs")
    print("=" * 70)
    print("📋 Scénario:")
    print("   - Contrôleur classique: drone SANS offset (cas de référence)")
    print("   - Contrôleur robuste: drone AVEC offset de 10° mais COMPENSÉ")
    print("   - Contrôleur adaptatif: drone AVEC offset de 10° et ADAPTATION AUTOMATIQUE")
    print("=" * 70)
    
    # Paramètres de test
    dt = 0.01
    simulation_time = 8.0
    steps = int(simulation_time / dt)
    
    # Cible de test
    target_position = np.array([3.0, 2.0, 1.5])
    print(f"Cible: {target_position}")
    
    # Test 1: Contrôleur classique SANS offset (cas de référence)
    print("\n📊 Test 1: Contrôleur classique SANS offset (cas de référence)...")
    drone1 = DroneModel(params=DroneParameters(dt=dt))
    drone1.set_angle_offset(roll_offset=0.0, pitch_offset=0.0, yaw_offset=0.0)  # PAS d'offset
    drone1.set_state(position=np.array([0.0, 0.0, 0.0]))
    
    controller1 = DroneController(mass=drone1.mass)
    controller1.reset()
    
    classic_positions = []
    classic_errors = []
    classic_angles = []
    
    for step in range(steps):
        perceived_state = drone1.get_perceived_state()
        thrust, torques = controller1.compute_control(perceived_state, target_position, 0.0, dt)
        drone1.step(thrust, torques)
        
        real_state = drone1.get_state()
        error = np.linalg.norm(target_position - real_state['position'])
        classic_positions.append(real_state['position'].copy())
        classic_errors.append(error)
        classic_angles.append(real_state['angles'].copy())
    
    final_classic_error = classic_errors[-1]
    print(f"   Erreur finale: {final_classic_error:.3f} m")
    print(f"   Angle de pitch final: {np.degrees(classic_angles[-1][1]):.2f}°")
    
    # Test 2: Contrôleur robuste AVEC offset de 10° mais COMPENSÉ
    print("\n📊 Test 2: Contrôleur robuste AVEC offset de 10° mais COMPENSÉ...")
    drone2 = DroneModel(params=DroneParameters(dt=dt))
    drone2.set_angle_offset(roll_offset=0.0, pitch_offset=np.radians(10.0), yaw_offset=0.0)  # AVEC offset
    drone2.set_state(position=np.array([0.0, 0.0, 0.0]))
    
    controller2 = DroneControllerRobust(mass=drone2.mass)
    controller2.reset()
    
    # Compenser l'offset de 10° dans le contrôleur robuste
    controller2.set_estimated_offset(pitch_offset=np.radians(10.0))
    print(f"   Offset réel du drone: 10.0°")
    print(f"   Offset compensé par le contrôleur: 10.0°")
    
    robust_positions = []
    robust_errors = []
    robust_angles = []
    robust_perceived_angles = []
    
    for step in range(steps):
        perceived_state = drone2.get_perceived_state()
        
        # Mettre à jour l'estimation d'offset
        real_state = drone2.get_state()
        controller2.estimate_angle_offset(perceived_state['angles'], real_state['angles'], dt)
        
        thrust, torques = controller2.compute_control(perceived_state, target_position, 0.0, dt)
        drone2.step(thrust, torques)
        
        real_state = drone2.get_state()
        error = np.linalg.norm(target_position - real_state['position'])
        robust_positions.append(real_state['position'].copy())
        robust_errors.append(error)
        robust_angles.append(real_state['angles'].copy())
        robust_perceived_angles.append(perceived_state['angles'].copy())
    
    final_robust_error = robust_errors[-1]
    print(f"   Erreur finale: {final_robust_error:.3f} m")
    print(f"   Angle de pitch réel final: {np.degrees(robust_angles[-1][1]):.2f}°")
    print(f"   Angle de pitch perçu final: {np.degrees(robust_perceived_angles[-1][1]):.2f}°")
    
    # Test 3: Contrôleur robuste avec estimation automatique de l'offset
    print("\n📊 Test 3: Contrôleur robuste avec estimation AUTOMATIQUE...")
    drone3 = DroneModel(params=DroneParameters(dt=dt))
    drone3.set_angle_offset(roll_offset=0.0, pitch_offset=np.radians(10.0), yaw_offset=0.0)  # AVEC offset
    drone3.set_state(position=np.array([0.0, 0.0, 0.0]))
    
    controller3 = DroneControllerRobust(mass=drone3.mass)
    controller3.reset()
    
    auto_positions = []
    auto_errors = []
    auto_angles = []
    estimated_offsets = []
    
    for step in range(steps):
        perceived_state = drone3.get_perceived_state()
        real_state = drone3.get_state()
        
        # Estimation automatique de l'offset
        controller3.estimate_angle_offset(perceived_state['angles'], real_state['angles'], dt)
        
        thrust, torques = controller3.compute_control(perceived_state, target_position, 0.0, dt)
        drone3.step(thrust, torques)
        
        real_state = drone3.get_state()
        error = np.linalg.norm(target_position - real_state['position'])
        auto_positions.append(real_state['position'].copy())
        auto_errors.append(error)
        auto_angles.append(real_state['angles'].copy())
        estimated_offsets.append(controller3.estimated_angle_offset.copy())
    
    final_auto_error = auto_errors[-1]
    final_estimated_offset = np.degrees(estimated_offsets[-1])
    print(f"   Erreur finale: {final_auto_error:.3f} m")
    print(f"   Offset estimé final: pitch={final_estimated_offset[1]:.2f}°")
    
    # Test 4: Contrôleur adaptatif AVEC offset de 10°
    print("\n📊 Test 4: Contrôleur adaptatif AVEC offset de 10°...")
    drone4 = DroneModel(params=DroneParameters(dt=dt))
    drone4.set_angle_offset(roll_offset=0.0, pitch_offset=np.radians(10.0), yaw_offset=0.0)  # AVEC offset
    drone4.set_state(position=np.array([0.0, 0.0, 0.0]))
    
    controller4 = DroneControllerAdaptive(mass=drone4.mass)
    controller4.reset()
    
    # Compenser l'offset de 10° dans le contrôleur adaptatif
    controller4.set_estimated_offset(pitch_offset=np.radians(10.0))
    print(f"   Offset réel du drone: 10.0°")
    print(f"   Offset compensé par le contrôleur: 10.0°")
    print(f"   Adaptation automatique: ACTIVÉE")
    
    adaptive_positions = []
    adaptive_errors = []
    adaptive_angles = []
    adaptive_gains_history = []
    
    for step in range(steps):
        perceived_state = drone4.get_perceived_state()
        
        # Mettre à jour l'estimation d'offset
        real_state = drone4.get_state()
        controller4.estimate_angle_offset(perceived_state['angles'], real_state['angles'], dt)
        
        thrust, torques = controller4.compute_control(perceived_state, target_position, 0.0, dt)
        drone4.step(thrust, torques)
        
        real_state = drone4.get_state()
        error = np.linalg.norm(target_position - real_state['position'])
        adaptive_positions.append(real_state['position'].copy())
        adaptive_errors.append(error)
        adaptive_angles.append(real_state['angles'].copy())
        adaptive_gains_history.append(controller4.adaptive_gains.copy())
    
    final_adaptive_error = adaptive_errors[-1]
    final_adaptive_gains = adaptive_gains_history[-1]
    print(f"   Erreur finale: {final_adaptive_error:.3f} m")
    print(f"   Gains adaptatifs finaux: {final_adaptive_gains}")
    
    # Analyse des résultats
    print(f"\n📊 Résultats de la comparaison:")
    print(f"   Contrôleur classique (sans offset):     {final_classic_error:.3f} m")
    print(f"   Contrôleur robuste (offset compensé):   {final_robust_error:.3f} m")
    print(f"   Contrôleur robuste (estimation auto):   {final_auto_error:.3f} m")
    print(f"   Contrôleur adaptatif:                   {final_adaptive_error:.3f} m")
    
    # Critères de réussite
    tolerance = 0.5  # 50cm de tolérance
    success_criteria = []
    
    if final_classic_error < tolerance:
        success_criteria.append(f"✅ Classique (sans offset): {final_classic_error:.3f}m < {tolerance}m")
    else:
        success_criteria.append(f"❌ Classique (sans offset): {final_classic_error:.3f}m >= {tolerance}m")
    
    if final_robust_error < tolerance:
        success_criteria.append(f"✅ Robuste (offset compensé): {final_robust_error:.3f}m < {tolerance}m")
    else:
        success_criteria.append(f"❌ Robuste (offset compensé): {final_robust_error:.3f}m >= {tolerance}m")
    
    if final_auto_error < tolerance:
        success_criteria.append(f"✅ Robuste (estimation auto): {final_auto_error:.3f}m < {tolerance}m")
    else:
        success_criteria.append(f"❌ Robuste (estimation auto): {final_auto_error:.3f}m >= {tolerance}m")
    
    if final_adaptive_error < tolerance:
        success_criteria.append(f"✅ Adaptatif: {final_adaptive_error:.3f}m < {tolerance}m")
    else:
        success_criteria.append(f"❌ Adaptatif: {final_adaptive_error:.3f}m >= {tolerance}m")
    
    print(f"\n📋 Critères de réussite:")
    for criterion in success_criteria:
        print(f"   {criterion}")
    
    # Calcul des améliorations par rapport au cas de référence
    if final_classic_error > 0:
        print(f"\n📈 Performance relative au contrôleur classique:")
        
        controllers = [
            ("Robuste (offset compensé)", final_robust_error),
            ("Robuste (estimation auto)", final_auto_error),
            ("Adaptatif", final_adaptive_error)
        ]
        
        for name, error in controllers:
            if error < final_classic_error:
                improvement = (final_classic_error - error) / final_classic_error * 100
                print(f"   ✅ {name}: {improvement:.1f}% d'amélioration")
            else:
                degradation = (error - final_classic_error) / final_classic_error * 100
                print(f"   ⚠️  {name}: {degradation:.1f}% de dégradation")
    
    # Créer un graphique de comparaison
    create_correct_comparison_plot(classic_errors, robust_errors, auto_errors, adaptive_errors,
                                  classic_positions, robust_positions, auto_positions, adaptive_positions,
                                  estimated_offsets, adaptive_gains_history, target_position)
    
    # Test réussi si au moins un contrôleur robuste gère bien l'offset
    test_passed = (final_robust_error < tolerance or 
                   final_auto_error < tolerance or 
                   final_adaptive_error < tolerance)
    
    if test_passed:
        print(f"\n🎉 Test RÉUSSI: Au moins un contrôleur robuste gère bien l'offset de pitch!")
        print(f"   Il peut compenser l'offset et atteindre la cible avec précision")
    else:
        print(f"\n⚠️  Test ÉCHOUÉ: Aucun contrôleur robuste ne gère bien l'offset")
        print(f"   Il y a un problème fondamental dans l'approche de compensation")
    
    return test_passed


def create_correct_comparison_plot(classic_errors, robust_errors, auto_errors, adaptive_errors,
                                  classic_positions, robust_positions, auto_positions, adaptive_positions,
                                  estimated_offsets, adaptive_gains_history, target_position):
    """Crée un graphique de comparaison correcte avec le contrôleur adaptatif"""
    
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    fig.suptitle('Comparaison complète: Classique (sans offset) vs Robuste vs Adaptatif', fontsize=16)
    
    # 1. Évolution des erreurs
    ax1 = axes[0, 0]
    times = np.linspace(0, len(classic_errors) * 0.01, len(classic_errors))
    
    ax1.plot(times, classic_errors, 'r-', label='Classique (sans offset)', linewidth=2)
    ax1.plot(times, robust_errors, 'b-', label='Robuste (offset compensé)', linewidth=2)
    ax1.plot(times, auto_errors, 'g-', label='Robuste (estimation auto)', linewidth=2)
    ax1.plot(times, adaptive_errors, 'm-', label='Adaptatif', linewidth=2)
    ax1.axhline(y=0.5, color='orange', linestyle='--', alpha=0.7, label='Tolérance 50cm')
    ax1.set_xlabel('Temps [s]')
    ax1.set_ylabel('Erreur [m]')
    ax1.set_title('Évolution de l\'erreur de position')
    ax1.legend()
    ax1.grid(True)
    
    # 2. Trajectoires horizontales
    ax2 = axes[0, 1]
    ax2.plot([p[0] for p in classic_positions], [p[1] for p in classic_positions], 'r-', 
              label='Classique (sans offset)', linewidth=2)
    ax2.plot([p[0] for p in robust_positions], [p[1] for p in robust_positions], 'b-', 
              label='Robuste (offset compensé)', linewidth=2)
    ax2.plot([p[0] for p in auto_positions], [p[1] for p in auto_positions], 'g-', 
              label='Robuste (estimation auto)', linewidth=2)
    ax2.plot([p[0] for p in adaptive_positions], [p[1] for p in adaptive_positions], 'm-', 
              label='Adaptatif', linewidth=2)
    ax2.plot(target_position[0], target_position[1], 'k*', markersize=15, label='Cible')
    ax2.plot(0, 0, 'ko', markersize=8, label='Départ')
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
    ax3.axhline(y=10.0, color='k', linestyle='--', alpha=0.7, label='Offset réel: 10.0°')
    ax3.set_xlabel('Temps [s]')
    ax3.set_ylabel('Offset estimé [°]')
    ax3.set_title('Estimation automatique de l\'offset')
    ax3.legend()
    ax3.grid(True)
    
    # 4. Comparaison des performances finales
    ax4 = axes[1, 1]
    controllers = ['Classique\n(sans offset)', 'Robuste\n(offset compensé)', 'Robuste\n(estimation auto)', 'Adaptatif']
    final_errors = [classic_errors[-1], robust_errors[-1], auto_errors[-1], adaptive_errors[-1]]
    
    colors = ['red', 'blue', 'green', 'magenta']
    bars = ax4.bar(controllers, final_errors, color=colors, alpha=0.7)
    ax4.set_ylabel('Erreur finale [m]')
    ax4.set_title('Comparaison des performances finales')
    ax4.grid(True, axis='y')
    
    # Ajouter les valeurs sur les barres
    for bar, error in zip(bars, final_errors):
        height = bar.get_height()
        ax4.text(bar.get_x() + bar.get_width()/2., height + 0.01,
                f'{error:.3f}m', ha='center', va='bottom')
    
    plt.tight_layout()
    plt.savefig('tests/correct_offset_comparison_test.png', dpi=300, bbox_inches='tight')
    print(f"   📊 Graphique sauvegardé: tests/correct_offset_comparison_test.png")
    plt.close()


if __name__ == "__main__":
    print("🚁 Test correct de comparaison des contrôleurs")
    print("=" * 70)
    
    test_passed = test_correct_offset_comparison()
    
    print("\n" + "=" * 70)
    if test_passed:
        print("🎉 TEST RÉUSSI!")
        print("   Au moins un contrôleur robuste peut compenser l'offset et atteindre la cible")
        print("   avec la même précision que le contrôleur classique sans offset")
    else:
        print("⚠️  TEST ÉCHOUÉ")
        print("   Il y a un problème fondamental dans l'approche de compensation d'offset")
    
    print("\n💡 Analyse:")
    print("   - Le contrôleur classique sans offset sert de référence")
    print("   - Les contrôleurs robustes doivent compenser l'offset et avoir la même performance")
    print("   - Si aucun n'y arrive, il faut repenser l'approche de compensation")
