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


@requires_t265
@pytest.mark.asyncio
async def test_t265_get_state_returns_valid_state():
    from src.core.t265.t265_interface import T265Async

    t265 = T265Async()
    try:
        # 1) get_state doit initialiser et retourner un état sous 10s
        state = await asyncio.wait_for(t265.get_state(), timeout=10.0)

        # 2) Champs de position/velocity doivent être des floats
        assert isinstance(state.translation.x, float)
        assert isinstance(state.translation.y, float)
        assert isinstance(state.translation.z, float)
        assert isinstance(state.velocity.x, float)
        assert isinstance(state.velocity.y, float)
        assert isinstance(state.velocity.z, float)

        # 3) Appel répété doit être rapide (< 1s) et retourner un objet cohérent
        t_start = time.time()
        state2 = await asyncio.wait_for(t265.get_state(), timeout=1.0)
        assert (time.time() - t_start) < 1.0
        assert isinstance(state2.translation.x, float)

        # 4) Appel utilitaire euler_rpy disponible
        r, p, y = state2.euler_rpy()
        assert isinstance(r, float) and isinstance(p, float) and isinstance(y, float)
    finally:
        await t265.stop()


@requires_t265
@pytest.mark.asyncio
async def test_t265_stop_is_idempotent():
    from src.core.t265.t265_interface import T265Async

    t265 = T265Async()
    # Démarre par une lecture
    _ = await asyncio.wait_for(t265.get_state(), timeout=10.0)

    # stop doit s'exécuter sans lever d'exception, même s'il est appelé deux fois
    await t265.stop()
    await t265.stop()


