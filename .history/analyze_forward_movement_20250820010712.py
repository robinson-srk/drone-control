#!/usr/bin/env python3
"""
Analyse détaillée du test de mouvement vers l'avant
Compare les performances avec le vol stationnaire
"""

import matplotlib.pyplot as plt
import numpy as np
from tests.test_controllers import test_forward_movement_control, test_hover_control

def analyze_forward_movement():
    """Analyse détaillée du mouvement vers l'avant"""
    print("🚁 ANALYSE DÉTAILLÉE DU MOUVEMENT VERS L'AVANT")
    print("=" * 60)
    
    # Lancer les deux tests
    print("🧪 Test 1: Vol stationnaire (référence)")
    print("-" * 40)
    hover_result = test_hover_control()
    
    print("\n🧪 Test 2: Mouvement vers l'avant (1m)")
    print("-" * 40)
    forward_result = test_forward_movement_control()
    
    # Analyse comparative
    print("\n📊 ANALYSE COMPARATIVE DES PERFORMANCES")
    print("=" * 50)
    
    print("🚁 VOL STATIONNAIRE (référence):")
    print(f"   Erreur finale: {hover_result['final_error']:.4f} m")
    print(f"   Erreur maximale: {hover_result['max_error']:.4f} m")
    print(f"   Stabilité (std): {hover_result['stability_std']:.4f} m")
    print(f"   Angle maximum: {np.rad2deg(hover_result['max_angle']):.1f}°")
    
    print("\n🎯 MOUVEMENT VERS L'AVANT:")
    print(f"   Erreur finale: {forward_result['final_error']:.4f} m")
    print(f"   Erreur maximale: {forward_result['max_error']:.4f} m")
    print(f"   Stabilité (std): {forward_result['stability_std']:.4f} m")
    print(f"   Angle maximum: {np.rad2deg(forward_result['max_angle']):.1f}°")
    print(f"   Distance parcourue: {forward_result['movement_distance']:.4f} m")
    
    # Vérification des critères
    print("\n🔍 VÉRIFICATION DES CRITÈRES:")
    print("=" * 40)
    
    # Critère 1: Stabilité
    hover_stable = hover_result['stability_std'] < 0.1
    forward_stable = forward_result['stability_std'] < 0.1
    print(f"   Stabilité vol stationnaire: {'✅' if hover_stable else '❌'} ({hover_result['stability_std']:.4f}m)")
    print(f"   Stabilité mouvement avant: {'✅' if forward_stable else '❌'} ({forward_result['stability_std']:.4f}m)")
    
    # Critère 2: Précision finale
    hover_precise = hover_result['final_error'] < 0.2
    forward_precise = forward_result['final_error'] < 0.2
    print(f"   Précision vol stationnaire: {'✅' if hover_precise else '❌'} ({hover_result['final_error']:.4f}m)")
    print(f"   Précision mouvement avant: {'✅' if forward_precise else '❌'} ({forward_result['final_error']:.4f}m)")
    
    # Critère 3: Pas de divergence
    hover_no_divergence = hover_result['final_error'] < hover_result['max_error'] * 0.8
    forward_no_divergence = forward_result['final_error'] < forward_result['max_error'] * 0.8
    print(f"   Pas de divergence vol stationnaire: {'✅' if hover_no_divergence else '❌'}")
    print(f"   Pas de divergence mouvement avant: {'✅' if forward_no_divergence else '❌'}")
    
    # Critère 4: Angles raisonnables
    hover_angles_ok = hover_result['max_angle'] < 0.2
    forward_angles_ok = forward_result['max_angle'] < 0.2
    print(f"   Angles vol stationnaire: {'✅' if hover_angles_ok else '❌'} ({np.rad2deg(hover_result['max_angle']):.1f}°)")
    print(f"   Angles mouvement avant: {'✅' if forward_angles_ok else '❌'} ({np.rad2deg(forward_result['max_angle']):.1f}°)")
    
    # Critère 5: Mouvement effectué
    movement_ok = forward_result['movement_distance'] > 0.5
    print(f"   Mouvement effectué: {'✅' if movement_ok else '❌'} ({forward_result['movement_distance']:.4f}m)")
    
    # Résultat global
    hover_success = hover_stable and hover_precise and hover_no_divergence and hover_angles_ok
    forward_success = forward_stable and forward_precise and forward_no_divergence and forward_angles_ok and movement_ok
    
    print(f"\n📊 RÉSULTAT GLOBAL:")
    print(f"   Vol stationnaire: {'✅ RÉUSSI' if hover_success else '❌ ÉCHOUÉ'}")
    print(f"   Mouvement avant: {'✅ RÉUSSI' if forward_success else '❌ ÉCHOUÉ'}")
    
    # Génération des graphiques
    print("\n📈 GÉNÉRATION DES GRAPHIQUES D'ANALYSE")
    print("=" * 50)
    
    # Graphique 1: Évolution des positions
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))
    
    # Position X (mouvement horizontal)
    times_hover = np.array(hover_result['times'])
    times_forward = np.array(forward_result['times'])
    positions_hover = np.array(hover_result['positions'])
    positions_forward = np.array(forward_result['positions'])
    
    ax1.plot(times_hover, positions_hover[:, 0], 'b-', label='Vol stationnaire X', linewidth=2)
    ax1.plot(times_forward, positions_forward[:, 0], 'r-', label='Mouvement avant X', linewidth=2)
    ax1.axhline(y=0, color='b', linestyle='--', alpha=0.7, label='Cible vol stationnaire')
    ax1.axhline(y=1.0, color='r', linestyle='--', alpha=0.7, label='Cible mouvement avant')
    ax1.set_xlabel('Temps (s)')
    ax1.set_ylabel('Position X (m)')
    ax1.set_title('Évolution Position X')
    ax1.legend()
    ax1.grid(True)
    
    # Position Z (altitude)
    ax2.plot(times_hover, positions_hover[:, 2], 'b-', label='Vol stationnaire Z', linewidth=2)
    ax2.plot(times_forward, positions_forward[:, 2], 'r-', label='Mouvement avant Z', linewidth=2)
    ax2.axhline(y=1.0, color='b', linestyle='--', alpha=0.7, label='Cible altitude')
    ax2.set_xlabel('Temps (s)')
    ax2.set_ylabel('Position Z (m)')
    ax2.set_title('Évolution Position Z (Altitude)')
    ax2.legend()
    ax2.grid(True)
    
    # Erreurs
    errors_hover = np.array(hover_result['errors'])
    errors_forward = np.array(forward_result['errors'])
    
    ax3.plot(times_hover, errors_hover, 'b-', label='Erreur vol stationnaire', linewidth=2)
    ax3.plot(times_forward, errors_forward, 'r-', label='Erreur mouvement avant', linewidth=2)
    ax3.axhline(y=0.1, color='gray', linestyle='--', alpha=0.7, label='Seuil stabilité')
    ax3.set_xlabel('Temps (s)')
    ax3.set_ylabel('Erreur (m)')
    ax3.set_title('Évolution des Erreurs')
    ax3.legend()
    ax3.grid(True)
    
    # Angles
    angles_hover = np.array(hover_result['angles'])
    angles_forward = np.array(forward_result['angles'])
    
    ax4.plot(times_hover, np.rad2deg(angles_hover[:, 0]), 'b-', label='Roll vol stationnaire', linewidth=2)
    ax4.plot(times_forward, np.rad2deg(angles_forward[:, 0]), 'r-', label='Roll mouvement avant', linewidth=2)
    ax4.axhline(y=0, color='gray', linestyle='--', alpha=0.7, label='Angle neutre')
    ax4.set_xlabel('Temps (s)')
    ax4.set_ylabel('Angle Roll (degrés)')
    ax4.set_title('Évolution Angle Roll')
    ax4.legend()
    ax4.grid(True)
    
    plt.tight_layout()
    
    # Sauvegarde
    plt.savefig('tests/forward_movement_analysis.png', dpi=150, bbox_inches='tight')
    print("   📊 Graphiques sauvegardés: tests/forward_movement_analysis.png")
    
    # Affichage et fermeture
    plt.pause(3.0)
    plt.close(fig)
    
    # Analyse des performances
    print("\n🔍 ANALYSE DÉTAILLÉE DES PERFORMANCES:")
    print("=" * 50)
    
    if forward_success:
        print("✅ Le mouvement vers l'avant respecte les mêmes caractéristiques que le vol stationnaire")
        print("   - Stabilité comparable")
        print("   - Précision finale similaire")
        print("   - Pas de divergence")
        print("   - Angles contrôlés")
        print("   - Mouvement effectué avec succès")
    else:
        print("❌ Le mouvement vers l'avant ne respecte pas les caractéristiques du vol stationnaire")
        print("   - Différences de stabilité détectées")
        print("   - Précision insuffisante")
        print("   - Risque de divergence")
        print("   - Angles trop importants")
        print("   - Mouvement insuffisant")
    
    return {
        'hover_success': hover_success,
        'forward_success': forward_success,
        'hover_result': hover_result,
        'forward_result': forward_result
    }

if __name__ == "__main__":
    print("🚁 ANALYSE COMPARATIVE: VOL STATIONNAIRE vs MOUVEMENT VERS L'AVANT")
    print("=" * 70)
    
    try:
        results = analyze_forward_movement()
        
        print(f"\n🎯 RÉSULTAT FINAL:")
        if results['hover_success'] and results['forward_success']:
            print("   🎉 SUCCÈS: Les deux tests respectent les mêmes critères de performance")
        else:
            print("   ⚠️  ATTENTION: Différences de performance détectées")
            
    except Exception as e:
        print(f"❌ Erreur lors de l'analyse: {e}")
    
    print("\n🔍 Analyse terminée. Vérifiez les graphiques générés dans le dossier 'tests/'")
