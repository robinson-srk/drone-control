#!/usr/bin/env python3
"""
Script de test complet pour l'interface WebSocket iBus.

Ce script exécute tous les tests disponibles :
- Test du serveur WebSocket
- Test rapide de l'interface
- Test complet de l'interface
"""

import asyncio
import subprocess
import sys
import os
import time
from pathlib import Path


class WebSocketTestSuite:
    """Suite de tests complète pour WebSocket iBus"""
    
    def __init__(self):
        self.scripts_dir = Path(__file__).parent
        self.results = {}
        
    def run_script(self, script_name: str, description: str) -> bool:
        """Exécute un script de test"""
        print(f"\n{'='*60}")
        print(f"🧪 {description}")
        print(f"{'='*60}")
        
        script_path = self.scripts_dir / script_name
        
        if not script_path.exists():
            print(f"❌ Script non trouvé: {script_path}")
            return False
        
        try:
            # Exécuter le script
            result = subprocess.run(
                [sys.executable, str(script_path)],
                capture_output=True,
                text=True,
                timeout=60  # Timeout de 60 secondes
            )
            
            # Afficher la sortie
            if result.stdout:
                print(result.stdout)
            
            if result.stderr:
                print("Erreurs:")
                print(result.stderr)
            
            success = result.returncode == 0
            self.results[description] = success
            
            status = "✅" if success else "❌"
            print(f"\n{status} {description}: {'Réussi' if success else 'Échoué'}")
            
            return success
            
        except subprocess.TimeoutExpired:
            print(f"⏰ Timeout pour {description}")
            self.results[description] = False
            return False
        except Exception as e:
            print(f"❌ Erreur lors de l'exécution de {description}: {e}")
            self.results[description] = False
            return False
    
    def check_prerequisites(self) -> bool:
        """Vérifie les prérequis"""
        print("🔍 Vérification des prérequis...")
        
        # Vérifier que les scripts existent
        required_scripts = [
            "test_websocket_server.py",
            "test_websocket_quick.py", 
            "test_websocket_interface.py"
        ]
        
        missing_scripts = []
        for script in required_scripts:
            script_path = self.scripts_dir / script
            if not script_path.exists():
                missing_scripts.append(script)
        
        if missing_scripts:
            print(f"❌ Scripts manquants: {missing_scripts}")
            return False
        
        print("✅ Tous les scripts de test sont présents")
        return True
    
    def print_final_summary(self):
        """Affiche le résumé final"""
        print("\n" + "="*80)
        print("📊 RÉSUMÉ FINAL DE LA SUITE DE TESTS WEBSOCKET IBUS")
        print("="*80)
        
        total_tests = len(self.results)
        passed_tests = sum(1 for success in self.results.values() if success)
        failed_tests = total_tests - passed_tests
        
        print(f"📈 Tests exécutés: {total_tests}")
        print(f"✅ Tests réussis: {passed_tests}")
        print(f"❌ Tests échoués: {failed_tests}")
        print(f"📊 Taux de réussite: {(passed_tests/total_tests)*100:.1f}%")
        
        print("\n📋 Détail des résultats:")
        for test_name, success in self.results.items():
            status = "✅" if success else "❌"
            print(f"   {status} {test_name}")
        
        print("\n💡 Recommandations:")
        if failed_tests == 0:
            print("   🎉 Tous les tests sont passés !")
            print("   ✅ L'interface WebSocket iBus est complètement fonctionnelle")
            print("   🚀 Prêt pour la production")
            print("\n🚀 Prochaines étapes:")
            print("   • Démarrer le serveur WebSocket iBus")
            print("   • Configurer l'orchestrateur pour utiliser WebSocket")
            print("   • Tester l'intégration complète")
        else:
            print("   🔧 Certains tests ont échoué")
            print("   📋 Vérifiez les erreurs ci-dessus")
            print("   🛠️ Corrigez les problèmes avant utilisation")
            
            if "Serveur WebSocket" in [name for name, success in self.results.items() if not success]:
                print("\n🔧 Pour démarrer le serveur WebSocket iBus:")
                print("   python src/ibus_server/start_websocket_server.py")
        
        return failed_tests == 0
    
    def run_all_tests(self):
        """Exécute tous les tests"""
        print("🚁 Suite de Tests Complète - Interface WebSocket iBus")
        print("="*80)
        print(f"⏰ Début des tests: {time.strftime('%H:%M:%S')}")
        print(f"📁 Répertoire des scripts: {self.scripts_dir}")
        
        # Vérifier les prérequis
        if not self.check_prerequisites():
            print("❌ Prérequis non satisfaits")
            return False
        
        # Liste des tests à exécuter
        tests = [
            ("test_websocket_server.py", "Test du Serveur WebSocket iBus"),
            ("test_websocket_quick.py", "Test Rapide de l'Interface WebSocket"),
            ("test_websocket_interface.py", "Test Complet de l'Interface WebSocket")
        ]
        
        # Exécuter les tests
        for script_name, description in tests:
            self.run_script(script_name, description)
            time.sleep(1)  # Petite pause entre les tests
        
        # Afficher le résumé final
        return self.print_final_summary()


def main():
    """Fonction principale"""
    try:
        test_suite = WebSocketTestSuite()
        success = test_suite.run_all_tests()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n🛑 Tests interrompus par l'utilisateur")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Erreur inattendue: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()


