#!/usr/bin/env python3
"""
Script de test rapide pour l'interface WebSocket iBus.

Ce script effectue des tests basiques et rapides du client WebSocket iBus.
"""

import asyncio
import time
import sys
import os

# Ajouter le répertoire src au path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.utils.websocket_ibus_client import WebSocketIBusClient
from src.utils.ibus_interface import (
    IBusChannelValues, 
    IBusClientConfig, 
    IBusClientFactory,
    create_test_command
)


async def quick_test():
    """Test rapide de l'interface WebSocket"""
    print("🚁 Test rapide de l'interface WebSocket iBus")
    print("=" * 50)
    
    server_url = "http://localhost:5010"
    tests_passed = 0
    total_tests = 0
    
    def test_result(test_name: str, success: bool, message: str = ""):
        nonlocal tests_passed, total_tests
        total_tests += 1
        if success:
            tests_passed += 1
            print(f"✅ {test_name}: {message}")
        else:
            print(f"❌ {test_name}: {message}")
    
    try:
        # Test 1: Création du client
        print("\n1. 🔧 Création du client WebSocket...")
        client = WebSocketIBusClient(
            server_url=server_url,
            reconnect=False,
            timeout=5.0
        )
        test_result("Création client", True, "Client WebSocket créé")
        
        # Test 2: Connexion
        print("\n2. 🔌 Test de connexion...")
        connected = await client.connect()
        test_result("Connexion", connected, "Connecté" if connected else "Échec de connexion")
        
        if connected:
            # Test 3: Envoi de commande
            print("\n3. 🎮 Test d'envoi de commande...")
            command = create_test_command(throttle=1500, roll=1200)
            result = await client.send_command(command)
            test_result("Envoi commande", result, "Commande envoyée" if result else "Échec d'envoi")
            
            # Test 4: Throttle uniquement
            print("\n4. 🚀 Test d'envoi de throttle...")
            result = await client.send_throttle(1600)
            test_result("Envoi throttle", result, "Throttle envoyé" if result else "Échec d'envoi")
            
            # Test 5: Roll/Pitch/Yaw
            print("\n5. 🎯 Test d'envoi roll/pitch/yaw...")
            result = await client.send_roll_pitch_yaw(1100, 1400, 900)
            test_result("Envoi RPY", result, "RPY envoyés" if result else "Échec d'envoi")
            
            # Test 6: Reset
            print("\n6. 🔄 Test de reset...")
            result = await client.reset_command()
            test_result("Reset", result, "Reset envoyé" if result else "Échec de reset")
            
            # Test 7: Arrêt d'urgence
            print("\n7. 🚨 Test d'arrêt d'urgence...")
            result = await client.emergency_stop()
            test_result("Arrêt d'urgence", result, "Arrêt envoyé" if result else "Échec d'arrêt")
            
            # Test 8: Statut du serveur
            print("\n8. 📊 Test de récupération du statut...")
            status = await client.get_server_status()
            test_result("Statut serveur", status is not None, 
                       "Statut récupéré" if status else "Pas de statut")
            
            # Test 9: Commande actuelle
            print("\n9. 📋 Test de récupération de commande...")
            current = await client.get_current_command()
            test_result("Commande actuelle", current is not None,
                       "Commande récupérée" if current else "Pas de commande")
            
            # Test 10: Déconnexion
            print("\n10. 🔌 Test de déconnexion...")
            await client.disconnect()
            test_result("Déconnexion", not client.is_connected, "Déconnecté")
        
        # Test 11: Interface commune via factory
        print("\n11. 🔗 Test de l'interface commune...")
        config = IBusClientConfig(
            server_url=server_url,
            client_type="websocket",
            timeout=5.0,
            reconnect=False
        )
        
        factory_client = IBusClientFactory.create_client(config)
        test_result("Factory WebSocket", factory_client is not None, "Client créé via factory")
        
        # Test 12: Context manager
        print("\n12. 🔧 Test du context manager...")
        try:
            async with WebSocketIBusClient(
                server_url=server_url,
                reconnect=False,
                timeout=5.0
            ) as ctx_client:
                if ctx_client.is_connected:
                    command = create_test_command(throttle=1500)
                    result = await ctx_client.send_command(command)
                    test_result("Context manager", result, "Commande dans context")
                else:
                    test_result("Context manager", False, "Non connecté dans context")
        except Exception as e:
            test_result("Context manager", False, f"Erreur: {e}")
        
        # Test 13: Callbacks d'événements
        print("\n13. 📡 Test des callbacks...")
        callback_received = False
        
        def test_callback(data):
            nonlocal callback_received
            callback_received = True
        
        event_client = WebSocketIBusClient(
            server_url=server_url,
            reconnect=False,
            timeout=5.0
        )
        
        event_client.on_event('connected', test_callback)
        connected = await event_client.connect()
        
        if connected:
            await asyncio.sleep(0.5)  # Attendre les callbacks
            await event_client.disconnect()
            test_result("Callbacks", callback_received, "Callback reçu" if callback_received else "Pas de callback")
        else:
            test_result("Callbacks", False, "Connexion échouée")
        
        # Test 14: Validation de commandes
        print("\n14. 🛡️ Test de validation...")
        try:
            invalid_command = IBusChannelValues(throttle=2500)  # Valeur invalide
            test_result("Validation", False, "Commande invalide acceptée")
        except ValueError:
            test_result("Validation", True, "Commande invalide rejetée")
        
        # Test 15: Performance rapide
        print("\n15. ⚡ Test de performance...")
        perf_client = WebSocketIBusClient(
            server_url=server_url,
            reconnect=False,
            timeout=5.0
        )
        
        await perf_client.connect()
        
        if perf_client.is_connected:
            start_time = time.time()
            
            for i in range(10):  # 10 commandes pour le test rapide
                command = create_test_command(throttle=1000 + i * 100)
                await perf_client.send_command(command)
            
            end_time = time.time()
            duration = end_time - start_time
            
            await perf_client.disconnect()
            
            test_result("Performance", duration < 5.0, 
                       f"10 commandes en {duration:.2f}s" if duration < 5.0 else "Performance lente")
        else:
            test_result("Performance", False, "Non connecté")
        
    except Exception as e:
        print(f"❌ Erreur inattendue: {e}")
        test_result("Tests généraux", False, f"Exception: {e}")
    
    # Résumé
    print("\n" + "=" * 50)
    print("📊 RÉSUMÉ DU TEST RAPIDE")
    print("=" * 50)
    print(f"📈 Tests exécutés: {total_tests}")
    print(f"✅ Tests réussis: {tests_passed}")
    print(f"❌ Tests échoués: {total_tests - tests_passed}")
    print(f"📊 Taux de réussite: {(tests_passed/total_tests)*100:.1f}%")
    
    if tests_passed == total_tests:
        print("\n🎉 Tous les tests sont passés !")
        print("✅ L'interface WebSocket iBus fonctionne parfaitement")
        return True
    else:
        print(f"\n⚠️ {total_tests - tests_passed} test(s) ont échoué")
        print("🔧 Vérifiez les erreurs ci-dessus")
        return False


async def main():
    """Fonction principale"""
    try:
        success = await quick_test()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n🛑 Test interrompu par l'utilisateur")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Erreur: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())


