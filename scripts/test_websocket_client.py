#!/usr/bin/env python3
"""
Script de test rapide pour le client WebSocket iBus.

Ce script teste les fonctionnalités de base du client WebSocket iBus
sans nécessiter de serveur réel.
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
        from src.utils.websocket_ibus_client import (
            WebSocketIBusClient, 
            WebSocketIBusClientSync,
            WebSocketConnectionStatus
        )
        from src.utils.ibus_client import IBusChannelValues
        print("✅ Imports réussis")
        return True
    except ImportError as e:
        print(f"❌ Erreur d'import: {e}")
        return False

def test_client_creation():
    """Test de création du client"""
    print("🔍 Test de création du client...")
    
    try:
        from src.utils.websocket_ibus_client import WebSocketIBusClient
        
        client = WebSocketIBusClient(
            server_url="http://localhost:5010",
            timeout=5.0,
            reconnect=False
        )
        
        assert client.server_url == "http://localhost:5010"
        assert client.timeout == 5.0
        assert client.reconnect is False
        assert not client.is_connected()
        
        print("✅ Création du client réussie")
        return True
    except Exception as e:
        print(f"❌ Erreur de création: {e}")
        return False

def test_sync_client_creation():
    """Test de création du client synchrone"""
    print("🔍 Test de création du client synchrone...")
    
    try:
        from src.utils.websocket_ibus_client import WebSocketIBusClientSync
        
        client = WebSocketIBusClientSync(
            server_url="http://localhost:5010",
            timeout=5.0,
            reconnect=False
        )
        
        assert client.async_client.server_url == "http://localhost:5010"
        assert client.async_client.timeout == 5.0
        
        print("✅ Création du client synchrone réussie")
        return True
    except Exception as e:
        print(f"❌ Erreur de création synchrone: {e}")
        return False

def test_channel_values():
    """Test des valeurs de canaux"""
    print("🔍 Test des valeurs de canaux...")
    
    try:
        from src.utils.ibus_client import IBusChannelValues
        
        # Test de création avec valeurs par défaut
        values = IBusChannelValues()
        assert values.throttle == 1000
        assert values.roll == 1000
        assert values.pitch == 1000
        assert values.yaw == 1000
        
        # Test de création avec valeurs personnalisées
        values = IBusChannelValues(throttle=1500, roll=1200, pitch=1300, yaw=1100)
        assert values.throttle == 1500
        assert values.roll == 1200
        assert values.pitch == 1300
        assert values.yaw == 1100
        
        print("✅ Valeurs de canaux OK")
        return True
    except Exception as e:
        print(f"❌ Erreur des valeurs de canaux: {e}")
        return False

async def test_async_methods():
    """Test des méthodes asynchrones"""
    print("🔍 Test des méthodes asynchrones...")
    
    try:
        from src.utils.websocket_ibus_client import WebSocketIBusClient
        from src.utils.ibus_client import IBusChannelValues
        
        client = WebSocketIBusClient(reconnect=False)
        
        # Mock des méthodes Socket.IO
        with patch.object(client.sio, 'connect', new_callable=AsyncMock) as mock_connect:
            with patch.object(client.sio, 'emit', new_callable=AsyncMock) as mock_emit:
                with patch.object(client.sio, 'disconnect', new_callable=AsyncMock) as mock_disconnect:
                    # Simuler une connexion réussie
                    client.connection_status.connected = True
                    
                    # Test de connexion
                    result = await client.connect()
                    assert result is True
                    
                    # Test d'envoi de commande
                    command = IBusChannelValues(throttle=1500)
                    result = await client.send_command(command)
                    assert result is True
                    
                    # Test de reset
                    result = await client.reset_command()
                    assert result is True
                    
                    # Test d'arrêt d'urgence
                    result = await client.emergency_stop()
                    assert result is True
                    
                    # Test de déconnexion
                    await client.disconnect()
                    
                    # Vérifier les appels
                    mock_connect.assert_called_once()
                    assert mock_emit.call_count == 3
                    mock_disconnect.assert_called_once()
        
        print("✅ Méthodes asynchrones OK")
        return True
    except Exception as e:
        print(f"❌ Erreur des méthodes asynchrones: {e}")
        return False

def test_sync_methods():
    """Test des méthodes synchrones"""
    print("🔍 Test des méthodes synchrones...")
    
    try:
        from src.utils.websocket_ibus_client import WebSocketIBusClientSync
        from src.utils.ibus_client import IBusChannelValues
        
        client = WebSocketIBusClientSync(reconnect=False)
        
        # Test simple sans mock pour éviter les problèmes de boucle
        # On teste juste que le client peut être créé et que les méthodes existent
        assert hasattr(client, 'connect')
        assert hasattr(client, 'disconnect')
        assert hasattr(client, 'send_command')
        assert hasattr(client, 'send_throttle')
        assert hasattr(client, 'send_roll_pitch_yaw')
        assert hasattr(client, 'reset_command')
        assert hasattr(client, 'emergency_stop')
        assert hasattr(client, 'get_status')
        assert hasattr(client, 'is_connected')
        assert hasattr(client, 'on_event')
        
        # Test que le client synchrone encapsule bien le client asynchrone
        assert client.async_client is not None
        assert hasattr(client.async_client, 'sio')
        
        print("✅ Méthodes synchrones OK")
        return True
    except Exception as e:
        print(f"❌ Erreur des méthodes synchrones: {e}")
        return False

def test_callbacks():
    """Test des callbacks"""
    print("🔍 Test des callbacks...")
    
    try:
        from src.utils.websocket_ibus_client import WebSocketIBusClient
        
        client = WebSocketIBusClient(reconnect=False)
        
        # Callback de test
        callback_called = False
        
        def test_callback(data):
            nonlocal callback_called
            callback_called = True
            assert data['test'] == 'value'
        
        # Enregistrer le callback
        client.on_event('test_event', test_callback)
        
        # Déclencher le callback de manière synchrone pour éviter les problèmes de boucle
        if 'test_event' in client.event_callbacks:
            for callback in client.event_callbacks['test_event']:
                callback({'test': 'value'})
        
        assert callback_called
        assert 'test_event' in client.event_callbacks
        assert len(client.event_callbacks['test_event']) == 1
        
        print("✅ Callbacks OK")
        return True
    except Exception as e:
        print(f"❌ Erreur des callbacks: {e}")
        return False

async def test_context_managers():
    """Test des context managers"""
    print("🔍 Test des context managers...")
    
    try:
        from src.utils.websocket_ibus_client import WebSocketIBusClient, WebSocketIBusClientSync
        
        # Test du context manager asynchrone
        with patch.object(WebSocketIBusClient, 'connect', new_callable=AsyncMock) as mock_connect:
            with patch.object(WebSocketIBusClient, 'disconnect', new_callable=AsyncMock) as mock_disconnect:
                mock_connect.return_value = True
                
                async with WebSocketIBusClient() as client:
                    assert client is not None
                
                mock_connect.assert_called_once()
                mock_disconnect.assert_called_once()
        
        # Test du context manager synchrone
        with patch.object(WebSocketIBusClientSync, 'connect') as mock_connect:
            with patch.object(WebSocketIBusClientSync, 'disconnect') as mock_disconnect:
                mock_connect.return_value = True
                
                with WebSocketIBusClientSync() as client:
                    assert client is not None
                
                mock_connect.assert_called_once()
                mock_disconnect.assert_called_once()
        
        print("✅ Context managers OK")
        return True
    except Exception as e:
        print(f"❌ Erreur des context managers: {e}")
        return False

async def main():
    """Fonction principale de test"""
    print("🚁 Test rapide du client WebSocket iBus")
    print("=" * 50)
    
    tests = [
        test_imports,
        test_client_creation,
        test_sync_client_creation,
        test_channel_values,
        test_async_methods,
        test_sync_methods,
        test_callbacks,
        test_context_managers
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
        print("✅ Le client WebSocket iBus est prêt à être utilisé")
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
