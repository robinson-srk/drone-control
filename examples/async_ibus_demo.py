#!/usr/bin/env python3
"""
Démonstration du client iBus asynchrone
Montre comment utiliser AsyncIBusClient avec asyncio
"""

import sys
import os
import asyncio
import time

# Ajout du chemin src au PYTHONPATH
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from utils.ibus_client import AsyncIBusClient, IBusChannelValues


async def demo_basic_async_usage():
    """Démonstration basique de l'utilisation asynchrone"""
    print("🚁 Démonstration du client iBus asynchrone")
    print("=" * 50)
    
    # Utilisation avec context manager
    async with AsyncIBusClient(base_url="http://localhost:5000") as client:
        try:
            # Vérification de la santé du serveur
            print("🔍 Vérification de la santé du serveur...")
            is_healthy = await client.is_server_healthy()
            print(f"   Serveur en bonne santé: {is_healthy}")
            
            if is_healthy:
                # Récupération du statut
                print("\n📊 Récupération du statut du serveur...")
                status = await client.get_server_status()
                print(f"   Serveur en cours: {status.is_running}")
                print(f"   iBus actif: {status.ibus_active}")
                print(f"   Uptime: {status.uptime:.1f}s")
                print(f"   Commandes envoyées: {status.total_commands_sent}")
                
                # Récupération de la commande actuelle
                print("\n🎮 Récupération de la commande actuelle...")
                current_cmd = await client.get_current_command()
                print(f"   Throttle: {current_cmd.throttle}")
                print(f"   Roll: {current_cmd.roll}")
                print(f"   Pitch: {current_cmd.pitch}")
                print(f"   Yaw: {current_cmd.yaw}")
                
                # Test d'envoi de commandes
                print("\n🚀 Test d'envoi de commandes...")
                
                # Commande complète
                new_channels = IBusChannelValues(
                    throttle=1200,  # 60% throttle
                    roll=1100,      # Légère inclinaison droite
                    pitch=1000,     # Neutre
                    yaw=1000        # Neutre
                )
                
                result = await client.update_control_command(new_channels)
                print(f"   Commande complète envoyée: {result}")
                
                # Commandes individuelles
                await client.set_throttle(1500)  # 75% throttle
                await client.set_roll(900)       # Inclinaison gauche
                await client.set_pitch(1100)     # Inclinaison avant
                
                print("   Commandes individuelles envoyées")
                
                # Récupération des canaux
                print("\n📡 État des canaux...")
                channels = await client.get_channels_status()
                for channel in channels:
                    print(f"   {channel.name}: {channel.value} - {channel.description}")
                
                # Test d'arrêt d'urgence
                print("\n🛑 Test d'arrêt d'urgence...")
                emergency_result = await client.emergency_stop()
                print(f"   Arrêt d'urgence: {emergency_result}")
                
                # Retour au neutre
                print("\n🔄 Retour au neutre...")
                reset_result = await client.reset_to_neutral()
                print(f"   Reset: {reset_result}")
                
            else:
                print("❌ Serveur iBus non accessible")
                
        except Exception as e:
            print(f"❌ Erreur: {e}")


async def demo_concurrent_commands():
    """Démonstration de commandes concurrentes"""
    print("\n🚁 Démonstration de commandes concurrentes")
    print("=" * 50)
    
    async with AsyncIBusClient(base_url="http://localhost:5000") as client:
        try:
            # Vérification de la santé
            if not await client.is_server_healthy():
                print("❌ Serveur iBus non accessible")
                return
            
            # Création de plusieurs tâches concurrentes
            tasks = []
            
            # Tâche 1: Changements de throttle
            async def throttle_task():
                for i in range(5):
                    throttle_val = 1000 + (i * 200)  # 1000, 1200, 1400, 1600, 1800
                    await client.set_throttle(throttle_val)
                    print(f"   Throttle {i+1}: {throttle_val}")
                    await asyncio.sleep(0.1)
            
            # Tâche 2: Changements de roll
            async def roll_task():
                for i in range(5):
                    roll_val = 1000 + (i * 100) if i < 3 else 1000 - ((i-2) * 100)
                    await client.set_roll(roll_val)
                    print(f"   Roll {i+1}: {roll_val}")
                    await asyncio.sleep(0.15)
            
            # Tâche 3: Changements de pitch
            async def pitch_task():
                for i in range(5):
                    pitch_val = 1000 + (i * 50) if i < 3 else 1000 - ((i-2) * 50)
                    await client.set_pitch(pitch_val)
                    print(f"   Pitch {i+1}: {pitch_val}")
                    await asyncio.sleep(0.12)
            
            # Lancement des tâches concurrentes
            print("🔄 Lancement des tâches concurrentes...")
            start_time = time.time()
            
            tasks = [
                asyncio.create_task(throttle_task()),
                asyncio.create_task(roll_task()),
                asyncio.create_task(pitch_task())
            ]
            
            # Attente de la fin de toutes les tâches
            await asyncio.gather(*tasks)
            
            elapsed = time.time() - start_time
            print(f"✅ Toutes les tâches terminées en {elapsed:.2f}s")
            
            # Retour au neutre
            await client.reset_to_neutral()
            print("🔄 Retour au neutre")
            
        except Exception as e:
            print(f"❌ Erreur: {e}")


async def demo_performance():
    """Démonstration de performance avec de nombreuses commandes"""
    print("\n🚁 Démonstration de performance")
    print("=" * 50)
    
    async with AsyncIBusClient(base_url="http://localhost:5000") as client:
        try:
            if not await client.is_server_healthy():
                print("❌ Serveur iBus non accessible")
                return
            
            print("🚀 Test de performance avec 100 commandes...")
            start_time = time.time()
            
            # Envoi de 100 commandes rapidement
            for i in range(100):
                throttle_val = 1000 + (i % 20) * 50  # 1000-1950
                await client.set_throttle(throttle_val)
                
                if i % 20 == 0:
                    print(f"   Commande {i+1}/100")
            
            elapsed = time.time() - start_time
            commands_per_second = 100 / elapsed
            
            print(f"✅ 100 commandes envoyées en {elapsed:.2f}s")
            print(f"   Performance: {commands_per_second:.1f} commandes/seconde")
            
            # Retour au neutre
            await client.reset_to_neutral()
            
        except Exception as e:
            print(f"❌ Erreur: {e}")


async def main():
    """Fonction principale"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Démonstration du client iBus asynchrone")
    parser.add_argument("--demo", choices=["basic", "concurrent", "performance", "all"], 
                       default="all", help="Type de démonstration")
    
    args = parser.parse_args()
    
    try:
        if args.demo == "basic" or args.demo == "all":
            await demo_basic_async_usage()
        
        if args.demo == "concurrent" or args.demo == "all":
            await demo_concurrent_commands()
        
        if args.demo == "performance" or args.demo == "all":
            await demo_performance()
            
    except KeyboardInterrupt:
        print("\n⏹️  Arrêt demandé par l'utilisateur")
    except Exception as e:
        print(f"❌ Erreur fatale: {e}")


if __name__ == "__main__":
    # Exécution de la boucle d'événements asyncio
    asyncio.run(main())
