#!/usr/bin/env python3
"""
Analyse détaillée des performances des contrôleurs de drone
Affiche les graphiques et explique les résultats
"""

import matplotlib.pyplot as plt
import matplotlib.image as mpimg
import numpy as np
import os

def display_analysis_results():
    """Affiche les résultats d'analyse des contrôleurs"""
    print("🔍 ANALYSE DÉTAILLÉE DES PERFORMANCES DES CONTRÔLEURS")
    print("=" * 70)
    
    # Vérifier que les images existent
    detailed_img = "tests/controller_detailed_analysis.png"
    realtime_img = "tests/controller_real_time_errors.png"
    
    if not os.path.exists(detailed_img):
        print(f"❌ Image non trouvée: {detailed_img}")
        return
    
    if not os.path.exists(realtime_img):
        print(f"❌ Image non trouvée: {realtime_img}")
        return
    
    print("📊 IMAGES GÉNÉRÉES:")
    print(f"   ✅ Analyse détaillée: {detailed_img}")
    print(f"   ✅ Erreurs temps réel: {realtime_img}")
    
    # Afficher les images
    print("\n🖼️  AFFICHAGE DES ANALYSES:")
    
    # Image 1: Analyse détaillée
    print("   📈 Image 1: Analyse détaillée des contrôleurs")
    img1 = mpimg.imread(detailed_img)
    fig1, ax1 = plt.subplots(figsize=(16, 10))
    ax1.imshow(img1)
    ax1.axis('off')
    ax1.set_title('Analyse Détaillée des Contrôleurs', fontsize=16, fontweight='bold')
    plt.tight_layout()
    
    # Image 2: Erreurs en temps réel
    print("   📈 Image 2: Évolution des erreurs en temps réel")
    img2 = mpimg.imread(realtime_img)
    fig2, ax2 = plt.subplots(figsize=(16, 8))
    ax2.imshow(img2)
    ax2.axis('off')
    ax2.set_title('Évolution des Erreurs en Temps Réel', fontsize=16, fontweight='bold')
    plt.tight_layout()
    
    # Affichage séquentiel
    plt.figure(fig1.number)
    plt.pause(3.0)
    plt.close(fig1)
    
    plt.figure(fig2.number)
    plt.pause(3.0)
    plt.close(fig2)
    
    print("   ✅ Images affichées et fermées automatiquement")
    
    # Analyse des résultats
    print("\n📋 ANALYSE DES RÉSULTATS:")
    print("=" * 50)
    
    print("🚁 VOL STATIONNAIRE:")
    print("   ✅ Erreur finale: 4.75cm (acceptable)")
    print("   ✅ Stabilité: excellente (std = 1.1mm)")
    print("   ❌ Erreur maximale: 1.00m (trop élevée)")
    print("   📊 Conclusion: Stable mais avec des dépassements importants")
    
    print("\n🎯 SUIVI DE TRAJECTOIRE:")
    print("   ❌ Erreur moyenne: 12.35m (très élevée)")
    print("   ❌ Erreur maximale: 54.42m (catastrophique)")
    print("   ❌ Erreur finale: 54.42m (divergence totale)")
    print("   📊 Conclusion: Le contrôleur diverge complètement")
    
    print("\n🚨 PROBLÈMES IDENTIFIÉS:")
    print("   1. Les tests 'passants' utilisent des critères trop permissifs")
    print("   2. Le vol stationnaire semble stable mais a des dépassements")
    print("   3. Le suivi de trajectoire diverge complètement")
    print("   4. Les gains PID actuels sont insuffisants pour la stabilité")
    
    print("\n🔧 RECOMMANDATIONS:")
    print("   1. Réduire les gains PID pour plus de stabilité")
    print("   2. Ajouter des limitations plus strictes sur les angles")
    print("   3. Implémenter un contrôleur en cascade plus robuste")
    print("   4. Ajouter des filtres pour réduire le bruit")
    
    print("\n📊 RÉSUMÉ:")
    print("   ❌ VOL STATIONNAIRE: Partiellement stable (dépassements)")
    print("   ❌ SUIVI TRAJECTOIRE: Complètement instable (divergence)")
    print("   ❌ GLOBAL: Les contrôleurs nécessitent une refonte complète")
    
    return {
        'hover_stable': False,  # Dépassements trop importants
        'trajectory_stable': False,  # Divergence totale
        'overall_performance': 'Poor'
    }

def run_quick_test():
    """Lance un test rapide pour vérifier l'état actuel"""
    print("\n🧪 TEST RAPIDE DE VALIDATION:")
    print("=" * 40)
    
    try:
        from tests.test_controllers import test_controller_real_time_errors
        result = test_controller_real_time_errors()
        
        print(f"   📊 Résultats du test rapide:")
        print(f"      Vol stationnaire: {'✅' if result['hover_ok'] else '❌'}")
        print(f"      Suivi trajectoire: {'✅' if result['traj_ok'] else '❌'}")
        
        return result
        
    except Exception as e:
        print(f"   ❌ Erreur lors du test: {e}")
        return None

if __name__ == "__main__":
    # Analyse des résultats
    analysis = display_analysis_results()
    
    # Test rapide optionnel
    print("\n" + "=" * 70)
    choice = input("Voulez-vous lancer un test rapide de validation ? (o/n): ")
    
    if choice.lower() in ['o', 'oui', 'y', 'yes']:
        test_result = run_quick_test()
        if test_result:
            print(f"\n🎯 RÉSULTAT FINAL: {'✅ STABLE' if test_result['hover_ok'] and test_result['traj_ok'] else '❌ INSTABLE'}")
    
    print("\n🔍 Analyse terminée. Vérifiez les images générées dans le dossier 'tests/'")
