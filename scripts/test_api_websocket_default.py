#!/usr/bin/env python3
"""
Script de test pour vérifier que l'API utilise WebSocket par défaut.
"""

import requests
import json
import time

def test_api_websocket_default():
    """Test que l'API utilise WebSocket par défaut"""
    base_url = "http://localhost:5001"
    
    print("🚁 Test de l'API avec WebSocket par défaut")
    print("=" * 50)
    
    try:
        # 1. Vérifier les types de clients disponibles
        print("1. 📋 Récupération des types de clients iBus...")
        response = requests.get(f"{base_url}/api/ibus_client_types")
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Types disponibles: {[t['type'] for t in data['available_types']]}")
            print(f"   ✅ Type par défaut: {data['default_type']}")
            assert data['default_type'] == 'websocket', "Le type par défaut devrait être 'websocket'"
        else:
            print(f"   ❌ Erreur: {response.status_code}")
            return False
        
        # 2. Vérifier l'état initial
        print("\n2. 📊 État initial de l'API...")
        response = requests.get(f"{base_url}/api/status")
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Statut: {data['status']}")
            print(f"   ✅ Type client iBus: {data['ibus_client_type']}")
            print(f"   ✅ URL serveur iBus: {data['ibus_server_url']}")
            assert data['ibus_client_type'] == 'websocket', "Le type par défaut devrait être 'websocket'"
        else:
            print(f"   ❌ Erreur: {response.status_code}")
            return False
        
        # 3. Démarrer l'orchestrateur avec les paramètres par défaut
        print("\n3. 🚀 Démarrage de l'orchestrateur avec WebSocket...")
        start_data = {
            "target_position": [0.0, 0.0, 1.0],
            "target_yaw": 0.0,
            "mass": 1.0,
            "loop_rate_hz": 100.0,
            "enable_offset_estimation": True,
            "ibus_client_type": "websocket"  # Explicitement WebSocket
        }
        
        response = requests.post(f"{base_url}/api/start", json=start_data)
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Orchestrateur démarré: {data['success']}")
            print(f"   ✅ Message: {data['message']}")
        else:
            print(f"   ❌ Erreur de démarrage: {response.status_code}")
            print(f"   Détail: {response.text}")
            return False
        
        # 4. Vérifier l'état après démarrage
        print("\n4. 📊 État après démarrage...")
        response = requests.get(f"{base_url}/api/status")
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Statut: {data['status']}")
            print(f"   ✅ Type client iBus: {data['ibus_client_type']}")
            print(f"   ✅ Connecté iBus: {data['ibus_connected']}")
            assert data['ibus_client_type'] == 'websocket', "Le type devrait rester 'websocket'"
        else:
            print(f"   ❌ Erreur: {response.status_code}")
            return False
        
        # 5. Récupérer les informations du client iBus
        print("\n5. 🔍 Informations du client iBus...")
        response = requests.get(f"{base_url}/api/ibus_client_info")
        if response.status_code == 200:
            data = response.json()
            client_info = data['ibus_client_info']
            print(f"   ✅ Type: {client_info['client_type']}")
            print(f"   ✅ URL serveur: {client_info['server_url']}")
            print(f"   ✅ Connecté: {client_info['is_connected']}")
            print(f"   ✅ Commandes envoyées: {client_info['total_commands_sent']}")
            assert client_info['client_type'] == 'websocket', "Le type devrait être 'websocket'"
        else:
            print(f"   ❌ Erreur: {response.status_code}")
            return False
        
        # 6. Tester le changement de type de client
        print("\n6. 🔄 Test de changement vers REST...")
        change_data = {"ibus_client_type": "rest"}
        response = requests.post(f"{base_url}/api/set_ibus_client_type", json=change_data)
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Changement réussi: {data['message']}")
            print(f"   ✅ Nouveau type: {data['ibus_client_type']}")
        else:
            print(f"   ❌ Erreur de changement: {response.status_code}")
            return False
        
        # 7. Vérifier le changement
        print("\n7. 📊 Vérification du changement...")
        response = requests.get(f"{base_url}/api/status")
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Type client iBus: {data['ibus_client_type']}")
            assert data['ibus_client_type'] == 'rest', "Le type devrait être 'rest'"
        else:
            print(f"   ❌ Erreur: {response.status_code}")
            return False
        
        # 8. Revenir à WebSocket
        print("\n8. 🔄 Retour vers WebSocket...")
        change_data = {"ibus_client_type": "websocket"}
        response = requests.post(f"{base_url}/api/set_ibus_client_type", json=change_data)
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Retour réussi: {data['message']}")
        else:
            print(f"   ❌ Erreur de retour: {response.status_code}")
            return False
        
        # 9. Arrêter l'orchestrateur
        print("\n9. 🛑 Arrêt de l'orchestrateur...")
        response = requests.post(f"{base_url}/api/stop")
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Orchestrateur arrêté: {data['success']}")
        else:
            print(f"   ❌ Erreur d'arrêt: {response.status_code}")
            return False
        
        print("\n🎉 Tous les tests sont passés !")
        print("✅ L'API utilise bien WebSocket par défaut")
        print("✅ Le changement de type de client fonctionne")
        return True
        
    except requests.exceptions.ConnectionError:
        print("❌ Impossible de se connecter à l'API")
        print("💡 Assurez-vous que l'API est démarrée sur le port 5001")
        return False
    except Exception as e:
        print(f"❌ Erreur inattendue: {e}")
        return False

def test_api_health():
    """Test de santé de l'API"""
    base_url = "http://localhost:5001"
    
    try:
        response = requests.get(f"{base_url}/api/health")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ API en bonne santé: {data['status']}")
            return True
        else:
            print(f"❌ API non disponible: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ API non accessible")
        return False

if __name__ == "__main__":
    print("🚁 Test de l'API Orchestrateur avec WebSocket par défaut")
    print("=" * 60)
    
    # Test de santé
    if not test_api_health():
        print("\n💡 Pour démarrer l'API:")
        print("   cd api_server")
        print("   python async_app.py")
        exit(1)
    
    # Test principal
    success = test_api_websocket_default()
    
    if success:
        print("\n🎯 Résumé:")
        print("   • L'API utilise WebSocket par défaut ✅")
        print("   • Le changement de type de client fonctionne ✅")
        print("   • L'orchestrateur peut utiliser les deux clients ✅")
        print("   • L'interface commune fonctionne parfaitement ✅")
    else:
        print("\n❌ Certains tests ont échoué")
        exit(1)


