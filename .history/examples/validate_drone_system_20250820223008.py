#!/usr/bin/env python3
"""
Script de validation complète du système de drone FPV
Lance tous les tests et génère un rapport complet
"""

import sys
import os
import subprocess
import time
from pathlib import Path
import importlib.util

# Ajouter les chemins nécessaires
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'tests'))

# Créer les dossiers de sortie si nécessaire
os.makedirs('tests', exist_ok=True)
os.makedirs('results', exist_ok=True)


def print_header(title):
    """Affiche un en-tête formaté"""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def print_section(title):
    """Affiche une section formatée"""
    print(f"\n📋 {title}")
    print("-" * 50)


def load_and_run_test_module(module_path, module_name):
    """
    Charge et exécute un module de test
    
    Args:
        module_path: Chemin vers le fichier du module
        module_name: Nom du module pour l'affichage
        
    Returns:
        bool: True si tous les tests ont réussi
    """
    try:
        # Vérifier que le fichier existe
        if not os.path.exists(module_path):
            print(f"❌ Module {module_name} non trouvé: {module_path}")
            return False
        
        # Charger le module dynamiquement
        spec = importlib.util.spec_from_file_location(module_name, module_path)
        module = importlib.util.module_from_spec(spec)
        
        # Exécuter le module
        spec.loader.exec_module(module)
        
        # Lancer les tests si la fonction run_all_tests existe
        if hasattr(module, 'run_all_tests'):
            return module.run_all_tests()
        else:
            print(f"⚠️ Fonction run_all_tests non trouvée dans {module_name}")
            return False
            
    except Exception as e:
        print(f"❌ Erreur lors de l'exécution de {module_name}: {e}")
        return False


def check_dependencies():
    """Vérifie que toutes les dépendances sont installées"""
    print_section("Vérification des Dépendances")
    
    required_packages = ['numpy', 'matplotlib']
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
            print(f"✅ {package} : installé")
        except ImportError:
            print(f"❌ {package} : MANQUANT")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\n❌ Packages manquants: {', '.join(missing_packages)}")
        print("   Installez-les avec: pip install -r requirements.txt")
        return False
    
    print("✅ Toutes les dépendances sont installées")
    return True


def check_file_structure():
    """Vérifie la structure des fichiers"""
    print_section("Vérification de la Structure")
    
    required_files = [
        'src/drone_model.py',
        'src/controllers.py',
        'tests/test_drone_model.py',
        'tests/test_controllers.py',
        'tests/test_integration.py',
        'requirements.txt'
    ]
    
    missing_files = []
    
    for file_path in required_files:
        if os.path.exists(file_path):
            print(f"✅ {file_path}")
        else:
            print(f"❌ {file_path} : MANQUANT")
            missing_files.append(file_path)
    
    if missing_files:
        print(f"\n❌ Fichiers manquants: {len(missing_files)}")
        return False
    
    print("✅ Structure des fichiers correcte")
    return True


def run_quick_smoke_test():
    """Lance un test rapide pour vérifier que le système fonctionne"""
    print_section("Test de Fonctionnement Rapide")
    
    try:
        import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from src.core.drone_model import DroneModel
from src.core.controllers import DroneController
        
        # Test basique
        print("   Initialisation du drone...")
        drone = DroneModel(mass=1.0, dt=0.01)
        
        print("   Initialisation du contrôleur...")
        controller = DroneController(mass=1.0)
        
        print("   Test de simulation basique...")
        target = [0, 0, 1]
        for _ in range(10):
            state = drone.get_state()
            thrust, torques = controller.compute_control(state, target, dt=0.01)
            drone.step(thrust, torques)
        
        print("✅ Test de fonctionnement rapide réussi")
        return True
        
    except Exception as e:
        print(f"❌ Test de fonctionnement échoué: {e}")
        return False


def generate_system_report():
    """Génère un rapport système"""
    print_section("Informations Système")
    
    import platform
    import numpy as np
    import matplotlib
    
    print(f"   Python: {platform.python_version()}")
    print(f"   Système: {platform.system()} {platform.release()}")
    print(f"   Processeur: {platform.processor()}")
    print(f"   NumPy: {np.__version__}")
    print(f"   Matplotlib: {matplotlib.__version__}")
    
    # Test de performance basique
    print("   Test de performance...")
    start_time = time.time()
    
    # Opération matricielle simple
    for _ in range(1000):
        a = np.random.rand(100, 100)
        b = np.random.rand(100, 100)
        c = np.dot(a, b)
    
    duration = time.time() - start_time
    print(f"   Performance NumPy: {duration:.3f} s (1000 multiplications 100x100)")
    
    if duration > 5.0:
        print("⚠️ Performance NumPy lente, les simulations peuvent être ralenties")
    else:
        print("✅ Performance NumPy acceptable")


def main():
    """Fonction principale de validation"""
    start_time = time.time()
    
    print_header("🚁 VALIDATION COMPLÈTE DU SYSTÈME DRONE FPV")
    print("🔍 Ce script valide l'ensemble du système de simulation de drone")
    print("📊 Génération de rapports et graphiques de validation")
    
    # Résultats des tests
    test_results = {}
    
    # 1. Vérifications préliminaires
    print_header("PHASE 1: VÉRIFICATIONS PRÉLIMINAIRES")
    
    test_results['dependencies'] = check_dependencies()
    test_results['file_structure'] = check_file_structure()
    test_results['smoke_test'] = run_quick_smoke_test()
    
    generate_system_report()
    
    # Vérifier si on peut continuer
    if not all([test_results['dependencies'], test_results['file_structure']]):
        print_header("❌ VALIDATION ÉCHOUÉE")
        print("⚠️ Des problèmes critiques empêchent la validation complète")
        print("🔧 Corrigez les erreurs ci-dessus et relancez la validation")
        return False
    
    # 2. Tests unitaires
    print_header("PHASE 2: TESTS UNITAIRES")
    
    print("🧪 Tests du modèle de drone...")
    test_results['drone_model'] = load_and_run_test_module(
        'tests/test_drone_model.py', 'test_drone_model'
    )
    
    print("\n🎮 Tests des contrôleurs PID...")
    test_results['controllers'] = load_and_run_test_module(
        'tests/test_controllers.py', 'test_controllers'
    )
    
    # 3. Tests d'intégration
    print_header("PHASE 3: TESTS D'INTÉGRATION")
    
    print("🔗 Tests d'intégration système complet...")
    test_results['integration'] = load_and_run_test_module(
        'tests/test_integration.py', 'test_integration'
    )
    
    # 4. Rapport final
    print_header("RAPPORT FINAL DE VALIDATION")
    
    total_time = time.time() - start_time
    
    # Compter les résultats
    total_tests = len(test_results)
    passed_tests = sum(test_results.values())
    failed_tests = total_tests - passed_tests
    
    print(f"⏱️  Temps total de validation: {total_time:.1f} secondes")
    print(f"📊 Tests exécutés: {total_tests}")
    print(f"✅ Tests réussis: {passed_tests}")
    print(f"❌ Tests échoués: {failed_tests}")
    print()
    
    # Détail des résultats
    print("📋 Détail des résultats:")
    test_names = {
        'dependencies': 'Dépendances',
        'file_structure': 'Structure des fichiers',
        'smoke_test': 'Test de fonctionnement',
        'drone_model': 'Tests du modèle de drone',
        'controllers': 'Tests des contrôleurs',
        'integration': 'Tests d\'intégration'
    }
    
    for key, result in test_results.items():
        status = "✅ RÉUSSI" if result else "❌ ÉCHOUÉ"
        print(f"   {test_names[key]}: {status}")
    
    print()
    
    # Conclusion
    if failed_tests == 0:
        print("🎉 VALIDATION COMPLÈTE RÉUSSIE !")
        print("✨ Le système de drone FPV est fonctionnel et validé")
        print("🚁 Vous pouvez maintenant utiliser le simulateur en toute confiance")
        print()
        print("📁 Fichiers générés:")
        print("   📊 tests/drone_model_validation.png - Validation du modèle")
        print("   📈 tests/controller_performance.png - Performance des contrôleurs")
        print("   🔗 tests/integration_tests.png - Tests d'intégration")
        print()
        print("🚀 Pour utiliser le simulateur:")
        print("   python -m tests.test_integration")
        print("   ou lancez un des scripts de test individuels")
        
    else:
        print("❌ VALIDATION PARTIELLEMENT ÉCHOUÉE")
        print("⚠️ Certains composants ont des problèmes qui doivent être corrigés")
        print("🔧 Consultez les détails ci-dessus pour identifier les problèmes")
        
        if test_results.get('drone_model', False) and test_results.get('controllers', False):
            print("💡 Les composants de base fonctionnent, vous pouvez faire des tests limités")
    
    print_header("FIN DE LA VALIDATION")
    
    return failed_tests == 0


if __name__ == "__main__":
    try:
        success = main()
        exit_code = 0 if success else 1
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\n⏹️ Validation interrompue par l'utilisateur")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n💥 Erreur inattendue: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
