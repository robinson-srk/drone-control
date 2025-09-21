#!/usr/bin/env python3
"""
Tests pour l'orchestrateur de drone
Tests qui ne nécessitent pas le serveur iBus ni la caméra T265
"""

import pytest
import asyncio
import numpy as np
from unittest.mock import AsyncMock, MagicMock, patch

# Import des composants
from src.core.orchestrator import DroneOrchestrator
from src.core.controllers_robust_offsets import AcroCommand, AngularRates3D
from src.utils.ibus_mapper import IBusCommand, AngularRates3D as MapperAngularRates3D
from src.core.t265.poc import DroneStateT265, Translation3D, LinearVelocity3D, QuaternionXYZW, AngularVelocity3D


class MockDroneState:
    """État simulé du drone pour les tests"""
    def __init__(self, x=0.0, y=0.0, z=0.0, vx=0.0, vy=0.0, vz=0.0, roll=0.0, pitch=0.0, yaw=0.0):
        self.translation = Translation3D(x, y, z)
        self.velocity = LinearVelocity3D(vx, vy, vz)
        self.acceleration = LinearVelocity3D(0.0, 0.0, 0.0)
        self.angular_velocity = AngularVelocity3D(0.0, 0.0, 0.0)
        self.angular_acceleration = AngularVelocity3D(0.0, 0.0, 0.0)
        self.rotation = QuaternionXYZW(0.0, 0.0, 0.0, 1.0)
    
    def euler_rpy(self):
        return (0.0, 0.0, 0.0)  # roll, pitch, yaw


@pytest.fixture
def mock_t265():
    """Mock de l'interface T265"""
    mock = AsyncMock()
    mock.get_state.return_value = MockDroneState()
    mock.get_calibrated_state.return_value = MockDroneState()  # Ajout pour get_calibrated_state
    mock.stop = AsyncMock()
    return mock


@pytest.fixture
def mock_ibus_client():
    """Mock du client iBus"""
    mock = AsyncMock()
    # Interface IBusClientInterface
    mock.connect = AsyncMock(return_value=True)
    mock.disconnect = AsyncMock()
    mock.send_command = AsyncMock(return_value=True)
    mock.get_server_status = AsyncMock(return_value=True)
    mock.get_current_command = AsyncMock(return_value=None)
    mock.reset_command = AsyncMock(return_value=True)
    mock.emergency_stop = AsyncMock(return_value=True)
    
    # Propriétés
    mock.is_connected = True
    mock.connection_time = None
    mock.last_command_time = None
    mock.total_commands_sent = 0
    
    # Méthodes legacy (pour compatibilité)
    mock.start = AsyncMock()
    mock.close = AsyncMock()
    mock.is_server_healthy.return_value = True
    mock.set_throttle = AsyncMock()
    mock.set_roll = AsyncMock()
    mock.set_pitch = AsyncMock()
    mock.set_yaw = AsyncMock()
    mock.reset_to_neutral = AsyncMock()
    
    return mock


@pytest.fixture
def orchestrator(mock_t265, mock_ibus_client):
    """Orchestrateur avec composants mockés"""
    with patch('src.core.orchestrator.T265Async', return_value=mock_t265), \
         patch('src.core.orchestrator.IBusClientFactory.create_client', return_value=mock_ibus_client):
        
        orchestrator = DroneOrchestrator(
            target_position=(0.0, 0.0, 1.0),
            target_yaw=0.0,
            mass=1.0,
            loop_rate_hz=10.0,  # Fréquence réduite pour les tests
            enable_offset_estimation=True
        )
        
        # Remplacer les composants par les mocks
        orchestrator.t265 = mock_t265
        orchestrator.ibus_client = mock_ibus_client
        
        return orchestrator


class TestDroneOrchestrator:
    """Tests de la classe DroneOrchestrator"""
    
    def test_initialization(self, orchestrator):
        """Test de l'initialisation"""
        assert orchestrator.target_position[2] == 1.0  # Z = 1m
        assert orchestrator.target_yaw == 0.0
        assert orchestrator.mass == 1.0
        assert orchestrator.loop_rate_hz == 10.0
        assert orchestrator.dt == 0.1
        assert not orchestrator.armed
        assert not orchestrator.running
        assert orchestrator.loop_count == 0
    
    def test_set_target_position(self, orchestrator):
        """Test du changement de position cible"""
        orchestrator.set_target_position(1.0, 2.0, 3.0)
        assert orchestrator.target_position[0] == 1.0
        assert orchestrator.target_position[1] == 2.0
        assert orchestrator.target_position[2] == 3.0
    
    def test_set_target_yaw(self, orchestrator):
        """Test du changement de yaw cible"""
        orchestrator.set_target_yaw(np.pi/2)  # 90°
        assert orchestrator.target_yaw == np.pi/2
    
    @pytest.mark.asyncio
    async def test_arm_disarm(self, orchestrator):
        """Test de l'armement/désarmement"""
        assert not orchestrator.is_armed()
        
        await orchestrator.arm()
        assert orchestrator.is_armed()
        
        await orchestrator.disarm()
        assert not orchestrator.is_armed()
    
    def test_convert_acro_to_mapper_format(self, orchestrator):
        """Test de la conversion de format ACRO vers mapper"""
        acro_cmd = AcroCommand(
            thrust=10.0,
            rates=AngularRates3D(p=0.1, q=0.2, r=0.3)
        )
        
        result = orchestrator.convert_acro_to_mapper_format(acro_cmd)
        
        assert isinstance(result, MapperAngularRates3D)
        assert result.roll == 0.1
        assert result.pitch == 0.2
        assert result.yaw == 0.3
    
    @pytest.mark.asyncio
    async def test_start_stop(self, orchestrator):
        """Test du démarrage et arrêt"""
        # Démarrage
        success = await orchestrator.start()
        assert success
        assert orchestrator.running
        assert orchestrator.control_task is not None
        
        # Arrêt
        await orchestrator.stop()
        assert not orchestrator.running
        assert orchestrator.control_task is None
    
    @pytest.mark.asyncio
    async def test_emergency_stop(self, orchestrator):
        """Test de l'arrêt d'urgence"""
        await orchestrator.arm()
        assert orchestrator.is_armed()
        
        await orchestrator.emergency_stop()
        assert not orchestrator.is_armed()
        
        # Vérifier que emergency_stop a été appelé
        orchestrator.ibus_client.emergency_stop.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_send_ibus_command(self, orchestrator):
        """Test de l'envoi de commande iBus"""
        ibus_cmd = IBusCommand(
            throttle_us=1500,
            roll_us=1000,
            pitch_us=1100,
            yaw_us=1000
        )
        
        success = await orchestrator.send_ibus_command(ibus_cmd)
        assert success
        
        # Vérifier que la commande a été envoyée
        orchestrator.ibus_client.send_command.assert_called_once()
        call_args = orchestrator.ibus_client.send_command.call_args[0][0]
        assert call_args.throttle == 1500
        assert call_args.roll == 1000
        assert call_args.pitch == 1100
        assert call_args.yaw == 1000

    @pytest.mark.asyncio
    async def test_send_ibus_command_updates_last_command(self, orchestrator):
        """Test que send_ibus_command met à jour last_ibus_command"""
        ibus_cmd = IBusCommand(
            throttle_us=1600,
            roll_us=1200,
            pitch_us=1300,
            yaw_us=1100
        )
        
        success = await orchestrator.send_ibus_command(ibus_cmd)
        assert success
        
        # Vérifier que last_ibus_command a été mis à jour
        assert orchestrator.last_ibus_command["throttle"] == 1600
        assert orchestrator.last_ibus_command["roll"] == 1200
        assert orchestrator.last_ibus_command["pitch"] == 1300
        assert orchestrator.last_ibus_command["yaw"] == 1100
    
    @pytest.mark.asyncio
    async def test_context_manager(self, mock_t265, mock_ibus_client):
        """Test du context manager"""
        with patch('src.core.orchestrator.T265Async', return_value=mock_t265), \
             patch('src.core.orchestrator.IBusClientFactory.create_client', return_value=mock_ibus_client):
            
            async with DroneOrchestrator(loop_rate_hz=10.0) as orchestrator:
                assert orchestrator.running
                assert orchestrator.control_task is not None
            
            # Vérifier que stop a été appelé
            assert not orchestrator.running


class TestOrchestratorIntegration:
    """Tests d'intégration de l'orchestrateur"""
    
    @pytest.mark.asyncio
    async def test_control_loop_simulation(self, mock_t265, mock_ibus_client):
        """Test de simulation de la boucle de contrôle"""
        # Créer un état simulé qui change
        states = [
            MockDroneState(0.0, 0.0, 0.5),   # Position initiale
            MockDroneState(0.1, 0.0, 0.6),   # Légère dérive
            MockDroneState(0.0, 0.0, 0.9),   # Approche de la cible
        ]
        
        mock_t265.get_calibrated_state.side_effect = states
        
        with patch('src.core.orchestrator.T265Async', return_value=mock_t265), \
             patch('src.core.orchestrator.IBusClientFactory.create_client', return_value=mock_ibus_client):
            
            orchestrator = DroneOrchestrator(
                target_position=(0.0, 0.0, 1.0),
                loop_rate_hz=10.0
            )
            orchestrator.t265 = mock_t265
            orchestrator.ibus_client = mock_ibus_client
            
            # Démarrer
            await orchestrator.start()
            await orchestrator.arm()
            
            # Laisser tourner quelques boucles
            await asyncio.sleep(0.3)  # 3 boucles à 10Hz
            
            # Arrêter
            await orchestrator.stop()
            
            # Vérifications
            assert orchestrator.loop_count >= 2
            assert mock_t265.get_calibrated_state.call_count >= 2
            
            if orchestrator.loop_count > 0:
                # Vérifier que des commandes ont été envoyées (mode armé)
                assert mock_ibus_client.send_command.call_count > 0
    
    @pytest.mark.asyncio
    async def test_disarmed_mode(self, mock_t265, mock_ibus_client):
        """Test du mode désarmé"""
        with patch('src.core.orchestrator.T265Async', return_value=mock_t265), \
             patch('src.core.orchestrator.IBusClientFactory.create_client', return_value=mock_ibus_client):
            
            orchestrator = DroneOrchestrator(loop_rate_hz=10.0)
            orchestrator.t265 = mock_t265
            orchestrator.ibus_client = mock_ibus_client
            
            # Démarrer sans armer
            await orchestrator.start()
            
            # Laisser tourner quelques boucles
            await asyncio.sleep(0.3)
            
            # Arrêter
            await orchestrator.stop()
            
            # En mode désarmé, reset_command devrait être appelé
            assert mock_ibus_client.reset_command.call_count > 0

    @pytest.mark.asyncio
    async def test_calibrate_success(self, orchestrator):
        """Test de calibration réussie"""
        # Mock de la méthode calibrate du T265
        mock_calibration_result = {
            "calibration_data": {"accuracy": 0.95, "samples": 100},
            "accuracy": 0.95
        }
        orchestrator.t265.calibrate = AsyncMock(return_value=mock_calibration_result)
        
        # Exécuter la calibration
        result = await orchestrator.calibrate()
        
        # Vérifications
        assert result["success"] is True
        assert "Calibration T265 réussie" in result["message"]
        assert result["result"] == mock_calibration_result
        
        # Vérifier que la méthode calibrate du T265 a été appelée
        orchestrator.t265.calibrate.assert_called_once()

    @pytest.mark.asyncio
    async def test_calibrate_t265_not_initialized(self, orchestrator):
        """Test de calibration avec T265 non initialisé"""
        # Simuler T265 non initialisé
        orchestrator.t265 = None
        
        # Exécuter la calibration
        result = await orchestrator.calibrate()
        
        # Vérifications
        assert result["success"] is False
        assert "T265 non initialisé" in result["message"]
        assert "error" in result

    @pytest.mark.asyncio
    async def test_calibrate_t265_error(self, orchestrator):
        """Test de calibration avec erreur du T265"""
        # Mock d'une erreur de calibration
        orchestrator.t265.calibrate = AsyncMock(side_effect=Exception("Erreur de calibration"))
        
        # Exécuter la calibration
        result = await orchestrator.calibrate()
        
        # Vérifications
        assert result["success"] is False
        assert "Erreur lors de la calibration T265" in result["message"]
        assert "Erreur de calibration" in result["error"]

    @pytest.mark.asyncio
    async def test_calibrate_logs(self, orchestrator):
        """Test que la calibration génère des logs"""
        # Mock de la méthode calibrate du T265
        mock_calibration_result = {"accuracy": 0.95}
        orchestrator.t265.calibrate = AsyncMock(return_value=mock_calibration_result)
        
        # Compter les logs avant
        initial_log_count = len(orchestrator.logs)
        
        # Exécuter la calibration
        await orchestrator.calibrate()
        
        # Vérifier qu'au moins 2 logs ont été ajoutés (début + succès)
        assert len(orchestrator.logs) >= initial_log_count + 2
        
        # Vérifier le contenu des logs
        log_messages = [log["message"] for log in orchestrator.logs]
        assert any("Démarrage de la calibration T265" in msg for msg in log_messages)
        assert any("Calibration T265 réussie" in msg for msg in log_messages)

    @pytest.mark.asyncio
    async def test_get_state_success(self, orchestrator):
        """Test de récupération d'état réussie"""
        # Mock de l'état du T265
        mock_state = MockDroneState(x=1.0, y=2.0, z=3.0, vx=0.1, vy=0.2, vz=0.3)
        orchestrator.t265.get_calibrated_state = AsyncMock(return_value=mock_state)
        
        # Exécuter _get_state
        result = await orchestrator._get_state()
        
        # Vérifications
        assert result["success"] is True
        assert "État récupéré avec succès" in result["message"]
        assert result["data"] is not None
        
        data = result["data"]
        assert data["position"]["x"] == 1.0
        assert data["position"]["y"] == 2.0
        assert data["position"]["z"] == 3.0
        assert data["velocity"]["x"] == 0.1
        assert data["velocity"]["y"] == 0.2
        assert data["velocity"]["z"] == 0.3
        assert data["armed"] is False
        assert data["loop_count"] == 0
        assert "timestamp" in data

    @pytest.mark.asyncio
    async def test_get_state_t265_not_initialized(self, orchestrator):
        """Test de récupération d'état avec T265 non initialisé"""
        # Simuler T265 non initialisé
        orchestrator.t265 = None
        
        # Exécuter _get_state
        result = await orchestrator._get_state()
        
        # Vérifications
        assert result["success"] is True
        assert "État mock" in result["message"]
        assert result["data"] is not None

    @pytest.mark.asyncio
    async def test_get_state_t265_no_data(self, orchestrator):
        """Test de récupération d'état avec T265 sans données"""
        # Mock d'un état None
        orchestrator.t265.get_calibrated_state = AsyncMock(return_value=None)
        
        # Exécuter _get_state
        result = await orchestrator._get_state()
        
        # Vérifications
        assert result["success"] is False
        assert "État T265 non disponible" in result["message"]
        assert result["data"] is None

    @pytest.mark.asyncio
    async def test_get_state_error(self, orchestrator):
        """Test de récupération d'état avec erreur"""
        # Mock d'une erreur
        orchestrator.t265.get_calibrated_state = AsyncMock(side_effect=Exception("Erreur T265"))
        
        # Exécuter _get_state - l'erreur est capturée et retournée dans un dict
        result = await orchestrator._get_state()
        
        # Vérifications
        assert result["success"] is False
        assert "Erreur T265: Erreur T265" in result["message"]
        assert result["data"] is None

    @pytest.mark.asyncio
    async def test_get_state_orientation_conversion(self, orchestrator):
        """Test de conversion d'orientation quaternion -> Euler"""
        # Mock d'un état avec orientation spécifique
        mock_state = MockDroneState()
        # Simuler une rotation de 90° autour de l'axe Z (yaw)
        mock_state.rotation = QuaternionXYZW(0.0, 0.0, 0.707, 0.707)  # 90° yaw
        orchestrator.t265.get_calibrated_state = AsyncMock(return_value=mock_state)
        
        # Exécuter _get_state
        result = await orchestrator._get_state()
        
        # Vérifications
        assert result["success"] is True
        data = result["data"]
        assert "orientation" in data
        assert "roll" in data["orientation"]
        assert "pitch" in data["orientation"]
        assert "yaw" in data["orientation"]
        assert "quaternion" in data["orientation"]

    @pytest.mark.asyncio
    async def test_get_state_includes_ibus_commands(self, orchestrator):
        """Test que _get_state inclut les commandes iBus"""
        # Mock de l'état du T265
        mock_state = MockDroneState(x=1.0, y=2.0, z=3.0, vx=0.1, vy=0.2, vz=0.3)
        orchestrator.t265.get_calibrated_state = AsyncMock(return_value=mock_state)
        
        # Définir des commandes iBus de test
        orchestrator.last_ibus_command = {
            "throttle": 1544,
            "roll": 1499,
            "pitch": 1501,
            "yaw": 1500
        }
        
        # Exécuter _get_state
        result = await orchestrator._get_state()
        
        # Vérifications
        assert result["success"] is True
        assert result["data"] is not None
        
        data = result["data"]
        assert "ibus_commands" in data
        assert data["ibus_commands"]["throttle"] == 1544
        assert data["ibus_commands"]["roll"] == 1499
        assert data["ibus_commands"]["pitch"] == 1501
        assert data["ibus_commands"]["yaw"] == 1500


class TestOrchestratorPerformance:
    """Tests de performance de l'orchestrateur"""
    
    @pytest.mark.asyncio
    async def test_loop_timing(self, mock_t265, mock_ibus_client):
        """Test du timing de la boucle"""
        with patch('src.core.orchestrator.T265Async', return_value=mock_t265), \
             patch('src.core.orchestrator.IBusClientFactory.create_client', return_value=mock_ibus_client):
            
            orchestrator = DroneOrchestrator(loop_rate_hz=100.0)  # 100Hz
            orchestrator.t265 = mock_t265
            orchestrator.ibus_client = mock_ibus_client
            
            # Démarrer
            await orchestrator.start()
            
            # Mesurer le temps pour 10 boucles
            start_time = asyncio.get_event_loop().time()
            await asyncio.sleep(0.1)  # 10 boucles à 100Hz
            end_time = asyncio.get_event_loop().time()
            
            # Arrêter
            await orchestrator.stop()
            
            # Vérifications
            elapsed = end_time - start_time
            expected_loops = 10
            actual_loops = orchestrator.loop_count
            
            # Tolérance de ±8 boucles pour les variations de timing (réaliste avec mocks et overhead)
            assert abs(actual_loops - expected_loops) <= 8
            
            # Fréquence approximative
            if elapsed > 0:
                frequency = actual_loops / elapsed
                assert 50 <= frequency <= 120  # Tolérance plus large pour les tests avec mocks


if __name__ == "__main__":
    # Exécution des tests
    pytest.main([__file__, "-v"])
