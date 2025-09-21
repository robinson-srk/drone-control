"""
Tests pour l'interface commune iBus.

Ces tests vérifient que l'interface commune fonctionne correctement
avec les deux implémentations (REST et WebSocket).
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Dict, Any

# Imports pour les tests
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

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


class TestIBusChannelValues:
    """Tests pour IBusChannelValues"""
    
    def test_default_values(self):
        """Test les valeurs par défaut"""
        values = IBusChannelValues()
        
        assert values.throttle == 1000
        assert values.roll == 1000
        assert values.pitch == 1000
        assert values.yaw == 1000
        assert values.aux1 == 1000
        assert values.aux10 == 1000
    
    def test_custom_values(self):
        """Test avec des valeurs personnalisées"""
        values = IBusChannelValues(
            throttle=1500,
            roll=1200,
            pitch=1300,
            yaw=1100
        )
        
        assert values.throttle == 1500
        assert values.roll == 1200
        assert values.pitch == 1300
        assert values.yaw == 1100
    
    def test_from_dict(self):
        """Test la création depuis un dictionnaire"""
        data = {
            'throttle': 1500,
            'roll': 1200,
            'pitch': 1300,
            'yaw': 1100,
            'aux1': 1000
        }
        
        values = IBusChannelValues.from_dict(data)
        
        assert values.throttle == 1500
        assert values.roll == 1200
        assert values.pitch == 1300
        assert values.yaw == 1100
        assert values.aux1 == 1000
    
    def test_to_dict(self):
        """Test la conversion en dictionnaire"""
        values = IBusChannelValues(throttle=1500, roll=1200)
        data = values.to_dict()
        
        assert data['throttle'] == 1500
        assert data['roll'] == 1200
        assert data['pitch'] == 1000  # Valeur par défaut
        assert data['yaw'] == 1000    # Valeur par défaut
    
    def test_is_neutral(self):
        """Test la détection de position neutre"""
        neutral = IBusChannelValues()
        assert neutral.is_neutral() is True
        
        not_neutral = IBusChannelValues(throttle=1500)
        assert not_neutral.is_neutral() is False
    
    def test_is_emergency_stop(self):
        """Test la détection d'arrêt d'urgence"""
        emergency = IBusChannelValues(throttle=0)
        assert emergency.is_emergency_stop() is True
        
        normal = IBusChannelValues(throttle=1000)
        assert normal.is_emergency_stop() is False
    
    def test_reset_to_neutral(self):
        """Test la réinitialisation à neutre"""
        values = IBusChannelValues(throttle=1500, roll=1200)
        reset_values = values.reset_to_neutral()
        
        assert reset_values.is_neutral() is True
        assert reset_values.throttle == 1000
        assert reset_values.roll == 1000
    
    def test_validation(self):
        """Test la validation des valeurs"""
        # Valeurs valides
        valid_values = IBusChannelValues(throttle=1500, roll=0, pitch=2000)
        assert valid_values.throttle == 1500
        assert valid_values.roll == 0
        assert valid_values.pitch == 2000
        
        # Valeurs invalides (doivent lever une exception)
        with pytest.raises(ValueError):
            IBusChannelValues(throttle=2500)  # > 2000
        
        with pytest.raises(ValueError):
            IBusChannelValues(roll=-100)  # < 0


class TestIBusServerStatus:
    """Tests pour IBusServerStatus"""
    
    def test_default_values(self):
        """Test les valeurs par défaut"""
        status = IBusServerStatus(
            is_running=True,
            ibus_active=True,
            uptime=100.0,
            total_commands_sent=50
        )
        
        assert status.is_running is True
        assert status.ibus_active is True
        assert status.uptime == 100.0
        assert status.total_commands_sent == 50
        assert status.last_command_time is None
        assert status.timestamp is not None
    
    def test_is_recent_command(self):
        """Test la détection de commande récente"""
        import time
        
        # Commande récente
        recent_status = IBusServerStatus(
            is_running=True,
            ibus_active=True,
            last_command_time=time.time() - 2.0,  # 2 secondes ago
            uptime=100.0,
            total_commands_sent=50
        )
        assert recent_status.is_recent_command(max_age_seconds=5.0) is True
        
        # Commande ancienne
        old_status = IBusServerStatus(
            is_running=True,
            ibus_active=True,
            last_command_time=time.time() - 10.0,  # 10 secondes ago
            uptime=100.0,
            total_commands_sent=50
        )
        assert old_status.is_recent_command(max_age_seconds=5.0) is False
        
        # Pas de commande
        no_command_status = IBusServerStatus(
            is_running=True,
            ibus_active=True,
            last_command_time=None,
            uptime=100.0,
            total_commands_sent=50
        )
        assert no_command_status.is_recent_command() is False


class TestIBusClientConfig:
    """Tests pour IBusClientConfig"""
    
    def test_default_values(self):
        """Test les valeurs par défaut"""
        config = IBusClientConfig()
        
        assert config.server_url == "http://localhost:5000"
        assert config.timeout == 5.0
        assert config.reconnect is True
        assert config.max_reconnect_attempts == 5
        assert config.reconnect_delay == 1.0
        assert config.client_type == "rest"
    
    def test_custom_values(self):
        """Test avec des valeurs personnalisées"""
        config = IBusClientConfig(
            server_url="http://localhost:5010",
            timeout=10.0,
            reconnect=False,
            max_reconnect_attempts=10,
            reconnect_delay=2.0,
            client_type="websocket"
        )
        
        assert config.server_url == "http://localhost:5010"
        assert config.timeout == 10.0
        assert config.reconnect is False
        assert config.max_reconnect_attempts == 10
        assert config.reconnect_delay == 2.0
        assert config.client_type == "websocket"
    
    def test_validation(self):
        """Test la validation des valeurs"""
        # Valeurs valides
        valid_config = IBusClientConfig(timeout=1.0, max_reconnect_attempts=1)
        assert valid_config.timeout == 1.0
        assert valid_config.max_reconnect_attempts == 1
        
        # Valeurs invalides (doivent lever une exception)
        with pytest.raises(ValueError):
            IBusClientConfig(timeout=0.05)  # < 0.1
        
        with pytest.raises(ValueError):
            IBusClientConfig(max_reconnect_attempts=0)  # < 1


class TestIBusClientFactory:
    """Tests pour IBusClientFactory"""
    
    def test_create_rest_client(self):
        """Test la création d'un client REST"""
        config = IBusClientConfig(client_type="rest")
        
        with patch('src.utils.ibus_client.IBusClient') as mock_client:
            client = IBusClientFactory.create_client(config)
            
            mock_client.assert_called_once_with(
                base_url=config.server_url,
                timeout=config.timeout
            )
    
    def test_create_websocket_client(self):
        """Test la création d'un client WebSocket"""
        config = IBusClientConfig(client_type="websocket")
        
        with patch('src.utils.websocket_ibus_client.WebSocketIBusClient') as mock_client:
            client = IBusClientFactory.create_client(config)
            
            mock_client.assert_called_once_with(
                server_url=config.server_url,
                timeout=config.timeout,
                reconnect=config.reconnect,
                max_reconnect_attempts=config.max_reconnect_attempts,
                reconnect_delay=config.reconnect_delay
            )
    
    def test_invalid_client_type(self):
        """Test avec un type de client invalide"""
        config = IBusClientConfig(client_type="invalid")
        
        with pytest.raises(ValueError, match="Type de client non supporté"):
            IBusClientFactory.create_client(config)


class TestUtilityFunctions:
    """Tests pour les fonctions utilitaires"""
    
    def test_create_neutral_command(self):
        """Test la création d'une commande neutre"""
        command = create_neutral_command()
        
        assert command.is_neutral() is True
        assert command.throttle == 1000
        assert command.roll == 1000
    
    def test_create_emergency_stop_command(self):
        """Test la création d'une commande d'arrêt d'urgence"""
        command = create_emergency_stop_command()
        
        assert command.is_emergency_stop() is True
        assert command.throttle == 0
        assert command.roll == 1000  # Autres canaux neutres
    
    def test_create_test_command(self):
        """Test la création d'une commande de test"""
        command = create_test_command(throttle=1500, roll=1200)
        
        assert command.throttle == 1500
        assert command.roll == 1200
        assert command.pitch == 1300  # Valeur par défaut
        assert command.yaw == 1100    # Valeur par défaut


class MockIBusClient(IBusClientInterface):
    """Client iBus mock pour les tests"""
    
    def __init__(self, config: IBusClientConfig):
        super().__init__(config)
        self._connected = False
        self._last_command = None
        self._server_status = None
    
    async def connect(self) -> bool:
        self._connected = True
        self._update_connection_status(True)
        return True
    
    async def disconnect(self) -> None:
        self._connected = False
        self._update_connection_status(False)
    
    async def send_command(self, command: IBusChannelValues) -> bool:
        self._last_command = command
        self._update_command_sent()
        return True
    
    async def get_server_status(self) -> IBusServerStatus:
        return self._server_status or IBusServerStatus(
            is_running=True,
            ibus_active=True,
            uptime=100.0,
            total_commands_sent=0
        )
    
    async def get_current_command(self) -> IBusChannelValues:
        return self._last_command or IBusChannelValues()
    
    async def reset_command(self) -> bool:
        self._last_command = IBusChannelValues()
        self._update_command_sent()
        return True
    
    async def emergency_stop(self) -> bool:
        self._last_command = IBusChannelValues(throttle=0)
        self._update_command_sent()
        return True


class TestIBusClientInterface:
    """Tests pour l'interface IBusClientInterface"""
    
    @pytest.fixture
    def config(self):
        """Configuration de test"""
        return IBusClientConfig(
            server_url="http://localhost:5000",
            timeout=5.0,
            client_type="rest"
        )
    
    @pytest.fixture
    def client(self, config):
        """Client mock pour les tests"""
        return MockIBusClient(config)
    
    def test_initialization(self, client, config):
        """Test l'initialisation"""
        assert client.config == config
        assert client.is_connected is False
        assert client.connection_time is None
        assert client.last_command_time is None
        assert client.total_commands_sent == 0
    
    @pytest.mark.asyncio
    async def test_connect_disconnect(self, client):
        """Test la connexion et déconnexion"""
        # Connexion
        result = await client.connect()
        assert result is True
        assert client.is_connected is True
        assert client.connection_time is not None
        
        # Déconnexion
        await client.disconnect()
        assert client.is_connected is False
        assert client.connection_time is None
    
    @pytest.mark.asyncio
    async def test_send_command(self, client):
        """Test l'envoi de commande"""
        await client.connect()
        
        command = IBusChannelValues(throttle=1500, roll=1200)
        result = await client.send_command(command)
        
        assert result is True
        assert client.total_commands_sent == 1
        assert client.last_command_time is not None
    
    @pytest.mark.asyncio
    async def test_send_throttle(self, client):
        """Test l'envoi de throttle"""
        await client.connect()
        
        result = await client.send_throttle(1500)
        
        assert result is True
        assert client._last_command.throttle == 1500
        assert client._last_command.roll == 1000  # Valeur par défaut
    
    @pytest.mark.asyncio
    async def test_send_roll_pitch_yaw(self, client):
        """Test l'envoi de roll/pitch/yaw"""
        await client.connect()
        
        result = await client.send_roll_pitch_yaw(1200, 1300, 1100)
        
        assert result is True
        assert client._last_command.roll == 1200
        assert client._last_command.pitch == 1300
        assert client._last_command.yaw == 1100
        assert client._last_command.throttle == 1000  # Valeur par défaut
    
    @pytest.mark.asyncio
    async def test_reset_command(self, client):
        """Test la réinitialisation"""
        await client.connect()
        
        # Envoyer une commande d'abord
        await client.send_command(IBusChannelValues(throttle=1500))
        
        # Reset
        result = await client.reset_command()
        
        assert result is True
        assert client._last_command.is_neutral() is True
    
    @pytest.mark.asyncio
    async def test_emergency_stop(self, client):
        """Test l'arrêt d'urgence"""
        await client.connect()
        
        result = await client.emergency_stop()
        
        assert result is True
        assert client._last_command.is_emergency_stop() is True
    
    @pytest.mark.asyncio
    async def test_get_server_status(self, client):
        """Test la récupération du statut"""
        await client.connect()
        
        status = await client.get_server_status()
        
        assert status is not None
        assert status.is_running is True
        assert status.ibus_active is True
    
    @pytest.mark.asyncio
    async def test_get_current_command(self, client):
        """Test la récupération de la commande actuelle"""
        await client.connect()
        
        # Pas de commande envoyée
        command = await client.get_current_command()
        assert command.is_neutral() is True
        
        # Envoyer une commande
        await client.send_command(IBusChannelValues(throttle=1500))
        
        # Récupérer la commande
        command = await client.get_current_command()
        assert command.throttle == 1500
    
    @pytest.mark.asyncio
    async def test_event_callbacks(self, client):
        """Test les callbacks d'événements"""
        callback_called = False
        callback_data = None
        
        def test_callback(data):
            nonlocal callback_called, callback_data
            callback_called = True
            callback_data = data
        
        # Enregistrer le callback
        client.on_event('test_event', test_callback)
        
        # Déclencher le callback
        await client._trigger_callback('test_event', {'test': 'value'})
        
        assert callback_called is True
        assert callback_data == {'test': 'value'}
    
    @pytest.mark.asyncio
    async def test_async_callback(self, client):
        """Test les callbacks asynchrones"""
        callback_called = False
        
        async def async_callback(data):
            nonlocal callback_called
            await asyncio.sleep(0.01)
            callback_called = True
        
        # Enregistrer le callback
        client.on_event('test_event', async_callback)
        
        # Déclencher le callback
        await client._trigger_callback('test_event', {'test': 'value'})
        
        assert callback_called is True
    
    def test_validate_channel_value(self, client):
        """Test la validation des valeurs de canal"""
        # Valeurs valides
        assert client.validate_channel_value(1000) is True
        assert client.validate_channel_value(0) is True
        assert client.validate_channel_value(2000) is True
        
        # Valeurs invalides
        with pytest.raises(ValueError):
            client.validate_channel_value(-1)
        
        with pytest.raises(ValueError):
            client.validate_channel_value(2001)
        
        with pytest.raises(ValueError):
            client.validate_channel_value("invalid")
    
    def test_validate_command(self, client):
        """Test la validation des commandes"""
        # Commande valide
        valid_command = IBusChannelValues(throttle=1500)
        assert client.validate_command(valid_command) is True
        
        # Commande invalide
        with pytest.raises(ValueError):
            client.validate_command("invalid")
    
    @pytest.mark.asyncio
    async def test_context_manager(self, client):
        """Test le context manager"""
        async with client as c:
            assert c is client
            assert client.is_connected is True
        
        assert client.is_connected is False


class TestIntegration:
    """Tests d'intégration"""
    
    @pytest.mark.asyncio
    async def test_full_workflow(self):
        """Test un workflow complet"""
        config = IBusClientConfig(client_type="rest")
        client = MockIBusClient(config)
        
        # Workflow complet
        async with client:
            # Vérifier la connexion
            assert client.is_connected is True
            
            # Envoyer une commande
            command = IBusChannelValues(throttle=1500, roll=1200)
            result = await client.send_command(command)
            assert result is True
            
            # Vérifier le statut
            status = await client.get_server_status()
            assert status is not None
            
            # Vérifier la commande actuelle
            current = await client.get_current_command()
            assert current.throttle == 1500
            
            # Reset
            result = await client.reset_command()
            assert result is True
            
            # Vérifier le reset
            current = await client.get_current_command()
            assert current.is_neutral() is True
            
            # Arrêt d'urgence
            result = await client.emergency_stop()
            assert result is True
            
            # Vérifier l'arrêt d'urgence
            current = await client.get_current_command()
            assert current.is_emergency_stop() is True
        
        # Vérifier la déconnexion
        assert client.is_connected is False


if __name__ == "__main__":
    # Exécuter les tests
    pytest.main([__file__, "-v"])
