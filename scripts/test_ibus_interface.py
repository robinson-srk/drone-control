#!/usr/bin/env python3
"""
Script de test rapide pour l'interface commune iBus.

Ce script teste que l'interface commune fonctionne correctement
avec les deux implémentations (REST et WebSocket).
"""

import asyncio
import sys
import os
from unittest.mock import AsyncMock, patch

# Ajouter le répertoire src au path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

def test_imports():
    """Test des imports"""
    print("🔍 Test des imports...")
    
    try:
        from src.utils.ibus_interface import (
            IBusClientInterface,
            IBusChannelValues,
            IBusServerStatus,
            IBusChannelInfo,
            IBusClientConfig,
            IBusClientFactory,
            create_neutral_command,
            create_emergency_stop_command,
            create_test_command
        )
        print("✅ Imports de l'interface commune réussis")
        
        from src.utils.ibus_client import IBusClient
        print("✅ Import du client REST réussi")
        
        from src.utils.websocket_ibus_client import WebSocketIBusClient
        print("✅ Import du client WebSocket réussi")
        
        return True
    except ImportError as e:
        print(f"❌ Erreur d'import: {e}")
        return False

def test_models():
    """Test des modèles Pydantic"""
    print("🔍 Test des modèles Pydantic...")
    
    try:
        from src.utils.ibus_interface import IBusChannelValues, IBusServerStatus, IBusClientConfig
        
        # Test IBusChannelValues
        values = IBusChannelValues(throttle=1500, roll=1200)
        assert values.throttle == 1500
        assert values.roll == 1200
        assert values.is_neutral() is False
        
        neutral = IBusChannelValues()
        assert neutral.is_neutral() is True
        
        emergency = IBusChannelValues(throttle=0)
        assert emergency.is_emergency_stop() is True
        
        # Test IBusServerStatus
        status = IBusServerStatus(
            is_running=True,
            ibus_active=True,
            uptime=100.0,
            total_commands_sent=50
        )
        assert status.is_running is True
        assert status.ibus_active is True
        
        # Test IBusClientConfig
        config = IBusClientConfig(
            server_url="http://localhost:5010",
            client_type="websocket",
            timeout=10.0
        )
        assert config.server_url == "http://localhost:5010"
        assert config.client_type == "websocket"
        
        print("✅ Modèles Pydantic OK")
        return True
    except Exception as e:
        print(f"❌ Erreur des modèles: {e}")
        return False

def test_factory():
    """Test de la factory"""
    print("🔍 Test de la factory...")
    
    try:
        from src.utils.ibus_interface import IBusClientFactory, IBusClientConfig
        
        # Test création client REST
        rest_config = IBusClientConfig(client_type="rest")
        
        with patch('src.utils.ibus_client.IBusClient') as mock_client:
            client = IBusClientFactory.create_client(rest_config)
            mock_client.assert_called_once()
        
        # Test création client WebSocket
        ws_config = IBusClientConfig(client_type="websocket")
        
        with patch('src.utils.websocket_ibus_client.WebSocketIBusClient') as mock_client:
            client = IBusClientFactory.create_client(ws_config)
            mock_client.assert_called_once()
        
        # Test type invalide
        invalid_config = IBusClientConfig(client_type="invalid")
        
        try:
            IBusClientFactory.create_client(invalid_config)
            print("❌ Factory devrait lever une exception pour un type invalide")
            return False
        except ValueError:
            print("✅ Factory lève correctement une exception pour un type invalide")
        
        print("✅ Factory OK")
        return True
    except Exception as e:
        print(f"❌ Erreur de la factory: {e}")
        return False

def test_utility_functions():
    """Test des fonctions utilitaires"""
    print("🔍 Test des fonctions utilitaires...")
    
    try:
        from src.utils.ibus_interface import (
            create_neutral_command,
            create_emergency_stop_command,
            create_test_command
        )
        
        # Test commande neutre
        neutral = create_neutral_command()
        assert neutral.is_neutral() is True
        
        # Test arrêt d'urgence
        emergency = create_emergency_stop_command()
        assert emergency.is_emergency_stop() is True
        
        # Test commande de test
        test = create_test_command(throttle=1500, roll=1200)
        assert test.throttle == 1500
        assert test.roll == 1200
        
        print("✅ Fonctions utilitaires OK")
        return True
    except Exception as e:
        print(f"❌ Erreur des fonctions utilitaires: {e}")
        return False

async def test_interface_inheritance():
    """Test de l'héritage de l'interface"""
    print("🔍 Test de l'héritage de l'interface...")
    
    try:
        from src.utils.ibus_interface import IBusClientInterface, IBusClientConfig
        from src.utils.ibus_client import IBusClient
        from src.utils.websocket_ibus_client import WebSocketIBusClient
        
        # Test que les clients héritent de l'interface
        rest_config = IBusClientConfig(client_type="rest")
        rest_client = IBusClient(rest_config.server_url, rest_config.timeout)
        
        assert isinstance(rest_client, IBusClientInterface)
        
        ws_config = IBusClientConfig(client_type="websocket")
        ws_client = WebSocketIBusClient(
            server_url=ws_config.server_url,
            timeout=ws_config.timeout
        )
        
        assert isinstance(ws_client, IBusClientInterface)
        
        # Test des méthodes communes
        assert hasattr(rest_client, 'connect')
        assert hasattr(rest_client, 'disconnect')
        assert hasattr(rest_client, 'send_command')
        assert hasattr(rest_client, 'reset_command')
        assert hasattr(rest_client, 'emergency_stop')
        
        assert hasattr(ws_client, 'connect')
        assert hasattr(ws_client, 'disconnect')
        assert hasattr(ws_client, 'send_command')
        assert hasattr(ws_client, 'reset_command')
        assert hasattr(ws_client, 'emergency_stop')
        
        print("✅ Héritage de l'interface OK")
        return True
    except Exception as e:
        print(f"❌ Erreur de l'héritage: {e}")
        return False

async def test_orchestrator_integration():
    """Test de l'intégration avec l'orchestrateur"""
    print("🔍 Test de l'intégration avec l'orchestrateur...")
    
    try:
        from src.core.orchestrator import DroneOrchestrator
        
        # Test création orchestrateur avec client REST
        orchestrator_rest = DroneOrchestrator(ibus_client_type="rest")
        assert orchestrator_rest.ibus_client is not None
        assert hasattr(orchestrator_rest.ibus_client, 'send_command')
        
        # Test création orchestrateur avec client WebSocket
        orchestrator_ws = DroneOrchestrator(ibus_client_type="websocket")
        assert orchestrator_ws.ibus_client is not None
        assert hasattr(orchestrator_ws.ibus_client, 'send_command')
        
        print("✅ Intégration avec l'orchestrateur OK")
        return True
    except Exception as e:
        print(f"❌ Erreur de l'intégration: {e}")
        return False

async def main():
    """Fonction principale de test"""
    print("🚁 Test rapide de l'Interface Commune iBus")
    print("=" * 50)
    
    tests = [
        test_imports,
        test_models,
        test_factory,
        test_utility_functions,
        test_interface_inheritance,
        test_orchestrator_integration
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if asyncio.iscoroutinefunction(test):
                result = await test()
            else:
                result = test()
            
            if result:
                passed += 1
        except Exception as e:
            print(f"❌ Erreur inattendue dans {test.__name__}: {e}")
    
    print("\n" + "=" * 50)
    print(f"📊 Résultats: {passed}/{total} tests réussis")
    
    if passed == total:
        print("🎉 Tous les tests sont passés !")
        print("✅ L'interface commune iBus est prête à être utilisée")
        print("\n💡 Utilisation:")
        print("   • Client REST: ibus_client_type='rest'")
        print("   • Client WebSocket: ibus_client_type='websocket'")
        print("   • L'orchestrateur choisit automatiquement le bon client")
        print("   • Le code reste identique quel que soit le client")
        return True
    else:
        print("❌ Certains tests ont échoué")
        print("🔧 Vérifiez les erreurs ci-dessus")
        return False

if __name__ == "__main__":
    try:
        success = asyncio.run(main())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n🛑 Test interrompu par l'utilisateur")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Erreur inattendue: {e}")
        sys.exit(1)
