#!/usr/bin/env python3
"""
Script de test pour vérifier que le serveur WebSocket iBus fonctionne.

Ce script teste la connectivité et les fonctionnalités du serveur WebSocket iBus.
"""

import asyncio
import time
import sys
import os
import socketio
from typing import Any

# Ajouter le répertoire src au path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))


class WebSocketServerTester:
    """Testeur pour le serveur WebSocket iBus"""
    
    def __init__(self, server_url: str = "http://localhost:5010"):
        self.server_url = server_url
        self.sio = socketio.AsyncClient()
        self.events_received = []
        self.connected = False
        
    def log_event(self, event_name: str, data: Any = None):
        """Enregistre un événement reçu"""
        event = {
            "event": event_name,
            "data": data,
            "timestamp": time.time()
        }
        self.events_received.append(event)
        print(f"📡 Événement serveur: {event_name} - {data}")
    
    async def setup_callbacks(self):
        """Configure les callbacks Socket.IO"""
        
        @self.sio.event
        async def connect():
            self.connected = True
            self.log_event("connect", "Connecté au serveur")
        
        @self.sio.event
        async def disconnect():
            self.connected = False
            self.log_event("disconnect", "Déconnecté du serveur")
        
        @self.sio.event
        async def connect_error(data):
            self.log_event("connect_error", data)
        
        @self.sio.event
        async def command_confirmed(data):
            self.log_event("command_confirmed", data)
        
        @self.sio.event
        async def command_updated(data):
            self.log_event("command_updated", data)
        
        @self.sio.event
        async def server_status(data):
            self.log_event("server_status", data)
        
        @self.sio.event
        async def emergency_stop_confirmed(data):
            self.log_event("emergency_stop_confirmed", data)
        
        @self.sio.event
        async def reset_confirmed(data):
            self.log_event("reset_confirmed", data)
    
    async def test_server_connection(self):
        """Test de connexion au serveur"""
        print("\n🔌 Test de connexion au serveur WebSocket...")
        
        try:
            await self.setup_callbacks()
            
            # Tentative de connexion
            await self.sio.connect(self.server_url)
            
            # Attendre un peu pour la connexion
            await asyncio.sleep(1)
            
            if self.connected:
                print("✅ Connexion au serveur réussie")
                return True
            else:
                print("❌ Connexion au serveur échouée")
                return False
                
        except Exception as e:
            print(f"❌ Erreur de connexion: {e}")
            return False
    
    async def test_command_events(self):
        """Test des événements de commande"""
        print("\n🎮 Test des événements de commande...")
        
        if not self.connected:
            print("❌ Non connecté au serveur")
            return False
        
        try:
            # Test d'envoi de commande
            command_data = {
                "throttle": 1500,
                "roll": 1200,
                "pitch": 1300,
                "yaw": 1100
            }
            
            await self.sio.emit('update_command', command_data)
            print("📤 Commande envoyée au serveur")
            
            # Attendre les événements de confirmation
            await asyncio.sleep(1)
            
            # Vérifier les événements reçus
            command_events = [e for e in self.events_received 
                            if e['event'] in ['command_confirmed', 'command_updated']]
            
            if command_events:
                print(f"✅ {len(command_events)} événement(s) de commande reçu(s)")
                return True
            else:
                print("❌ Aucun événement de commande reçu")
                return False
                
        except Exception as e:
            print(f"❌ Erreur lors du test de commande: {e}")
            return False
    
    async def test_reset_event(self):
        """Test de l'événement de reset"""
        print("\n🔄 Test de l'événement de reset...")
        
        if not self.connected:
            print("❌ Non connecté au serveur")
            return False
        
        try:
            await self.sio.emit('reset_command')
            print("📤 Commande de reset envoyée")
            
            # Attendre l'événement de confirmation
            await asyncio.sleep(1)
            
            reset_events = [e for e in self.events_received 
                           if e['event'] == 'reset_confirmed']
            
            if reset_events:
                print("✅ Événement de reset reçu")
                return True
            else:
                print("❌ Aucun événement de reset reçu")
                return False
                
        except Exception as e:
            print(f"❌ Erreur lors du test de reset: {e}")
            return False
    
    async def test_emergency_stop_event(self):
        """Test de l'événement d'arrêt d'urgence"""
        print("\n🚨 Test de l'événement d'arrêt d'urgence...")
        
        if not self.connected:
            print("❌ Non connecté au serveur")
            return False
        
        try:
            await self.sio.emit('emergency_stop')
            print("📤 Commande d'arrêt d'urgence envoyée")
            
            # Attendre l'événement de confirmation
            await asyncio.sleep(1)
            
            emergency_events = [e for e in self.events_received 
                              if e['event'] == 'emergency_stop_confirmed']
            
            if emergency_events:
                print("✅ Événement d'arrêt d'urgence reçu")
                return True
            else:
                print("❌ Aucun événement d'arrêt d'urgence reçu")
                return False
                
        except Exception as e:
            print(f"❌ Erreur lors du test d'arrêt d'urgence: {e}")
            return False
    
    async def test_status_event(self):
        """Test de l'événement de statut"""
        print("\n📊 Test de l'événement de statut...")
        
        if not self.connected:
            print("❌ Non connecté au serveur")
            return False
        
        try:
            await self.sio.emit('get_status')
            print("📤 Demande de statut envoyée")
            
            # Attendre l'événement de statut
            await asyncio.sleep(1)
            
            status_events = [e for e in self.events_received 
                           if e['event'] == 'server_status']
            
            if status_events:
                print("✅ Événement de statut reçu")
                return True
            else:
                print("❌ Aucun événement de statut reçu")
                return False
                
        except Exception as e:
            print(f"❌ Erreur lors du test de statut: {e}")
            return False
    
    async def test_disconnection(self):
        """Test de déconnexion"""
        print("\n🔌 Test de déconnexion...")
        
        if not self.connected:
            print("❌ Non connecté au serveur")
            return False
        
        try:
            await self.sio.disconnect()
            print("📤 Déconnexion demandée")
            
            # Attendre la déconnexion
            await asyncio.sleep(1)
            
            if not self.connected:
                print("✅ Déconnexion réussie")
                return True
            else:
                print("❌ Déconnexion échouée")
                return False
                
        except Exception as e:
            print(f"❌ Erreur lors de la déconnexion: {e}")
            return False
    
    def print_summary(self, results: dict):
        """Affiche le résumé des tests"""
        print("\n" + "=" * 60)
        print("📊 RÉSUMÉ DES TESTS SERVEUR WEBSOCKET")
        print("=" * 60)
        
        total_tests = len(results)
        passed_tests = sum(1 for success in results.values() if success)
        failed_tests = total_tests - passed_tests
        
        print(f"📈 Tests exécutés: {total_tests}")
        print(f"✅ Tests réussis: {passed_tests}")
        print(f"❌ Tests échoués: {failed_tests}")
        print(f"📊 Taux de réussite: {(passed_tests/total_tests)*100:.1f}%")
        
        print(f"\n📡 Événements reçus: {len(self.events_received)}")
        
        if len(self.events_received) > 0:
            print("📋 Détail des événements:")
            for event in self.events_received:
                print(f"   • {event['event']}: {event['data']}")
        
        print("\n💡 Recommandations:")
        if failed_tests == 0:
            print("   🎉 Tous les tests sont passés !")
            print("   ✅ Le serveur WebSocket iBus fonctionne parfaitement")
            print("   🚀 Prêt pour la production")
        else:
            print("   🔧 Certains tests ont échoué")
            print("   📋 Vérifiez que le serveur WebSocket iBus est démarré")
            print("   🛠️ Vérifiez la configuration du serveur")
        
        return failed_tests == 0
    
    async def run_all_tests(self):
        """Exécute tous les tests"""
        print("🚁 Test du Serveur WebSocket iBus")
        print("=" * 60)
        print(f"🌐 Serveur WebSocket: {self.server_url}")
        print(f"⏰ Début des tests: {time.strftime('%H:%M:%S')}")
        
        results = {}
        
        # Liste des tests à exécuter
        tests = [
            ("Connexion serveur", self.test_server_connection),
            ("Événements de commande", self.test_command_events),
            ("Événement de reset", self.test_reset_event),
            ("Événement d'arrêt d'urgence", self.test_emergency_stop_event),
            ("Événement de statut", self.test_status_event),
            ("Déconnexion", self.test_disconnection)
        ]
        
        # Exécuter les tests
        for test_name, test_func in tests:
            try:
                result = await test_func()
                results[test_name] = result
                await asyncio.sleep(0.5)  # Petite pause entre les tests
            except Exception as e:
                print(f"❌ Erreur inattendue dans {test_name}: {e}")
                results[test_name] = False
        
        # Afficher le résumé
        return self.print_summary(results)


async def main():
    """Fonction principale"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Test du serveur WebSocket iBus")
    parser.add_argument("--server-url", default="http://localhost:5010",
                       help="URL du serveur WebSocket iBus")
    
    args = parser.parse_args()
    
    tester = WebSocketServerTester(server_url=args.server_url)
    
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
