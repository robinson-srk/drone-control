"""
Démonstration de l'interface commune iBus.

Ce script montre comment utiliser l'interface commune pour choisir
entre le client REST et WebSocket de manière transparente.
"""

import asyncio
import time
from typing import Optional

# Imports pour la démonstration
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.utils.ibus_interface import (
    IBusClientInterface,
    IBusClientFactory,
    IBusClientConfig,
    IBusChannelValues,
    create_neutral_command,
    create_emergency_stop_command,
    create_test_command
)


class IBusClientDemo:
    """Démonstration de l'interface commune iBus"""
    
    def __init__(self):
        self.client: Optional[IBusClientInterface] = None
    
    async def demo_client_selection(self):
        """Démonstration de la sélection de client"""
        print("🔧 Démonstration de la sélection de client iBus")
        print("=" * 60)
        
        # Configuration pour client REST
        rest_config = IBusClientConfig(
            server_url="http://localhost:5000",
            client_type="rest",
            timeout=5.0
        )
        
        # Configuration pour client WebSocket
        websocket_config = IBusClientConfig(
            server_url="http://localhost:5010",
            client_type="websocket",
            timeout=10.0,
            reconnect=True,
            max_reconnect_attempts=5
        )
        
        # Test avec client REST
        print("\n📡 Test avec client REST:")
        await self._test_client(rest_config, "REST")
        
        # Test avec client WebSocket
        print("\n🌐 Test avec client WebSocket:")
        await self._test_client(websocket_config, "WebSocket")
    
    async def _test_client(self, config: IBusClientConfig, client_type: str):
        """Test un client spécifique"""
        try:
            # Créer le client
            self.client = IBusClientFactory.create_client(config)
            print(f"✅ Client {client_type} créé")
            
            # Test de connexion
            print(f"🔌 Tentative de connexion...")
            connected = await self.client.connect()
            
            if connected:
                print(f"✅ Connecté au serveur {client_type}")
                
                # Test des commandes
                await self._test_commands()
                
                # Test du statut
                await self._test_status()
                
                # Déconnexion
                await self.client.disconnect()
                print(f"🔌 Déconnecté du serveur {client_type}")
                
            else:
                print(f"❌ Échec de connexion au serveur {client_type}")
                print("💡 Assurez-vous que le serveur correspondant est démarré")
                
        except Exception as e:
            print(f"❌ Erreur avec le client {client_type}: {e}")
    
    async def _test_commands(self):
        """Test des commandes"""
        if not self.client:
            return
        
        print("🎮 Test des commandes:")
        
        # Test de commande complète
        command = create_test_command(throttle=1500, roll=1200, pitch=1300, yaw=1100)
        result = await self.client.send_command(command)
        print(f"   📡 Commande complète: {'✅' if result else '❌'}")
        
        # Test de throttle uniquement
        result = await self.client.send_throttle(1600)
        print(f"   🚀 Throttle: {'✅' if result else '❌'}")
        
        # Test de roll/pitch/yaw
        result = await self.client.send_roll_pitch_yaw(1100, 1400, 900)
        print(f"   🎯 Roll/Pitch/Yaw: {'✅' if result else '❌'}")
        
        # Test de reset
        result = await self.client.reset_command()
        print(f"   🔄 Reset: {'✅' if result else '❌'}")
        
        # Test d'arrêt d'urgence
        result = await self.client.emergency_stop()
        print(f"   🚨 Arrêt d'urgence: {'✅' if result else '❌'}")
    
    async def _test_status(self):
        """Test du statut"""
        if not self.client:
            return
        
        print("📊 Test du statut:")
        
        # Statut du serveur
        status = await self.client.get_server_status()
        if status:
            print(f"   🖥️  Serveur: {'✅' if status.is_running else '❌'}")
            print(f"   📡 iBus actif: {'✅' if status.ibus_active else '❌'}")
            print(f"   ⏱️  Uptime: {status.uptime:.1f}s")
            print(f"   📈 Commandes: {status.total_commands_sent}")
        else:
            print("   ❌ Impossible de récupérer le statut")
        
        # Commande actuelle
        current = await self.client.get_current_command()
        if current:
            print(f"   🎮 Commande actuelle: Throttle={current.throttle}, Roll={current.roll}")
        else:
            print("   ❌ Impossible de récupérer la commande actuelle")
    
    async def demo_orchestrator_integration(self):
        """Démonstration de l'intégration avec l'orchestrateur"""
        print("\n🚁 Démonstration de l'intégration avec l'orchestrateur")
        print("=" * 60)
        
        # Configuration pour l'orchestrateur
        configs = [
            ("REST", IBusClientConfig(client_type="rest")),
            ("WebSocket", IBusClientConfig(client_type="websocket"))
        ]
        
        for client_type, config in configs:
            print(f"\n🔧 Test avec client {client_type}:")
            
            try:
                # Simuler l'utilisation dans l'orchestrateur
                client = IBusClientFactory.create_client(config)
                
                # Connexion
                await client.connect()
                
                if client.is_connected:
                    print(f"   ✅ Orchestrateur connecté avec {client_type}")
                    
                    # Simulation de commandes de vol
                    await self._simulate_flight_commands(client)
                    
                    # Déconnexion
                    await client.disconnect()
                    print(f"   🔌 Orchestrateur déconnecté")
                else:
                    print(f"   ❌ Orchestrateur non connecté avec {client_type}")
                    
            except Exception as e:
                print(f"   ❌ Erreur avec {client_type}: {e}")
    
    async def _simulate_flight_commands(self, client: IBusClientInterface):
        """Simule des commandes de vol"""
        print("   🚁 Simulation de commandes de vol:")
        
        # Séquence de vol
        flight_sequence = [
            ("Décollage", IBusChannelValues(throttle=1500, roll=1000, pitch=1000, yaw=1000)),
            ("Montée", IBusChannelValues(throttle=1700, roll=1000, pitch=1000, yaw=1000)),
            ("Vol stationnaire", IBusChannelValues(throttle=1500, roll=1000, pitch=1000, yaw=1000)),
            ("Rotation gauche", IBusChannelValues(throttle=1500, roll=1000, pitch=1000, yaw=1200)),
            ("Rotation droite", IBusChannelValues(throttle=1500, roll=1000, pitch=1000, yaw=800)),
            ("Atterrissage", IBusChannelValues(throttle=1000, roll=1000, pitch=1000, yaw=1000)),
        ]
        
        for phase, command in flight_sequence:
            result = await client.send_command(command)
            status = "✅" if result else "❌"
            print(f"     {phase}: {status}")
            await asyncio.sleep(0.1)  # Petite pause
        
        # Arrêt d'urgence final
        result = await client.emergency_stop()
        print(f"     Arrêt d'urgence: {'✅' if result else '❌'}")
    
    async def demo_performance_comparison(self):
        """Démonstration de comparaison de performance"""
        print("\n⚡ Comparaison de performance")
        print("=" * 60)
        
        configs = [
            ("REST", IBusClientConfig(client_type="rest")),
            ("WebSocket", IBusClientConfig(client_type="websocket"))
        ]
        
        for client_type, config in configs:
            print(f"\n🔧 Test de performance {client_type}:")
            
            try:
                client = IBusClientFactory.create_client(config)
                await client.connect()
                
                if client.is_connected:
                    # Test de performance
                    num_commands = 50
                    start_time = time.time()
                    
                    for i in range(num_commands):
                        command = IBusChannelValues(throttle=1000 + (i % 1000))
                        await client.send_command(command)
                    
                    end_time = time.time()
                    duration = end_time - start_time
                    
                    print(f"   📊 {num_commands} commandes en {duration:.2f}s")
                    print(f"   🚀 Vitesse: {num_commands/duration:.1f} commandes/seconde")
                    
                    await client.disconnect()
                else:
                    print(f"   ❌ Non connecté - test de performance ignoré")
                    
            except Exception as e:
                print(f"   ❌ Erreur de performance: {e}")
    
    async def demo_error_handling(self):
        """Démonstration de la gestion d'erreurs"""
        print("\n🛡️ Gestion d'erreurs")
        print("=" * 60)
        
        # Test avec une URL invalide
        invalid_config = IBusClientConfig(
            server_url="http://localhost:9999",  # Port inexistant
            client_type="rest",
            timeout=1.0
        )
        
        try:
            client = IBusClientFactory.create_client(invalid_config)
            connected = await client.connect()
            
            if not connected:
                print("✅ Gestion d'erreur de connexion: OK")
            else:
                print("❌ Gestion d'erreur de connexion: ÉCHEC")
                
        except Exception as e:
            print(f"✅ Exception capturée: {e}")
        
        # Test avec des valeurs invalides
        try:
            valid_config = IBusClientConfig(client_type="rest")
            client = IBusClientFactory.create_client(valid_config)
            
            # Tentative d'envoi de commande sans connexion
            command = IBusChannelValues(throttle=1500)
            result = await client.send_command(command)
            
            if not result:
                print("✅ Gestion d'erreur sans connexion: OK")
            else:
                print("❌ Gestion d'erreur sans connexion: ÉCHEC")
                
        except Exception as e:
            print(f"✅ Exception capturée: {e}")


async def main():
    """Fonction principale de démonstration"""
    print("🚁 Démonstration de l'Interface Commune iBus")
    print("=" * 60)
    print("📡 Cette démonstration montre comment utiliser l'interface commune")
    print("🔧 pour choisir entre les clients REST et WebSocket de manière transparente")
    print()
    
    demo = IBusClientDemo()
    
    try:
        # 1. Sélection de client
        await demo.demo_client_selection()
        
        # 2. Intégration avec l'orchestrateur
        await demo.demo_orchestrator_integration()
        
        # 3. Comparaison de performance
        await demo.demo_performance_comparison()
        
        # 4. Gestion d'erreurs
        await demo.demo_error_handling()
        
        print("\n🎉 Démonstration terminée avec succès!")
        print("\n💡 Points clés:")
        print("   • L'interface commune permet de choisir le client à l'initialisation")
        print("   • Le code reste identique quel que soit le client choisi")
        print("   • La factory gère automatiquement la création du bon client")
        print("   • Les deux clients implémentent la même interface")
        print("   • L'orchestrateur peut utiliser n'importe quel client de manière transparente")
        
    except KeyboardInterrupt:
        print("\n🛑 Démonstration interrompue par l'utilisateur")
    except Exception as e:
        print(f"\n❌ Erreur lors de la démonstration: {e}")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Démonstration interrompue")
    except Exception as e:
        print(f"❌ Erreur: {e}")
        sys.exit(1)


