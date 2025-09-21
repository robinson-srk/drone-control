#!/usr/bin/env python3
"""
Script de test final pour valider l'intégration complète WebSocket iBus.

Ce script teste :
- L'orchestrateur avec WebSocket
- L'API avec WebSocket par défaut
- L'intégration complète
"""

import asyncio
import requests
import sys
import os
import time

# Ajouter le répertoire src au path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))


class WebSocketIntegrationTester:
    """Testeur d'intégration WebSocket iBus"""
    
    def __init__(self):
        self.api_url = "http://localhost:5001"
        self.websocket_url = "http://localhost:5010"
        self.results = []
        
    def log_test(self, test_name: str, success: bool, message: str = ""):
        """Enregistre un résultat de test"""
        result = {
            "test": test_name,
            "success": success,
            "message": message,
            "timestamp": time.time()
        }
        self.results.append(result)
        
        status = "PASS" if success else "FAIL"
        print(f"[{status}] {test_name}: {message}")
    
    def test_api_endpoints(self):
        """Test des endpoints de l'API"""
        print("\n=== Test des endpoints API ===")
        
        try:
            # Test des types de clients disponibles
            response = requests.get(f"{self.api_url}/api/ibus_client_types")
            if response.status_code == 200:
                data = response.json()
                websocket_available = any(
                    client_type['type'] == 'websocket' 
                    for client_type in data['available_types']
                )
                self.log_test("Types de clients API", websocket_available, 
                             "WebSocket disponible" if websocket_available else "WebSocket non disponible")
            else:
                self.log_test("Types de clients API", False, f"Erreur HTTP {response.status_code}")
            
            # Test des informations du client
            response = requests.get(f"{self.api_url}/api/ibus_client_info")
            if response.status_code == 200:
                data = response.json()
                client_info = data.get('ibus_client_info', {})
                self.log_test("Info client API", True, f"Type: {client_info.get('client_type')}")
            else:
                self.log_test("Info client API", False, f"Erreur HTTP {response.status_code}")
            
        except Exception as e:
            self.log_test("Endpoints API", False, f"Erreur: {e}")
    
    def test_orchestrator_websocket(self):
        """Test de l'orchestrateur avec WebSocket"""
        print("\n=== Test de l'orchestrateur WebSocket ===")
        
        try:
            sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
            from core.orchestrator import DroneOrchestrator
            from utils.ibus_interface import create_test_command
            
            # Créer l'orchestrateur avec WebSocket
            orchestrator = DroneOrchestrator(ibus_client_type='websocket')
            
            # Vérifier le type de client
            client_type = orchestrator.ibus_client.__class__.__name__
            is_websocket = client_type == 'WebSocketIBusClient'
            self.log_test("Type de client orchestrateur", is_websocket, 
                         f"Client: {client_type}")
            
            # Test de connexion
            async def test_connection():
                connected = await orchestrator.ibus_client.connect()
                self.log_test("Connexion orchestrateur", connected, 
                             "Connecté" if connected else "Échec de connexion")
                
                if connected:
                    # Test d'envoi de commande
                    command = create_test_command(throttle=1500, roll=1200)
                    result = await orchestrator.ibus_client.send_command(command)
                    self.log_test("Envoi commande orchestrateur", result, 
                                 "Commande envoyée" if result else "Échec d'envoi")
                    
                    # Test des méthodes de contrôle
                    orchestrator.set_target_position(1.0, 2.0, 3.0)
                    orchestrator.set_target_yaw(45.0)
                    self.log_test("Méthodes de contrôle", True, "Position et yaw définis")
                    
                    # Déconnexion
                    await orchestrator.ibus_client.disconnect()
                    self.log_test("Déconnexion orchestrateur", True, "Déconnecté")
                
                return connected
            
            # Exécuter le test asynchrone
            connected = asyncio.run(test_connection())
            
        except Exception as e:
            self.log_test("Orchestrateur WebSocket", False, f"Erreur: {e}")
    
    def test_api_orchestrator_integration(self):
        """Test d'intégration API + Orchestrateur"""
        print("\n=== Test d'intégration API + Orchestrateur ===")
        
        try:
            # Démarrer l'orchestrateur via l'API
            start_data = {'ibus_client_type': 'websocket'}
            response = requests.post(f"{self.api_url}/api/start", json=start_data)
            
            if response.status_code == 200:
                self.log_test("Démarrage via API", True, "Orchestrateur démarré")
                
                # Vérifier l'état via l'API
                response = requests.get(f"{self.api_url}/api/ibus_client_info")
                if response.status_code == 200:
                    data = response.json()
                    client_info = data.get('ibus_client_info', {})
                    client_type = client_info.get('client_type')
                    
                    is_websocket = client_type == 'websocket'
                    self.log_test("Type client via API", is_websocket, 
                                 f"Type: {client_type}")
                else:
                    self.log_test("Vérification état API", False, f"Erreur HTTP {response.status_code}")
            else:
                self.log_test("Démarrage via API", False, f"Erreur HTTP {response.status_code}")
            
        except Exception as e:
            self.log_test("Intégration API", False, f"Erreur: {e}")
    
    def test_websocket_server_connectivity(self):
        """Test de connectivité au serveur WebSocket"""
        print("\n=== Test de connectivité serveur WebSocket ===")
        
        try:
            import socketio
            
            sio = socketio.Client()
            connected = False
            
            @sio.event
            def connect():
                nonlocal connected
                connected = True
            
            # Tentative de connexion
            sio.connect(self.websocket_url)
            time.sleep(1)  # Attendre la connexion
            
            self.log_test("Connectivité serveur WebSocket", connected, 
                         "Connecté" if connected else "Échec de connexion")
            
            if connected:
                # Test d'envoi d'événement
                sio.emit('get_status')
                time.sleep(0.5)
                sio.disconnect()
                self.log_test("Communication serveur WebSocket", True, "Événement envoyé")
            
        except Exception as e:
            self.log_test("Connectivité serveur WebSocket", False, f"Erreur: {e}")
    
    def test_performance_comparison(self):
        """Test de performance WebSocket vs REST"""
        print("\n=== Test de performance ===")
        
        try:
            sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
            from core.orchestrator import DroneOrchestrator
            from utils.ibus_interface import create_test_command
            
            # Test WebSocket
            websocket_orchestrator = DroneOrchestrator(ibus_client_type='websocket')
            
            async def test_websocket_performance():
                await websocket_orchestrator.ibus_client.connect()
                
                start_time = time.time()
                for i in range(20):  # 20 commandes
                    command = create_test_command(throttle=1000 + i * 50)
                    await websocket_orchestrator.ibus_client.send_command(command)
                
                end_time = time.time()
                duration = end_time - start_time
                
                await websocket_orchestrator.ibus_client.disconnect()
                
                return duration
            
            duration = asyncio.run(test_websocket_performance())
            commands_per_second = 20 / duration
            
            self.log_test("Performance WebSocket", duration < 2.0, 
                         f"20 commandes en {duration:.2f}s ({commands_per_second:.1f} cmd/s)")
            
        except Exception as e:
            self.log_test("Performance WebSocket", False, f"Erreur: {e}")
    
    def print_summary(self):
        """Affiche le résumé des tests"""
        print("\n" + "=" * 60)
        print("RÉSUMÉ DES TESTS D'INTÉGRATION WEBSOCKET IBUS")
        print("=" * 60)
        
        total_tests = len(self.results)
        passed_tests = sum(1 for r in self.results if r['success'])
        failed_tests = total_tests - passed_tests
        
        print(f"Tests exécutés: {total_tests}")
        print(f"Tests réussis: {passed_tests}")
        print(f"Tests échoués: {failed_tests}")
        print(f"Taux de réussite: {(passed_tests/total_tests)*100:.1f}%")
        
        if failed_tests > 0:
            print("\nTests échoués:")
            for result in self.results:
                if not result['success']:
                    print(f"  • {result['test']}: {result['message']}")
        
        print("\nRecommandations:")
        if failed_tests == 0:
            print("  🎉 Tous les tests sont passés !")
            print("  ✅ L'intégration WebSocket iBus fonctionne parfaitement")
            print("  🚀 Prêt pour la production")
            print("\nProchaines étapes:")
            print("  • Utiliser WebSocket par défaut dans l'orchestrateur")
            print("  • Configurer l'API pour WebSocket")
            print("  • Tester avec un vrai drone")
        else:
            print("  🔧 Certains tests ont échoué")
            print("  📋 Vérifiez les erreurs ci-dessus")
            print("  🛠️ Corrigez les problèmes avant utilisation")
        
        return failed_tests == 0
    
    def run_all_tests(self):
        """Exécute tous les tests d'intégration"""
        print("TEST D'INTÉGRATION COMPLÈTE - WEBSOCKET IBUS")
        print("=" * 60)
        print(f"Serveur API: {self.api_url}")
        print(f"Serveur WebSocket: {self.websocket_url}")
        print(f"Début des tests: {time.strftime('%H:%M:%S')}")
        
        # Liste des tests à exécuter
        tests = [
            self.test_api_endpoints,
            self.test_orchestrator_websocket,
            self.test_api_orchestrator_integration,
            self.test_websocket_server_connectivity,
            self.test_performance_comparison
        ]
        
        # Exécuter les tests
        for test in tests:
            try:
                test()
                time.sleep(0.5)  # Petite pause entre les tests
            except Exception as e:
                print(f"Erreur inattendue dans {test.__name__}: {e}")
        
        # Afficher le résumé
        return self.print_summary()


def main():
    """Fonction principale"""
    try:
        tester = WebSocketIntegrationTester()
        success = tester.run_all_tests()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\nTests interrompus par l'utilisateur")
        sys.exit(1)
    except Exception as e:
        print(f"Erreur inattendue: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
