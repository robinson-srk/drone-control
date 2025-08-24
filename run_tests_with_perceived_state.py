#!/usr/bin/env python3
"""
Script simple pour lancer les tests des contrôleurs avec état perçu
"""

import sys
import os

# Ajouter le répertoire parent au path
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '.'))

# Importer et lancer les tests
from tests.test_controllers_with_perceived_state import run_all_tests

if __name__ == "__main__":
    print("🚀 Lancement des tests des contrôleurs avec état perçu...")
    print("=" * 60)
    
    try:
        passed, failed = run_all_tests()
        print(f"\n🎯 Résumé: {passed} tests réussis, {failed} tests échoués")
        
        if failed == 0:
            print("🎉 Tous les tests sont passés avec succès !")
            sys.exit(0)
        else:
            print("❌ Certains tests ont échoué.")
            sys.exit(1)
            
    except Exception as e:
        print(f"💥 Erreur lors de l'exécution des tests: {e}")
        sys.exit(1)
