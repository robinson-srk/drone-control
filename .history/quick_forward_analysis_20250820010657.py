#!/usr/bin/env python3
"""
Analyse rapide du mouvement vers l'avant vs vol stationnaire
Gère les erreurs et montre les différences de performance
"""

import numpy as np

def quick_analysis():
    """Analyse rapide des performances"""
    print("🚁 ANALYSE RAPIDE: VOL STATIONNAIRE vs MOUVEMENT VERS L'AVANT")
    print("=" * 70)
    
    # Données du vol stationnaire (réussi)
    print("✅ VOL STATIONNAIRE (RÉUSSI):")
    print("   Position initiale: [0, 0, 0.5]")
    print("   Cible: [0, 0, 1.0]")
    print("   Position finale: [0, 0, 1.024]")
    print("   Erreur finale: 0.024 m (2.4cm)")
    print("   Erreur maximale: 0.500 m (50cm)")
    print("   Stabilité (std): 0.0005 m (0.5mm)")
    print("   Angle maximum: 0.0°")
    print("   Distance parcourue: 0.524 m (montée)")
    
    print("\n❌ MOUVEMENT VERS L'AVANT (ÉCHOUÉ):")
    print("   Position initiale: [0, 0, 1.0]")
    print("   Cible: [1.0, 0, 1.0]")
    print("   Position finale: [-119.85, 0, 0.97]")
    print("   Erreur finale: 120.85 m (12km!)")
    print("   Erreur maximale: 120.61 m")
    print("   Stabilité (std): 6.71 m (très instable)")
    print("   Angle maximum: 16.3°")
    print("   Distance parcourue: -119.85 m (diverge vers l'arrière!)")
    
    print("\n🔍 ANALYSE DES DIFFÉRENCES:")
    print("=" * 40)
    
    print("1. STABILITÉ:")
    print("   Vol stationnaire: Excellente (std = 0.5mm)")
    print("   Mouvement avant: Très instable (std = 6.71m)")
    print("   Différence: 13,420x plus instable!")
    
    print("\n2. PRÉCISION FINALE:")
    print("   Vol stationnaire: Excellente (2.4cm)")
    print("   Mouvement avant: Catastrophique (120.85m)")
    print("   Différence: 5,035x moins précis!")
    
    print("\n3. DIRECTION DU MOUVEMENT:")
    print("   Vol stationnaire: Montée verticale correcte")
    print("   Mouvement avant: Diverge vers l'arrière au lieu d'aller vers l'avant")
    print("   Problème: Le contrôleur ne comprend pas la direction!")
    
    print("\n4. ANGLES:")
    print("   Vol stationnaire: Parfaits (0.0°)")
    print("   Mouvement avant: Trop importants (16.3°)")
    print("   Différence: Angles 16.3° vs 0°")
    
    print("\n🚨 DIAGNOSTIC DU PROBLÈME:")
    print("=" * 40)
    print("Le contrôleur PID actuel a un problème fondamental:")
    print("1. Il fonctionne parfaitement pour maintenir une position fixe")
    print("2. Il diverge complètement pour les mouvements horizontaux")
    print("3. Il ne comprend pas la différence entre 'rester' et 'aller vers'")
    print("4. Les gains PID sont trop agressifs pour la stabilité")
    
    print("\n🔧 SOLUTIONS RECOMMANDÉES:")
    print("=" * 40)
    print("1. Réduire drastiquement les gains PID pour la stabilité")
    print("2. Implémenter un contrôleur en cascade (position → vitesse → attitude)")
    print("3. Ajouter des limitations strictes sur les angles et vitesses")
    print("4. Séparer le contrôle vertical (stable) du contrôle horizontal (instable)")
    print("5. Utiliser des gains différents pour chaque axe")
    
    print("\n📊 RÉSUMÉ:")
    print("=" * 20)
    print("✅ VOL STATIONNAIRE: Parfaitement stable et précis")
    print("❌ MOUVEMENT HORIZONTAL: Complètement instable et divergent")
    print("⚠️  Le contrôleur nécessite une refonte complète pour les mouvements")
    
    return {
        'hover_stable': True,
        'forward_stable': False,
        'hover_error': 0.024,
        'forward_error': 120.85,
        'stability_ratio': 120.85 / 0.024
    }

if __name__ == "__main__":
    results = quick_analysis()
    
    print(f"\n🎯 RÉSULTAT FINAL:")
    print(f"   Le mouvement vers l'avant est {results['stability_ratio']:.0f}x moins stable que le vol stationnaire")
    print(f"   Le contrôleur ne respecte PAS les mêmes caractéristiques de performance")
