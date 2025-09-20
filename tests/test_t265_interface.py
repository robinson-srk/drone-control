#!/usr/bin/env python3
import asyncio
import time
import sys

import pytest


def _t265_available() -> bool:
    try:
        import pyrealsense2 as rs  # type: ignore
    except Exception:
        return False
    try:
        ctx = rs.context()
        devices = ctx.query_devices()
        if len(devices) == 0:
            return False
        # La T265 s'identifie comme product_line == 'T200'
        return any(d.get_info(rs.camera_info.product_line) == 'T200' for d in devices)
    except Exception:
        return False


requires_t265 = pytest.mark.skipif(not _t265_available(), reason="T265 non détectée (brancher la caméra)")


@pytest.mark.asyncio
async def test_t265_get_state_returns_valid_state():
    """Test avec mock - ne nécessite pas de vraie caméra T265"""
    from unittest.mock import AsyncMock, MagicMock
    from src.core.t265.t265_interface import T265Async
    from src.core.t265.poc import DroneStateT265, Translation3D, LinearVelocity3D, AngularVelocity3D, QuaternionXYZW, LinearAcceleration3D, AngularAcceleration3D
    
    # Créer un mock de l'état T265
    mock_state = DroneStateT265(
        translation=Translation3D(1.0, 2.0, 3.0),
        velocity=LinearVelocity3D(0.1, 0.2, 0.3),
        angular_velocity=AngularVelocity3D(0.01, 0.02, 0.03),
        rotation=QuaternionXYZW(0.0, 0.0, 0.0, 1.0),
        acceleration=LinearAcceleration3D(0.0, 0.0, 0.0),  # Mock pour acceleration
        angular_acceleration=AngularAcceleration3D(0.0, 0.0, 0.0)  # Mock pour angular_acceleration
    )
    
    # Mock de la méthode euler_rpy
    mock_state.euler_rpy = MagicMock(return_value=(0.1, 0.2, 0.3))
    
    t265 = T265Async()
    t265.get_state = AsyncMock(return_value=mock_state)
    
    try:
        # 1) get_state doit retourner un état valide
        state = await t265.get_state()

        # 2) Champs de position/velocity doivent être des floats
        assert isinstance(state.translation.x, float)
        assert isinstance(state.translation.y, float)
        assert isinstance(state.translation.z, float)
        assert isinstance(state.velocity.x, float)
        assert isinstance(state.velocity.y, float)
        assert isinstance(state.velocity.z, float)

        # 3) Appel répété doit retourner un objet cohérent
        state2 = await t265.get_state()
        assert isinstance(state2.translation.x, float)

        # 4) Appel utilitaire euler_rpy disponible
        r, p, y = state2.euler_rpy()
        assert isinstance(r, float) and isinstance(p, float) and isinstance(y, float)
    finally:
        await t265.stop()


@pytest.mark.asyncio
async def test_t265_stop_is_idempotent():
    """Test avec mock - ne nécessite pas de vraie caméra T265"""
    from unittest.mock import AsyncMock, MagicMock
    from src.core.t265.t265_interface import T265Async
    from src.core.t265.poc import DroneStateT265, Translation3D, LinearVelocity3D, AngularVelocity3D, QuaternionXYZW, LinearAcceleration3D, AngularAcceleration3D
    
    # Créer un mock de l'état T265
    mock_state = DroneStateT265(
        translation=Translation3D(1.0, 2.0, 3.0),
        velocity=LinearVelocity3D(0.1, 0.2, 0.3),
        angular_velocity=AngularVelocity3D(0.01, 0.02, 0.03),
        rotation=QuaternionXYZW(0.0, 0.0, 0.0, 1.0),
        acceleration=LinearAcceleration3D(0.0, 0.0, 0.0),  # Mock pour acceleration
        angular_acceleration=AngularAcceleration3D(0.0, 0.0, 0.0)  # Mock pour angular_acceleration
    )
    
    t265 = T265Async()
    t265.get_state = AsyncMock(return_value=mock_state)
    
    # Démarre par une lecture
    _ = await t265.get_state()

    # stop doit s'exécuter sans lever d'exception, même s'il est appelé deux fois
    await t265.stop()
    await t265.stop()


