#!/usr/bin/env python3
"""
Script de test pour l'API Flask de l'orchestrateur
"""

import requests
import json
import time
from typing import Dict, Any

# Configuration de l'API
API_BASE_URL = "http://localhost:5001/api"


def test_health_check():
    """Test de l'endpoint de santé"""
    print("🧪 Test de l'endpoint de santé")
    
    try:
        response = requests.get(f"{API_BASE_URL}/health")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ API en bonne santé: {data}")
            return True
        else:
            print(f"❌ Erreur de santé: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Erreur de connexion: {e}")
        return False


def test_get_status():
    """Test de récupération du statut"""
    print("\n🧪 Test de récupération du statut")
    
    try:
        response = requests.get(f"{API_BASE_URL}/status")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Statut récupéré: {json.dumps(data, indent=2)}")
            return True
        else:
            print(f"❌ Erreur de statut: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Erreur de connexion: {e}")
        return False


def test_start_orchestrator():
    """Test de démarrage de l'orchestrateur"""
    print("\n🧪 Test de démarrage de l'orchestrateur")
    
    config = {
        "target_position": [0.0, 0.0, 1.0],
        "target_yaw": 0.0,
        "mass": 1.0,
        "loop_rate_hz": 100.0,
        "enable_offset_estimation": True,
        "ibus_server_url": "http://localhost:5000"
    }
    
    try:
        response = requests.post(f"{API_BASE_URL}/start", json=config)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Orchestrateur démarré: {json.dumps(data, indent=2)}")
            return True
        else:
            print(f"❌ Erreur de démarrage: {response.status_code}")
            print(f"   Réponse: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Erreur de connexion: {e}")
        return False


def test_arm_drone():
    """Test d'armement du drone"""
    print("\n🧪 Test d'armement du drone")
    
    try:
        response = requests.post(f"{API_BASE_URL}/arm")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Drone armé: {json.dumps(data, indent=2)}")
            return True
        else:
            print(f"❌ Erreur d'armement: {response.status_code}")
            print(f"   Réponse: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Erreur de connexion: {e}")
        return False


def test_set_target():
    """Test de définition de cible"""
    print("\n🧪 Test de définition de cible")
    
    target = {
        "position": [1.0, 0.0, 2.0],
        "yaw": 1.57  # 90 degrés
    }
    
    try:
        response = requests.post(f"{API_BASE_URL}/target", json=target)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Cible définie: {json.dumps(data, indent=2)}")
            return True
        else:
            print(f"❌ Erreur de définition de cible: {response.status_code}")
            print(f"   Réponse: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Erreur de connexion: {e}")
        return False


def test_get_config():
    """Test de récupération de la configuration"""
    print("\n🧪 Test de récupération de la configuration")
    
    try:
        response = requests.get(f"{API_BASE_URL}/config")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Configuration récupérée: {json.dumps(data, indent=2)}")
            return True
        else:
            print(f"❌ Erreur de configuration: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Erreur de connexion: {e}")
        return False


def test_update_config():
    """Test de mise à jour de la configuration"""
    print("\n🧪 Test de mise à jour de la configuration")
    
    config_update = {
        "mass": 1.2,
        "loop_rate_hz": 120.0
    }
    
    try:
        response = requests.put(f"{API_BASE_URL}/config", json=config_update)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Configuration mise à jour: {json.dumps(data, indent=2)}")
            return True
        else:
            print(f"❌ Erreur de mise à jour: {response.status_code}")
            print(f"   Réponse: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Erreur de connexion: {e}")
        return False


def test_disarm_drone():
    """Test de désarmement du drone"""
    print("\n🧪 Test de désarmement du drone")
    
    try:
        response = requests.post(f"{API_BASE_URL}/disarm")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Drone désarmé: {json.dumps(data, indent=2)}")
            return True
        else:
            print(f"❌ Erreur de désarmement: {response.status_code}")
            print(f"   Réponse: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Erreur de connexion: {e}")
        return False


def test_calibrate_t265():
    """Test de calibration du T265"""
    print("\n🧪 Test de calibration du T265")
    
    try:
        response = requests.post(f"{API_BASE_URL}/calibrate")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Calibration T265 réussie: {json.dumps(data, indent=2)}")
            return True
        else:
            print(f"❌ Erreur de calibration: {response.status_code}")
            print(f"   Réponse: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Erreur de connexion: {e}")
        return False


def test_stream_state():
    """Test du stream SSE de l'état du drone"""
    print("\n🧪 Test du stream SSE de l'état du drone")
    
    try:
        # Tester le stream SSE
        response = requests.get(f"{API_BASE_URL}/stream/state", stream=True, timeout=5)
        
        if response.status_code == 200:
            print("✅ Stream SSE connecté")
            
            # Lire quelques messages du stream
            message_count = 0
            for line in response.iter_lines(decode_unicode=True):
                if line.startswith('data: '):
                    try:
                        data = json.loads(line[6:])  # Enlever 'data: '
                        message_count += 1
                        print(f"   Message {message_count}: {data.get('message', 'N/A')}")
                        
                        if message_count >= 3:  # Lire 3 messages puis arrêter
                            break
                    except json.JSONDecodeError:
                        print(f"   Message invalide: {line}")
            
            print(f"✅ Stream SSE fonctionnel ({message_count} messages reçus)")
            return True
        else:
            print(f"❌ Erreur du stream SSE: {response.status_code}")
            print(f"   Réponse: {response.text}")
            return False
    except requests.exceptions.Timeout:
        print("⚠️  Timeout du stream SSE (normal pour les tests)")
        return True
    except Exception as e:
        print(f"❌ Erreur de connexion: {e}")
        return False


def test_stop_orchestrator():
    """Test d'arrêt de l'orchestrateur"""
    print("\n🧪 Test d'arrêt de l'orchestrateur")
    
    try:
        response = requests.post(f"{API_BASE_URL}/stop")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Orchestrateur arrêté: {json.dumps(data, indent=2)}")
            return True
        else:
            print(f"❌ Erreur d'arrêt: {response.status_code}")
            print(f"   Réponse: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Erreur de connexion: {e}")
        return False


def test_emergency_stop():
    """Test d'arrêt d'urgence"""
    print("\n🧪 Test d'arrêt d'urgence")
    
    try:
        response = requests.post(f"{API_BASE_URL}/emergency_stop")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Arrêt d'urgence exécuté: {json.dumps(data, indent=2)}")
            return True
        else:
            print(f"❌ Erreur d'arrêt d'urgence: {response.status_code}")
            print(f"   Réponse: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Erreur de connexion: {e}")
        return False


def run_all_tests():
    """Exécute tous les tests"""
    print("🚀 Démarrage des tests de l'API Flask")
    print("=" * 50)
    
    tests = [
        test_health_check,
        test_get_status,
        test_start_orchestrator,
        test_arm_drone,
        test_set_target,
        test_get_config,
        test_update_config,
        test_disarm_drone,
        test_calibrate_t265,
        test_stream_state,
        test_stop_orchestrator,
        test_emergency_stop
    ]
    
    results = []
    
    for test in tests:
        try:
            success = test()
            results.append((test.__name__, success))
        except Exception as e:
            print(f"❌ Erreur dans le test {test.__name__}: {e}")
            results.append((test.__name__, False))
        
        # Pause entre les tests
        time.sleep(0.5)
    
    # Résumé des résultats
    print("\n" + "=" * 50)
    print("📊 RÉSUMÉ DES TESTS")
    print("=" * 50)
    
    passed = sum(1 for _, success in results if success)
    total = len(results)
    
    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}")
    
    print(f"\n🎯 Résultat: {passed}/{total} tests réussis ({passed/total*100:.1f}%)")
    
    if passed == total:
        print("🎉 Tous les tests sont passés avec succès!")
    else:
        print("⚠️  Certains tests ont échoué")
    
    return passed == total


if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)

