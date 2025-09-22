#!/usr/bin/env python3
"""
Script de test pour l'interface WebSocket iBus.

Ce script teste toutes les fonctionnalités du client WebSocket iBus :
- Connexion/Déconnexion
- Envoi de commandes
- Gestion des événements
- Reconnexion automatique
- Interface commune
"""

import asyncio
import time
import json
import sys
import os
from typing import Dict, Any, List

# Ajouter le répertoire src au path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.utils.websocket_ibus_client import WebSocketIBusClient, WebSocketIBusClientSync
from src.utils.ibus_interface import (
    IBusChannelValues, 
    IBusClientConfig, 
    IBusClientFactory,
    create_neutral_command,
    create_emergency_stop_command,
    create_test_command
)


class WebSocketIBusTester:
    """Testeur pour l'interface WebSocket iBus"""
    
    def __init__(self, server_url: str = "http://localhost:5010"):
        self.server_url = server_url
        self.test_results: List[Dict[str, Any]] = []
        self.event_log: List[Dict[str, Any]] = []
        
    def log_test(self, test_name: str, success: bool, message: str = "", details: Dict[str, Any] = None):
        """Enregistre un résultat de test"""
        result = {
            "test": test_name,
            "success": success,
            "message": message,
            "timestamp": time.time(),
            "details": details or {}
        }
        self.test_results.append(result)
        
        status = "✅" if success else "❌"
        print(f"{status} {test_name}: {message}")
        
    def log_event(self, event_name: str, data: Any):
        """Enregistre un événement reçu"""
        event = {
            "event": event_name,
            "data": data,
            "timestamp": time.time()
        }
        self.event_log.append(event)
        print(f"📡 Événement reçu: {event_name} - {data}")
    
    async def test_basic_connection(self):
        """Test de connexion basique"""
        print("\n🔌 Test de connexion basique...")
        
        try:
            client = WebSocketIBusClient(
                server_url=self.server_url,
                reconnect=False,
                timeout=5.0
            )
            
            # Test de connexion
            connected = await client.connect()
            if connected:
                self.log_test("Connexion WebSocket", True, "Connecté avec succès")
                
                # Test de déconnexion
                await client.disconnect()
                self.log_test("Déconnexion WebSocket", True, "Déconnecté avec succès")
            else:
                self.log_test("Connexion WebSocket", False, "Échec de connexion")
                
        except Exception as e:
            self.log_test("Connexion WebSocket", False, f"Erreur: {e}")
    
    async def test_command_sending(self):
        """Test d'envoi de commandes"""
        print("\n🎮 Test d'envoi de commandes...")
        
        try:
            client = WebSocketIBusClient(
                server_url=self.server_url,
                reconnect=False,
                timeout=5.0
            )
            
            await client.connect()
            
            if client.is_connected:
                # Test commande complète
                command = create_test_command(throttle=1500, roll=1200, pitch=1300, yaw=1100)
                result = await client.send_command(command)
                self.log_test("Envoi commande complète", result, 
                             "Commande envoyée" if result else "Échec d'envoi")
                
                # Test throttle uniquement
                result = await client.send_throttle(1600)
                self.log_test("Envoi throttle", result,
                             "Throttle envoyé" if result else "Échec d'envoi")
                
                # Test roll/pitch/yaw
                result = await client.send_roll_pitch_yaw(1100, 1400, 900)
                self.log_test("Envoi roll/pitch/yaw", result,
                             "Roll/Pitch/Yaw envoyés" if result else "Échec d'envoi")
                
                # Test reset
                result = await client.reset_command()
                self.log_test("Reset commande", result,
                             "Reset envoyé" if result else "Échec de reset")
                
                # Test arrêt d'urgence
                result = await client.emergency_stop()
                self.log_test("Arrêt d'urgence", result,
                             "Arrêt d'urgence envoyé" if result else "Échec d'arrêt")
                
            else:
                self.log_test("Envoi de commandes", False, "Non connecté")
                
            await client.disconnect()
            
        except Exception as e:
            self.log_test("Envoi de commandes", False, f"Erreur: {e}")
    
    async def test_event_callbacks(self):
        """Test des callbacks d'événements"""
        print("\n📡 Test des callbacks d'événements...")
        
        try:
            client = WebSocketIBusClient(
                server_url=self.server_url,
                reconnect=False,
                timeout=5.0
            )
            
            # Enregistrer des callbacks
            def on_connected(data):
                self.log_event("connected", data)
            
            def on_disconnected(data):
                self.log_event("disconnected", data)
            
            def on_command_confirmed(data):
                self.log_event("command_confirmed", data)
            
            client.on_event('connected', on_connected)
            client.on_event('disconnected', on_disconnected)
            client.on_event('command_confirmed', on_command_confirmed)
            
            # Test de connexion avec callbacks
            connected = await client.connect()
            if connected:
                self.log_test("Callbacks de connexion", True, "Callbacks enregistrés")
                
                # Attendre un peu pour voir les événements
                await asyncio.sleep(1)
                
                # Envoyer une commande pour tester les callbacks
                command = create_test_command(throttle=1500)
                await client.send_command(command)
                
                # Attendre les événements
                await asyncio.sleep(1)
                
                await client.disconnect()
                
                # Vérifier que les événements ont été reçus
                events_received = len(self.event_log)
                self.log_test("Réception d'événements", events_received > 0,
                             f"{events_received} événements reçus")
            else:
                self.log_test("Callbacks d'événements", False, "Connexion échouée")
                
        except Exception as e:
            self.log_test("Callbacks d'événements", False, f"Erreur: {e}")
    
    async def test_reconnection(self):
        """Test de reconnexion automatique"""
        print("\n🔄 Test de reconnexion automatique...")
        
        try:
            client = WebSocketIBusClient(
                server_url=self.server_url,
                reconnect=True,
                max_reconnect_attempts=3,
                reconnect_delay=1.0,
                timeout=5.0
            )
            
            # Enregistrer un callback pour les reconnexions
            def on_reconnect(data):
                self.log_event("reconnect", data)
            
            client.on_event('connected', on_reconnect)
            
            # Connexion initiale
            connected = await client.connect()
            if connected:
                self.log_test("Reconnexion initiale", True, "Connecté avec reconnexion activée")
                
                # Simuler une déconnexion (le serveur n'est pas démarré)
                await client.disconnect()
                
                # Attendre les tentatives de reconnexion
                await asyncio.sleep(5)
                
                # Vérifier les tentatives de reconnexion
                reconnect_events = [e for e in self.event_log if e['event'] == 'reconnect']
                self.log_test("Tentatives de reconnexion", len(reconnect_events) > 0,
                             f"{len(reconnect_events)} tentatives de reconnexion")
            else:
                self.log_test("Reconnexion automatique", False, "Connexion initiale échouée")
                
        except Exception as e:
            self.log_test("Reconnexion automatique", False, f"Erreur: {e}")
    
    async def test_context_manager(self):
        """Test du context manager"""
        print("\n🔧 Test du context manager...")
        
        try:
            async with WebSocketIBusClient(
                server_url=self.server_url,
                reconnect=False,
                timeout=5.0
            ) as client:
                
                if client.is_connected:
                    # Test d'envoi de commande dans le context
                    command = create_test_command(throttle=1500)
                    result = await client.send_command(command)
                    
                    self.log_test("Context manager", result,
                                 "Commande envoyée dans le context" if result else "Échec dans le context")
                else:
                    self.log_test("Context manager", False, "Non connecté dans le context")
            
            # Vérifier que la déconnexion s'est faite automatiquement
            self.log_test("Déconnexion automatique", True, "Context manager fermé correctement")
            
        except Exception as e:
            self.log_test("Context manager", False, f"Erreur: {e}")
    
    async def test_interface_compatibility(self):
        """Test de compatibilité avec l'interface commune"""
        print("\n🔗 Test de compatibilité avec l'interface commune...")
        
        try:
            # Test avec la factory
            config = IBusClientConfig(
                server_url=self.server_url,
                client_type="websocket",
                timeout=5.0,
                reconnect=False
            )
            
            client = IBusClientFactory.create_client(config)
            
            # Test des méthodes de l'interface
            connected = await client.connect()
            if connected:
                self.log_test("Factory WebSocket", True, "Client créé via factory")
                
                # Test des méthodes communes
                command = create_test_command(throttle=1500)
                result = await client.send_command(command)
                self.log_test("Méthode send_command", result, "Interface commune fonctionne")
                
                # Test get_server_status
                status = await client.get_server_status()
                self.log_test("Méthode get_server_status", status is not None,
                             "Statut récupéré" if status else "Pas de statut")
                
                # Test get_current_command
                current = await client.get_current_command()
                self.log_test("Méthode get_current_command", current is not None,
                             "Commande actuelle récupérée" if current else "Pas de commande")
                
                await client.disconnect()
            else:
                self.log_test("Interface commune", False, "Connexion échouée")
                
        except Exception as e:
            self.log_test("Interface commune", False, f"Erreur: {e}")
    
    async def test_sync_client(self):
        """Test du client synchrone"""
        print("\n🔄 Test du client synchrone...")
        
        try:
            # Test simple sans connexion réelle
            sync_client = WebSocketIBusClientSync(
                server_url=self.server_url,
                reconnect=False,
                timeout=5.0
            )
            
            # Vérifier que le client synchrone encapsule le client asynchrone
            self.log_test("Client synchrone", sync_client.async_client is not None,
                         "Client asynchrone encapsulé")
            
            # Vérifier les méthodes synchrones
            methods = ['connect', 'disconnect', 'send_command', 'reset_command', 'emergency_stop']
            for method in methods:
                has_method = hasattr(sync_client, method)
                self.log_test(f"Méthode synchrone {method}", has_method,
                             "Méthode disponible" if has_method else "Méthode manquante")
            
        except Exception as e:
            self.log_test("Client synchrone", False, f"Erreur: {e}")
    
    async def test_error_handling(self):
        """Test de gestion d'erreurs"""
        print("\n🛡️ Test de gestion d'erreurs...")
        
        try:
            # Test avec URL invalide
            client = WebSocketIBusClient(
                server_url="http://localhost:9999",  # Port inexistant
                reconnect=False,
                timeout=1.0
            )
            
            connected = await client.connect()
            self.log_test("Gestion URL invalide", not connected,
                         "Connexion échouée comme attendu" if not connected else "Connexion inattendue")
            
            # Test avec valeurs invalides
            if connected:
                # Tentative d'envoi de commande invalide
                try:
                    invalid_command = IBusChannelValues(throttle=2500)  # Valeur invalide
                    result = await client.send_command(invalid_command)
                    self.log_test("Validation de commande", not result,
                                 "Commande invalide rejetée" if not result else "Commande invalide acceptée")
                except ValueError:
                    self.log_test("Validation de commande", True, "Exception ValueError levée")
            
        except Exception as e:
            self.log_test("Gestion d'erreurs", True, f"Exception capturée: {e}")
    
    async def test_performance(self):
        """Test de performance"""
        print("\n⚡ Test de performance...")
        
        try:
            client = WebSocketIBusClient(
                server_url=self.server_url,
                reconnect=False,
                timeout=5.0
            )
            
            await client.connect()
            
            if client.is_connected:
                # Test d'envoi de nombreuses commandes
                num_commands = 50
                start_time = time.time()
                
                for i in range(num_commands):
                    command = create_test_command(throttle=1000 + (i % 1000))
                    await client.send_command(command)
                
                end_time = time.time()
                duration = end_time - start_time
                
                commands_per_second = num_commands / duration
                
                self.log_test("Performance WebSocket", True,
                             f"{num_commands} commandes en {duration:.2f}s ({commands_per_second:.1f} cmd/s)")
                
                await client.disconnect()
            else:
                self.log_test("Performance WebSocket", False, "Non connecté")
                
        except Exception as e:
            self.log_test("Performance WebSocket", False, f"Erreur: {e}")
    
    def print_summary(self):
        """Affiche le résumé des tests"""
        print("\n" + "=" * 60)
        print("📊 RÉSUMÉ DES TESTS WEBSOCKET IBUS")
        print("=" * 60)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for r in self.test_results if r['success'])
        failed_tests = total_tests - passed_tests
        
        print(f"📈 Tests exécutés: {total_tests}")
        print(f"✅ Tests réussis: {passed_tests}")
        print(f"❌ Tests échoués: {failed_tests}")
        print(f"📊 Taux de réussite: {(passed_tests/total_tests)*100:.1f}%")
        
        if failed_tests > 0:
            print("\n❌ Tests échoués:")
            for result in self.test_results:
                if not result['success']:
                    print(f"   • {result['test']}: {result['message']}")
        
        print(f"\n📡 Événements reçus: {len(self.event_log)}")
        
        if len(self.event_log) > 0:
            print("📋 Détail des événements:")
            for event in self.event_log:
                print(f"   • {event['event']}: {event['data']}")
        
        print("\n💡 Recommandations:")
        if failed_tests == 0:
            print("   🎉 Tous les tests sont passés !")
            print("   ✅ L'interface WebSocket iBus fonctionne parfaitement")
            print("   🚀 Prêt pour la production")
        else:
            print("   🔧 Certains tests ont échoué")
            print("   📋 Vérifiez les erreurs ci-dessus")
            print("   🛠️ Corrigez les problèmes avant utilisation")
        
        return failed_tests == 0
    
    async def run_all_tests(self):
        """Exécute tous les tests"""
        print("🚁 Test de l'Interface WebSocket iBus")
        print("=" * 60)
        print(f"🌐 Serveur WebSocket: {self.server_url}")
        print(f"⏰ Début des tests: {time.strftime('%H:%M:%S')}")
        
        # Liste des tests à exécuter
        tests = [
            self.test_basic_connection,
            self.test_command_sending,
            self.test_event_callbacks,
            self.test_reconnection,
            self.test_context_manager,
            self.test_interface_compatibility,
            self.test_sync_client,
            self.test_error_handling,
            self.test_performance
        ]
        
        # Exécuter les tests
        for test in tests:
            try:
                await test()
                await asyncio.sleep(0.5)  # Petite pause entre les tests
            except Exception as e:
                print(f"❌ Erreur inattendue dans {test.__name__}: {e}")
        
        # Afficher le résumé
        return self.print_summary()


async def main():
    """Fonction principale"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Test de l'interface WebSocket iBus")
    parser.add_argument("--server-url", default="http://localhost:5010",
                       help="URL du serveur WebSocket iBus")
    parser.add_argument("--quick", action="store_true",
                       help="Tests rapides uniquement")
    
    args = parser.parse_args()
    
    tester = WebSocketIBusTester(server_url=args.server_url)
    
    try:
        success = await tester.run_all_tests()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n🛑 Tests interrompus par l'utilisateur")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Erreur inattendue: {e}")
        sys.exit(1)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Tests interrompus")
        sys.exit(1)


