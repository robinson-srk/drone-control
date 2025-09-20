"""
Démonstration du client WebSocket iBus.

Ce script montre comment utiliser le client WebSocket iBus pour contrôler
un drone avec une communication temps réel plus fiable.
"""

import asyncio
import time
import logging
from typing import Dict, Any

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Imports pour la démonstration
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.utils.websocket_ibus_client import WebSocketIBusClient, WebSocketIBusClientSync
from src.utils.ibus_client import IBusChannelValues


class WebSocketIBusDemo:
    """Classe de démonstration pour le client WebSocket iBus"""
    
    def __init__(self, server_url: str = "http://localhost:5010"):
        """
        Initialise la démonstration
        
        Args:
            server_url: URL du serveur WebSocket iBus
        """
        self.server_url = server_url
        self.client = WebSocketIBusClient(server_url=server_url)
        self.command_count = 0
        self.last_command_time = None
        
        # Configuration des callbacks
        self._setup_callbacks()
    
    def _setup_callbacks(self):
        """Configure les callbacks pour les événements"""
        
        async def on_connected(data: Dict[str, Any]):
            """Callback de connexion"""
            logger.info(f"✅ {data.get('message', 'Connecté au serveur')}")
        
        async def on_disconnected(data: Dict[str, Any]):
            """Callback de déconnexion"""
            logger.warning(f"❌ {data.get('message', 'Déconnecté du serveur')}")
        
        async def on_command_updated(data: Dict[str, Any]):
            """Callback de commande mise à jour"""
            command = data.get('command', {})
            logger.info(f"📡 Commande mise à jour: Throttle={command.get('throttle', 'N/A')}, "
                       f"Roll={command.get('roll', 'N/A')}, Pitch={command.get('pitch', 'N/A')}, "
                       f"Yaw={command.get('yaw', 'N/A')}")
        
        async def on_command_confirmed(data: Dict[str, Any]):
            """Callback de confirmation de commande"""
            logger.info(f"✅ {data.get('message', 'Commande confirmée')}")
        
        async def on_reset_confirmed(data: Dict[str, Any]):
            """Callback de confirmation de reset"""
            logger.info(f"🔄 {data.get('message', 'Reset confirmé')}")
        
        async def on_emergency_confirmed(data: Dict[str, Any]):
            """Callback de confirmation d'arrêt d'urgence"""
            logger.warning(f"🚨 {data.get('message', 'Arrêt d\'urgence confirmé')}")
        
        async def on_error(data: Dict[str, Any]):
            """Callback d'erreur"""
            logger.error(f"❌ Erreur: {data.get('error', 'Unknown')} - {data.get('message', 'No message')}")
        
        async def on_status_response(data: Dict[str, Any]):
            """Callback de réponse de statut"""
            status = data.get('status', {})
            logger.info(f"📊 Statut serveur: Running={status.get('is_running', False)}, "
                       f"Clients={data.get('connected_clients', 0)}, "
                       f"Commands={status.get('total_commands_sent', 0)}")
        
        # Enregistrer les callbacks
        self.client.on_event('connected', on_connected)
        self.client.on_event('disconnected', on_disconnected)
        self.client.on_event('command_updated', on_command_updated)
        self.client.on_event('command_update_confirmed', on_command_confirmed)
        self.client.on_event('reset_confirmed', on_reset_confirmed)
        self.client.on_event('emergency_stop_confirmed', on_emergency_confirmed)
        self.client.on_event('error_occurred', on_error)
        self.client.on_event('status_response', on_status_response)
    
    async def demo_basic_connection(self):
        """Démonstration de connexion de base"""
        logger.info("🔌 Démonstration de connexion de base")
        logger.info("=" * 50)
        
        try:
            # Connexion
            logger.info("Tentative de connexion...")
            connected = await self.client.connect()
            
            if connected:
                logger.info("✅ Connexion réussie!")
                
                # Attendre un peu pour voir les événements
                await asyncio.sleep(1)
                
                # Demander le statut
                logger.info("Demande du statut du serveur...")
                await self.client.get_status()
                await asyncio.sleep(1)
                
            else:
                logger.error("❌ Échec de la connexion")
                return False
                
        except Exception as e:
            logger.error(f"❌ Erreur lors de la connexion: {e}")
            return False
        
        return True
    
    async def demo_basic_control(self):
        """Démonstration de contrôle de base"""
        logger.info("🎮 Démonstration de contrôle de base")
        logger.info("=" * 50)
        
        if not self.client.is_connected():
            logger.error("❌ Non connecté au serveur")
            return False
        
        try:
            # Test de commandes individuelles
            logger.info("Test du throttle...")
            await self.client.send_throttle(1200)
            await asyncio.sleep(0.5)
            
            logger.info("Test du roll...")
            await self.client.send_roll_pitch_yaw(roll=1300, pitch=1000, yaw=1000)
            await asyncio.sleep(0.5)
            
            logger.info("Test du pitch...")
            await self.client.send_roll_pitch_yaw(roll=1000, pitch=1400, yaw=1000)
            await asyncio.sleep(0.5)
            
            logger.info("Test du yaw...")
            await self.client.send_roll_pitch_yaw(roll=1000, pitch=1000, yaw=1500)
            await asyncio.sleep(0.5)
            
            logger.info("✅ Tests de contrôle de base terminés")
            
        except Exception as e:
            logger.error(f"❌ Erreur lors du contrôle: {e}")
            return False
        
        return True
    
    async def demo_advanced_control(self):
        """Démonstration de contrôle avancé"""
        logger.info("🚁 Démonstration de contrôle avancé")
        logger.info("=" * 50)
        
        if not self.client.is_connected():
            logger.error("❌ Non connecté au serveur")
            return False
        
        try:
            # Séquence de vol simulée
            logger.info("Décollage...")
            await self.client.send_command(IBusChannelValues(throttle=1500, roll=1000, pitch=1000, yaw=1000))
            await asyncio.sleep(1)
            
            logger.info("Montée...")
            await self.client.send_command(IBusChannelValues(throttle=1700, roll=1000, pitch=1000, yaw=1000))
            await asyncio.sleep(1)
            
            logger.info("Vol stationnaire...")
            await self.client.send_command(IBusChannelValues(throttle=1500, roll=1000, pitch=1000, yaw=1000))
            await asyncio.sleep(1)
            
            logger.info("Rotation à gauche...")
            await self.client.send_command(IBusChannelValues(throttle=1500, roll=1000, pitch=1000, yaw=1200))
            await asyncio.sleep(1)
            
            logger.info("Rotation à droite...")
            await self.client.send_command(IBusChannelValues(throttle=1500, roll=1000, pitch=1000, yaw=800))
            await asyncio.sleep(1)
            
            logger.info("Inclinaison avant...")
            await self.client.send_command(IBusChannelValues(throttle=1500, roll=1000, pitch=1200, yaw=1000))
            await asyncio.sleep(1)
            
            logger.info("Inclinaison arrière...")
            await self.client.send_command(IBusChannelValues(throttle=1500, roll=1000, pitch=800, yaw=1000))
            await asyncio.sleep(1)
            
            logger.info("Inclinaison gauche...")
            await self.client.send_command(IBusChannelValues(throttle=1500, roll=1200, pitch=1000, yaw=1000))
            await asyncio.sleep(1)
            
            logger.info("Inclinaison droite...")
            await self.client.send_command(IBusChannelValues(throttle=1500, roll=800, pitch=1000, yaw=1000))
            await asyncio.sleep(1)
            
            logger.info("✅ Séquence de vol terminée")
            
        except Exception as e:
            logger.error(f"❌ Erreur lors du contrôle avancé: {e}")
            return False
        
        return True
    
    async def demo_safety_features(self):
        """Démonstration des fonctionnalités de sécurité"""
        logger.info("🛡️ Démonstration des fonctionnalités de sécurité")
        logger.info("=" * 50)
        
        if not self.client.is_connected():
            logger.error("❌ Non connecté au serveur")
            return False
        
        try:
            # Test de reset
            logger.info("Test de réinitialisation...")
            await self.client.reset_command()
            await asyncio.sleep(1)
            
            # Test d'arrêt d'urgence
            logger.info("Test d'arrêt d'urgence...")
            await self.client.emergency_stop()
            await asyncio.sleep(1)
            
            logger.info("✅ Tests de sécurité terminés")
            
        except Exception as e:
            logger.error(f"❌ Erreur lors des tests de sécurité: {e}")
            return False
        
        return True
    
    async def demo_performance_test(self):
        """Démonstration de test de performance"""
        logger.info("⚡ Test de performance")
        logger.info("=" * 50)
        
        if not self.client.is_connected():
            logger.error("❌ Non connecté au serveur")
            return False
        
        try:
            # Test de performance avec de nombreuses commandes
            num_commands = 50
            logger.info(f"Envoi de {num_commands} commandes rapides...")
            
            start_time = time.time()
            
            for i in range(num_commands):
                throttle = 1000 + (i % 1000)  # Variation du throttle
                await self.client.send_command(IBusChannelValues(throttle=throttle))
                
                # Petit délai pour éviter de surcharger
                if i % 10 == 0:
                    await asyncio.sleep(0.01)
            
            end_time = time.time()
            duration = end_time - start_time
            
            logger.info(f"✅ {num_commands} commandes envoyées en {duration:.2f}s")
            logger.info(f"📊 Vitesse moyenne: {num_commands/duration:.1f} commandes/seconde")
            
        except Exception as e:
            logger.error(f"❌ Erreur lors du test de performance: {e}")
            return False
        
        return True
    
    async def demo_realtime_control(self):
        """Démonstration de contrôle en temps réel"""
        logger.info("🔄 Démonstration de contrôle en temps réel")
        logger.info("=" * 50)
        
        if not self.client.is_connected():
            logger.error("❌ Non connecté au serveur")
            return False
        
        try:
            # Simulation de contrôle en temps réel avec des patterns
            patterns = [
                {"name": "Sinusoïde", "func": lambda t: int(1000 + 500 * (1 + (t % 20) / 20))},
                {"name": "Carré", "func": lambda t: 1200 if (t % 20) < 10 else 800},
                {"name": "Triangulaire", "func": lambda t: int(1000 + 400 * abs((t % 20) - 10) / 10)},
            ]
            
            for pattern in patterns:
                logger.info(f"Pattern: {pattern['name']}")
                
                for i in range(50):  # 5 secondes à 10Hz
                    throttle = pattern['func'](i)
                    await self.client.send_command(IBusChannelValues(throttle=throttle))
                    await asyncio.sleep(0.1)
                
                await asyncio.sleep(0.5)  # Pause entre les patterns
            
            logger.info("✅ Contrôle en temps réel terminé")
            
        except Exception as e:
            logger.error(f"❌ Erreur lors du contrôle temps réel: {e}")
            return False
        
        return True
    
    async def run_full_demo(self):
        """Exécute la démonstration complète"""
        logger.info("🚁 Démonstration complète du client WebSocket iBus")
        logger.info("=" * 60)
        
        try:
            # 1. Connexion de base
            if not await self.demo_basic_connection():
                return False
            
            await asyncio.sleep(1)
            
            # 2. Contrôle de base
            if not await self.demo_basic_control():
                return False
            
            await asyncio.sleep(1)
            
            # 3. Contrôle avancé
            if not await self.demo_advanced_control():
                return False
            
            await asyncio.sleep(1)
            
            # 4. Fonctionnalités de sécurité
            if not await self.demo_safety_features():
                return False
            
            await asyncio.sleep(1)
            
            # 5. Test de performance
            if not await self.demo_performance_test():
                return False
            
            await asyncio.sleep(1)
            
            # 6. Contrôle en temps réel
            if not await self.demo_realtime_control():
                return False
            
            logger.info("🎉 Démonstration complète terminée avec succès!")
            
        except Exception as e:
            logger.error(f"❌ Erreur lors de la démonstration: {e}")
            return False
        
        finally:
            # Déconnexion
            if self.client.is_connected():
                logger.info("Déconnexion...")
                await self.client.disconnect()
        
        return True


def demo_sync_client():
    """Démonstration du client synchrone"""
    logger.info("🔄 Démonstration du client synchrone")
    logger.info("=" * 50)
    
    try:
        with WebSocketIBusClientSync(server_url="http://localhost:5010") as client:
            logger.info("✅ Client synchrone connecté")
            
            # Test de commandes synchrones
            logger.info("Envoi de commandes synchrones...")
            
            client.send_throttle(1500)
            time.sleep(0.5)
            
            client.send_roll_pitch_yaw(1200, 1300, 1100)
            time.sleep(0.5)
            
            client.reset_command()
            time.sleep(0.5)
            
            logger.info("✅ Démonstration synchrone terminée")
            
    except Exception as e:
        logger.error(f"❌ Erreur dans la démonstration synchrone: {e}")


async def main():
    """Fonction principale"""
    print("🚁 Démonstration du Client WebSocket iBus")
    print("=" * 60)
    print("📡 Ce script démontre l'utilisation du client WebSocket iBus")
    print("🔌 Assurez-vous que le serveur WebSocket iBus est démarré sur le port 5010")
    print()
    
    # Demander le type de démonstration
    print("Choisissez le type de démonstration:")
    print("1. Démonstration complète (recommandée)")
    print("2. Démonstration synchrone")
    print("3. Test de connexion uniquement")
    
    choice = input("Votre choix (1-3): ").strip()
    
    if choice == "1":
        # Démonstration complète
        demo = WebSocketIBusDemo()
        await demo.run_full_demo()
        
    elif choice == "2":
        # Démonstration synchrone
        demo_sync_client()
        
    elif choice == "3":
        # Test de connexion uniquement
        demo = WebSocketIBusDemo()
        await demo.demo_basic_connection()
        
    else:
        print("❌ Choix invalide")
        return
    
    print("\n🎉 Démonstration terminée!")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Démonstration interrompue par l'utilisateur")
    except Exception as e:
        print(f"❌ Erreur: {e}")
        sys.exit(1)
