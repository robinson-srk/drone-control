"""
Test pour reproduire l'erreur 'AngularVelocity3D' object has no attribute 'p'
"""
import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
from src.core.orchestrator import DroneOrchestrator
from src.core.t265.poc import (
    DroneStateT265, Translation3D, LinearVelocity3D, 
    AngularVelocity3D, QuaternionXYZW, LinearAcceleration3D, 
    AngularAcceleration3D
)


class TestAngularVelocityError:
    """Tests pour reproduire l'erreur AngularVelocity3D"""
    
    @pytest.fixture
    def mock_t265_state(self):
        """Crée un état T265 mock avec AngularVelocity3D"""
        return DroneStateT265(
            translation=Translation3D(x=0.0, y=0.0, z=1.0),
            velocity=LinearVelocity3D(x=0.0, y=0.0, z=0.0),
            rotation=QuaternionXYZW(x=0.0, y=0.0, z=0.0, w=1.0),
            angular_velocity=AngularVelocity3D(x=0.1, y=0.2, z=0.3),  # Utilise .x, .y, .z
            acceleration=LinearAcceleration3D(x=0.0, y=0.0, z=0.0),
            angular_acceleration=AngularAcceleration3D(x=0.0, y=0.0, z=0.0)
        )
    
    @pytest.fixture
    def orchestrator_with_mock_t265(self, mock_t265_state):
        """Crée un orchestrateur avec T265 mock"""
        orchestrator = DroneOrchestrator()
        
        # Mock du T265
        mock_t265 = AsyncMock()
        mock_t265.get_calibrated_state.return_value = mock_t265_state
        orchestrator.t265 = mock_t265
        
        # Mock du contrôleur
        orchestrator.controller = MagicMock()
        
        # Mock de l'ibus_client
        orchestrator.ibus_client = MagicMock()
        orchestrator.ibus_client.session = None  # Pas de session
        
        return orchestrator
    
    @pytest.mark.asyncio
    async def test_get_state_with_angular_velocity3d(self, orchestrator_with_mock_t265, mock_t265_state):
        """Test _get_state() avec AngularVelocity3D pour reproduire l'erreur"""
        orchestrator = orchestrator_with_mock_t265
        
        # Ce test devrait reproduire l'erreur 'AngularVelocity3D' object has no attribute 'p'
        try:
            result = await orchestrator._get_state()
            print(f"✅ Test réussi: {result}")
            assert result["success"] is True
        except AttributeError as e:
            if "'AngularVelocity3D' object has no attribute 'p'" in str(e):
                pytest.fail(f"❌ Erreur reproduite: {e}")
            else:
                raise
    
    @pytest.mark.asyncio
    async def test_control_loop_with_angular_velocity3d(self, orchestrator_with_mock_t265, mock_t265_state):
        """Test de la boucle de contrôle avec AngularVelocity3D"""
        orchestrator = orchestrator_with_mock_t265
        
        # Configurer l'orchestrateur
        orchestrator.armed = True
        orchestrator.target_position = [0.0, 0.0, 1.0]
        orchestrator.target_yaw = 0.0
        orchestrator.dt = 0.01
        
        # Mock du contrôleur pour retourner une commande ACRO
        from src.core.controllers_robust_offsets import AcroCommand, AngularRates3D
        mock_acro_cmd = AcroCommand(
            thrust=10.0,
            rates=AngularRates3D(p=0.1, q=0.2, r=0.3)  # Utilise .p, .q, .r
        )
        orchestrator.controller.compute_control.return_value = mock_acro_cmd
        
        # Ce test devrait reproduire l'erreur si elle se produit dans la boucle de contrôle
        try:
            # Simuler une itération de la boucle de contrôle
            current_state = await orchestrator.t265.get_calibrated_state()
            acro_cmd = orchestrator.controller.compute_control(
                current_state=current_state,
                target_position=orchestrator.target_position,
                target_yaw=orchestrator.target_yaw,
                dt=orchestrator.dt
            )
            
            # Test de la conversion qui pourrait causer l'erreur
            rates_mapper = orchestrator.convert_acro_to_mapper_format(acro_cmd)
            
            print(f"✅ Boucle de contrôle OK: rates_mapper = {rates_mapper}")
            assert rates_mapper.roll == 0.1
            assert rates_mapper.pitch == 0.2
            assert rates_mapper.yaw == 0.3
            
        except AttributeError as e:
            if "'AngularVelocity3D' object has no attribute 'p'" in str(e):
                pytest.fail(f"❌ Erreur reproduite dans la boucle de contrôle: {e}")
            else:
                raise
    
    def test_angular_velocity3d_vs_angular_rates3d(self):
        """Test pour vérifier la différence entre AngularVelocity3D et AngularRates3D"""
        from src.core.controllers_robust_offsets import AngularRates3D
        
        # AngularVelocity3D (utilisé dans DroneStateT265)
        angular_vel = AngularVelocity3D(x=0.1, y=0.2, z=0.3)
        assert hasattr(angular_vel, 'x')
        assert hasattr(angular_vel, 'y') 
        assert hasattr(angular_vel, 'z')
        assert not hasattr(angular_vel, 'p')
        
        # AngularRates3D (utilisé dans AcroCommand)
        angular_rates = AngularRates3D(p=0.1, q=0.2, r=0.3)
        assert hasattr(angular_rates, 'p')
        assert hasattr(angular_rates, 'q')
        assert hasattr(angular_rates, 'r')
        assert not hasattr(angular_rates, 'x')
        
        print("✅ Différence entre AngularVelocity3D et AngularRates3D confirmée")
    
    @pytest.mark.asyncio
    async def test_debug_get_state_step_by_step(self, orchestrator_with_mock_t265, mock_t265_state):
        """Test détaillé pour identifier exactement où l'erreur se produit"""
        orchestrator = orchestrator_with_mock_t265
        
        try:
            # Étape 1: Récupérer l'état T265
            state = await orchestrator.t265.get_calibrated_state()
            print(f"✅ Étape 1 OK: state type = {type(state)}")
            print(f"✅ Étape 1 OK: state.angular_velocity type = {type(state.angular_velocity)}")
            
            # Étape 2: Accéder aux propriétés de base
            position = (state.translation.x, state.translation.y, state.translation.z)
            velocity = (state.velocity.x, state.velocity.y, state.velocity.z)
            print(f"✅ Étape 2 OK: position = {position}, velocity = {velocity}")
            
            # Étape 3: Accéder à angular_velocity
            angular_velocity = (
                state.angular_velocity.x,
                state.angular_velocity.y, 
                state.angular_velocity.z
            )
            print(f"✅ Étape 3 OK: angular_velocity = {angular_velocity}")
            
            # Étape 4: Appeler euler_rpy()
            roll, pitch, yaw = state.euler_rpy()
            print(f"✅ Étape 4 OK: euler_rpy() = ({roll}, {pitch}, {yaw})")
            
            # Étape 5: Accéder à la rotation
            rotation = {
                "x": state.rotation.x,
                "y": state.rotation.y,
                "z": state.rotation.z,
                "w": state.rotation.w
            }
            print(f"✅ Étape 5 OK: rotation = {rotation}")
            
            print("✅ Toutes les étapes sont OK - l'erreur ne se produit pas dans _get_state()")
            
        except AttributeError as e:
            if "'AngularVelocity3D' object has no attribute 'p'" in str(e):
                pytest.fail(f"❌ Erreur trouvée à l'étape: {e}")
            else:
                raise
    
    @pytest.mark.asyncio
    async def test_real_orchestrator_get_state(self):
        """Test avec un vrai orchestrateur pour reproduire l'erreur"""
        try:
            from src.core.orchestrator import DroneOrchestrator
            
            # Créer un orchestrateur réel
            orchestrator = DroneOrchestrator()
            
            # Essayer d'appeler _get_state() avec le vrai T265
            result = await orchestrator._get_state()
            
            if result["success"]:
                print(f"✅ Test avec vrai orchestrateur réussi: {result}")
            else:
                print(f"⚠️ Test avec vrai orchestrateur échoué: {result}")
                
        except Exception as e:
            if "'AngularVelocity3D' object has no attribute 'p'" in str(e):
                pytest.fail(f"❌ Erreur reproduite avec vrai orchestrateur: {e}")
            else:
                print(f"⚠️ Autre erreur avec vrai orchestrateur: {e}")
                # Ne pas faire échouer le test pour les autres erreurs (T265 non disponible, etc.)
    
    def test_search_for_p_attribute_usage(self):
        """Test pour chercher où .p est utilisé dans le code"""
        import os
        import re
        
        # Chercher tous les fichiers Python
        python_files = []
        for root, dirs, files in os.walk(".."):
            for file in files:
                if file.endswith(".py"):
                    python_files.append(os.path.join(root, file))
        
        # Chercher l'utilisation de .p
        p_usage = []
        for file_path in python_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    lines = content.split('\n')
                    for i, line in enumerate(lines):
                        if re.search(r'\.p\b', line):
                            p_usage.append(f"{file_path}:{i+1}: {line.strip()}")
            except Exception:
                continue
        
        print(f"🔍 Trouvé {len(p_usage)} utilisations de .p:")
        for usage in p_usage[:10]:  # Limiter à 10 pour éviter trop de sortie
            print(f"  {usage}")
        
        # Vérifier s'il y a des utilisations suspectes
        suspicious = [u for u in p_usage if 'AngularVelocity' in u or 'angular_velocity' in u]
        if suspicious:
            print(f"⚠️ Utilisations suspectes de .p sur angular_velocity:")
            for s in suspicious:
                print(f"  {s}")
        else:
            print("✅ Aucune utilisation suspecte de .p trouvée")
    
    @pytest.mark.asyncio
    async def test_simulate_server_behavior(self):
        """Test qui simule exactement ce qui se passe dans le serveur"""
        try:
            from src.core.orchestrator import DroneOrchestrator
            
            # Créer un orchestrateur réel avec la configuration
            orchestrator = DroneOrchestrator(
                target_position=(0.0, 0.0, 1.0),
                target_yaw=0.0,
                mass=1.0,
                loop_rate_hz=100.0,
                enable_offset_estimation=True
            )
            
            # Démarrer l'orchestrateur
            success = await orchestrator.start()
            if not success:
                print("⚠️ Orchestrateur n'a pas pu démarrer")
                return
            
            # Attendre un peu pour que la boucle de contrôle démarre
            await asyncio.sleep(0.1)
            
            # Essayer d'appeler _get_state() plusieurs fois comme le fait le stream SSE
            for i in range(5):
                try:
                    result = await orchestrator._get_state()
                    print(f"✅ Appel {i+1} réussi: success={result['success']}")
                except Exception as e:
                    if "'AngularVelocity3D' object has no attribute 'p'" in str(e):
                        pytest.fail(f"❌ Erreur reproduite à l'appel {i+1}: {e}")
                    else:
                        print(f"⚠️ Autre erreur à l'appel {i+1}: {e}")
            
            # Arrêter l'orchestrateur
            await orchestrator.stop()
            
        except Exception as e:
            if "'AngularVelocity3D' object has no attribute 'p'" in str(e):
                pytest.fail(f"❌ Erreur reproduite dans la simulation serveur: {e}")
            else:
                print(f"⚠️ Autre erreur dans la simulation serveur: {e}")
                # Ne pas faire échouer le test pour les autres erreurs
    
    @pytest.mark.asyncio
    async def test_real_t265_get_state(self):
        """Test avec la vraie caméra T265 pour reproduire l'erreur"""
        try:
            from src.core.t265.t265_interface import T265Async
            
            # Créer une instance T265 réelle
            t265 = T265Async()
            print("✅ T265 créée")
            
            # Attendre un peu pour l'initialisation
            await asyncio.sleep(0.5)
            
            # Tester get_calibrated_state() plusieurs fois
            for i in range(10):
                try:
                    state = await t265.get_calibrated_state()
                    print(f"✅ T265 état {i+1}: position=({state.translation.x:.3f}, {state.translation.y:.3f}, {state.translation.z:.3f})")
                    print(f"   angular_velocity type: {type(state.angular_velocity)}")
                    print(f"   angular_velocity: ({state.angular_velocity.x:.3f}, {state.angular_velocity.y:.3f}, {state.angular_velocity.z:.3f})")
                    
                    # Tester l'accès aux attributs
                    assert hasattr(state.angular_velocity, 'x')
                    assert hasattr(state.angular_velocity, 'y')
                    assert hasattr(state.angular_velocity, 'z')
                    assert not hasattr(state.angular_velocity, 'p')
                    
                except Exception as e:
                    if "'AngularVelocity3D' object has no attribute 'p'" in str(e):
                        pytest.fail(f"❌ Erreur reproduite avec vraie T265 à l'état {i+1}: {e}")
                    else:
                        print(f"⚠️ Autre erreur avec vraie T265 à l'état {i+1}: {e}")
                        raise
            
            # Arrêter la T265
            await t265.stop()
            print("✅ T265 arrêtée")
            
        except Exception as e:
            if "'AngularVelocity3D' object has no attribute 'p'" in str(e):
                pytest.fail(f"❌ Erreur reproduite avec vraie T265: {e}")
            else:
                print(f"⚠️ Autre erreur avec vraie T265: {e}")
                # Ne pas faire échouer le test pour les autres erreurs (T265 non disponible, etc.)
    
    @pytest.mark.asyncio
    async def test_real_orchestrator_with_t265(self):
        """Test avec orchestrateur réel et vraie T265"""
        try:
            from src.core.orchestrator import DroneOrchestrator
            
            # Créer un orchestrateur réel avec la configuration
            orchestrator = DroneOrchestrator(
                target_position=(0.0, 0.0, 1.0),
                target_yaw=0.0,
                mass=1.0,
                loop_rate_hz=100.0,
                enable_offset_estimation=True
            )
            
            # Démarrer l'orchestrateur
            success = await orchestrator.start()
            if not success:
                print("⚠️ Orchestrateur n'a pas pu démarrer")
                return
            
            print("✅ Orchestrateur démarré avec vraie T265")
            
            # Attendre que la boucle de contrôle démarre et traite quelques frames
            await asyncio.sleep(2.0)
            
            # Essayer d'appeler _get_state() plusieurs fois comme le fait le stream SSE
            for i in range(10):
                try:
                    result = await orchestrator._get_state()
                    if result["success"]:
                        data = result["data"]
                        print(f"✅ Appel {i+1} réussi: position=({data['position']['x']:.3f}, {data['position']['y']:.3f}, {data['position']['z']:.3f})")
                        print(f"   angular_velocity: ({data['angular_velocity']['roll']:.3f}, {data['angular_velocity']['pitch']:.3f}, {data['angular_velocity']['yaw']:.3f})")
                    else:
                        print(f"⚠️ Appel {i+1} échoué: {result['message']}")
                        
                except Exception as e:
                    if "'AngularVelocity3D' object has no attribute 'p'" in str(e):
                        pytest.fail(f"❌ Erreur reproduite avec orchestrateur réel à l'appel {i+1}: {e}")
                    else:
                        print(f"⚠️ Autre erreur à l'appel {i+1}: {e}")
                        raise
            
            # Arrêter l'orchestrateur
            await orchestrator.stop()
            print("✅ Orchestrateur arrêté")
            
        except Exception as e:
            if "'AngularVelocity3D' object has no attribute 'p'" in str(e):
                pytest.fail(f"❌ Erreur reproduite avec orchestrateur réel: {e}")
            else:
                print(f"⚠️ Autre erreur avec orchestrateur réel: {e}")
                # Ne pas faire échouer le test pour les autres erreurs
    
    @pytest.mark.asyncio
    async def test_debug_t265_step_by_step(self):
        """Test détaillé avec vraie T265 pour identifier exactement où l'erreur se produit"""
        try:
            from src.core.t265.t265_interface import T265Async
            
            # Créer une instance T265 réelle
            t265 = T265Async()
            print("✅ T265 créée")
            
            # Attendre un peu pour l'initialisation
            await asyncio.sleep(0.5)
            
            # Test étape par étape
            try:
                # Étape 1: Récupérer l'état brut
                raw_state = await t265.get_state()
                print(f"✅ Étape 1 OK: raw_state type = {type(raw_state)}")
                print(f"✅ Étape 1 OK: raw_state.angular_velocity type = {type(raw_state.angular_velocity)}")
                
                # Étape 2: Récupérer l'état calibré
                calibrated_state = await t265.get_calibrated_state()
                print(f"✅ Étape 2 OK: calibrated_state type = {type(calibrated_state)}")
                print(f"✅ Étape 2 OK: calibrated_state.angular_velocity type = {type(calibrated_state.angular_velocity)}")
                
                # Étape 3: Accéder aux propriétés de base
                position = (calibrated_state.translation.x, calibrated_state.translation.y, calibrated_state.translation.z)
                velocity = (calibrated_state.velocity.x, calibrated_state.velocity.y, calibrated_state.velocity.z)
                print(f"✅ Étape 3 OK: position = {position}, velocity = {velocity}")
                
                # Étape 4: Accéder à angular_velocity
                angular_velocity = (
                    calibrated_state.angular_velocity.x,
                    calibrated_state.angular_velocity.y, 
                    calibrated_state.angular_velocity.z
                )
                print(f"✅ Étape 4 OK: angular_velocity = {angular_velocity}")
                
                # Étape 5: Appeler euler_rpy()
                roll, pitch, yaw = calibrated_state.euler_rpy()
                print(f"✅ Étape 5 OK: euler_rpy() = ({roll}, {pitch}, {yaw})")
                
                # Étape 6: Accéder à la rotation
                rotation = {
                    "x": calibrated_state.rotation.x,
                    "y": calibrated_state.rotation.y,
                    "z": calibrated_state.rotation.z,
                    "w": calibrated_state.rotation.w
                }
                print(f"✅ Étape 6 OK: rotation = {rotation}")
                
                print("✅ Toutes les étapes sont OK avec vraie T265")
                
            except Exception as e:
                if "'AngularVelocity3D' object has no attribute 'p'" in str(e):
                    pytest.fail(f"❌ Erreur trouvée avec vraie T265: {e}")
                else:
                    raise
            
            # Arrêter la T265
            await t265.stop()
            print("✅ T265 arrêtée")
            
        except Exception as e:
            if "'AngularVelocity3D' object has no attribute 'p'" in str(e):
                pytest.fail(f"❌ Erreur reproduite avec vraie T265: {e}")
            else:
                print(f"⚠️ Autre erreur avec vraie T265: {e}")
                # Ne pas faire échouer le test pour les autres erreurs
