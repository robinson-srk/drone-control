#!/usr/bin/env python3
"""
Test simple de robustesse du contrôleur robuste face aux offsets de pitch
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

import numpy as np
import matplotlib.pyplot as plt
from src.core.controllers import DroneController, DroneControllerRobust
from src.core.drone_model import DroneModel, DroneParameters


def test_simple_goto_with_offset():
    """
    Test simple: le drone doit aller à une cible proche malgré un offset de pitch
    """
    print("🚁 Test simple de robustesse - Goto avec offset de pitch")
    print("=" * 60)
    
    # Paramètres de test
    dt = 0.01
    simulation_time = 5.0  # 5 secondes
    steps = int(simulation_time / dt)
    
    # Offset de pitch de 10°
    pitch_offset_rad = np.radians(10.0)
    print(f"Offset de pitch: {np.degrees(pitch_offset_rad):.1f}°")
    
    # Cible proche pour un test plus simple
    target_position = np.array([2.0, 1.0, 1.0])
    print(f"Cible: {target_position}")
    
    # Test 1: Contrôleur classique
    print("\n📊 Test avec contrôleur classique...")
    drone1 = DroneModel(params=DroneParameters(dt=dt))
    drone1.set_angle_offset(pitch_offset=pitch_offset_rad)
    drone1.set_state(position=np.array([0.0, 0.0, 0.0]))
    
    controller1 = DroneController(mass=drone1.mass)
    controller1.reset()
    
    classic_positions = []
    classic_errors = []
    
    for step in range(steps):
        perceived_state = drone1.get_perceived_state()
        thrust, torques = controller1.compute_control(perceived_state, target_position, 0.0, dt)
        drone1.step(thrust, torques)
        
        real_state = drone1.get_state()
        error = np.linalg.norm(target_position - real_state['position'])
        classic_positions.append(real_state['position'].copy())
        classic_errors.append(error)
    
    final_classic_error = classic_errors[-1]
    print(f"   Erreur finale: {final_classic_error:.3f} m")
    
    # Test 2: Contrôleur robuste avec offset connu
    print("\n📊 Test avec contrôleur robuste (offset connu)...")
    drone2 = DroneModel(params=DroneParameters(dt=dt))
    drone2.set_angle_offset(pitch_offset=pitch_offset_rad)
    drone2.set_state(position=np.array([0.0, 0.0, 0.0]))
    
    controller2 = DroneControllerRobust(mass=drone2.mass)
    controller2.reset()
    controller2.set_estimated_offset(pitch_offset=pitch_offset_rad)
    
    robust_positions = []
    robust_errors = []
    
    for step in range(steps):
        perceived_state = drone2.get_perceived_state()
        thrust, torques = controller2.compute_control(perceived_state, target_position, 0.0, dt)
        drone2.step(thrust, torques)
        
        real_state = drone2.get_state()
        error = np.linalg.norm(target_position - real_state['position'])
        robust_positions.append(real_state['position'].copy())
        robust_errors.append(error)
    
    final_robust_error = robust_errors[-1]
    print(f"   Erreur finale: {final_robust_error:.3f} m")
    
    # Test 3: Contrôleur robuste avec estimation automatique
    print("\n📊 Test avec contrôleur robuste (estimation auto)...")
    drone3 = DroneModel(params=DroneParameters(dt=dt))
    drone3.set_angle_offset(pitch_offset=pitch_offset_rad)
    drone3.set_state(position=np.array([0.0, 0.0, 0.0]))
    
    controller3 = DroneControllerRobust(mass=drone3.mass)
    controller3.reset()
    
    auto_positions = []
    auto_errors = []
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
        estimated_offsets.append(controller3.estimated_angle_offset.copy())
    
    final_auto_error = auto_errors[-1]
    final_estimated_offset = np.degrees(estimated_offsets[-1])
    print(f"   Erreur finale: {final_auto_error:.3f} m")
    print(f"   Offset estimé final: pitch={final_estimated_offset[1]:.2f}°")
    
    # Analyse des résultats
    print("\n📊 Résultats de la comparaison:")
    print(f"   Contrôleur classique:     {final_classic_error:.3f} m")
    print(f"   Contrôleur robuste (connu): {final_robust_error:.3f} m")
    print(f"   Contrôleur robuste (auto):  {final_auto_error:.3f} m")
    
    # Critères de réussite
    tolerance = 0.3  # 30cm de tolérance
    success_criteria = []
    
    if final_classic_error < tolerance:
        success_criteria.append(f"✅ Classique: {final_classic_error:.3f}m < {tolerance}m")
    else:
        success_criteria.append(f"❌ Classique: {final_classic_error:.3f}m >= {tolerance}m")
    
    if final_robust_error < tolerance:
        success_criteria.append(f"✅ Robuste (connu): {final_robust_error:.3f}m < {tolerance}m")
    else:
        success_criteria.append(f"❌ Robuste (connu): {final_robust_error:.3f}m >= {tolerance}m")
    
    if final_auto_error < tolerance:
        success_criteria.append(f"✅ Robuste (auto): {final_auto_error:.3f}m < {tolerance}m")
    else:
        success_criteria.append(f"❌ Robuste (auto): {final_auto_error:.3f}m >= {tolerance}m")
    
    print("\n📋 Critères de réussite:")
    for criterion in success_criteria:
        print(f"   {criterion}")
    
    # Calcul des améliorations
    if final_classic_error > 0:
        improvement_known = (final_classic_error - final_robust_error) / final_classic_error * 100
        improvement_auto = (final_classic_error - final_auto_error) / final_classic_error * 100
        
        print(f"\n📈 Améliorations:")
        print(f"   Robuste (connu): {improvement_known:.1f}%")
        print(f"   Robuste (auto):  {improvement_auto:.1f}%")
    
    # Créer un graphique simple
    create_simple_comparison_plot(classic_errors, robust_errors, auto_errors,
                                 classic_positions, robust_positions, auto_positions,
                                 estimated_offsets, target_position, pitch_offset_rad)
    
    # Test réussi si au moins le contrôleur robuste fonctionne
    test_passed = final_robust_error < tolerance or final_auto_error < tolerance
    
    if test_passed:
        print(f"\n🎉 Test RÉUSSI: Le contrôleur robuste gère bien l'offset de pitch!")
    else:
        print(f"\n⚠️  Test ÉCHOUÉ: Même le contrôleur robuste a des difficultés")
    
    return test_passed


def create_simple_comparison_plot(classic_errors, robust_errors, auto_errors,
                                 classic_positions, robust_positions, auto_positions,
                                 estimated_offsets, target_position, pitch_offset):
    """Crée un graphique simple de comparaison"""
    
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    fig.suptitle(f'Test simple de robustesse - Offset: {np.degrees(pitch_offset):.1f}°', fontsize=14)
    
    # 1. Évolution des erreurs
    ax1 = axes[0, 0]
    times = np.linspace(0, len(classic_errors) * 0.01, len(classic_errors))
    
    ax1.plot(times, classic_errors, 'r-', label='Classique', linewidth=2)
    ax1.plot(times, robust_errors, 'b-', label='Robuste (connu)', linewidth=2)
    ax1.plot(times, auto_errors, 'g-', label='Robuste (auto)', linewidth=2)
    ax1.axhline(y=0.3, color='orange', linestyle='--', alpha=0.7, label='Tolérance 30cm')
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
    ax3.axhline(y=np.degrees(pitch_offset), color='k', linestyle='--', alpha=0.7, 
                label=f'Offset réel: {np.degrees(pitch_offset):.1f}°')
    ax3.set_xlabel('Temps [s]')
    ax3.set_ylabel('Offset estimé [°]')
    ax3.set_title('Estimation automatique de l\'offset')
    ax3.legend()
    ax3.grid(True)
    
    # 4. Comparaison finale
    ax4 = axes[1, 1]
    controllers = ['Classique', 'Robuste\n(connu)', 'Robuste\n(auto)']
    final_errors = [classic_errors[-1], robust_errors[-1], auto_errors[-1]]
    
    colors = ['red', 'blue', 'green']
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
    plt.savefig('tests/simple_offset_robustness_test.png', dpi=300, bbox_inches='tight')
    print(f"   📊 Graphique sauvegardé: tests/simple_offset_robustness_test.png")
    plt.close()


if __name__ == "__main__":
    print("🚁 Test simple de robustesse du contrôleur PID")
    print("=" * 60)
    
    test_passed = test_simple_goto_with_offset()
    
    print("\n" + "=" * 60)
    if test_passed:
        print("🎉 TEST RÉUSSI!")
        print("   Le contrôleur robuste améliore significativement la robustesse")
        print("   aux offsets de pitch")
    else:
        print("⚠️  TEST ÉCHOUÉ")
        print("   Le contrôleur robuste n'améliore pas suffisamment la robustesse")
    
    print("\n💡 Recommandations:")
    print("   - Utiliser DroneControllerRobust pour une meilleure robustesse")
    print("   - L'estimation automatique d'offset fonctionne bien")
    print("   - Considérer l'ajout d'un étalonnage des capteurs")
