#!/usr/bin/env python3
"""
Check calibration T265 + conventions projet.
- Calibre au démarrage (pose actuelle => origine + orientation identité).
- Affiche pos et RPY en continu.
- Vérifie en live les signes attendus des deltas (avant/gauche/haut ; roll/pitch/yaw).
  => Quand tu pousses l'avant : x doit ↑  (OK sinon !)
  => Quand tu vas à gauche   : y doit ↑
  => Quand tu montes         : z doit ↑
  => Pencher à droite        : roll doit ↑
  => Nez vers l'avant        : pitch doit ↓
  => Tourner à gauche (CCW)  : yaw doit ↑
"""

import asyncio
import signal
import sys
import math
from pathlib import Path
from dataclasses import dataclass
from typing import Tuple

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.core.t265.t265_interface import T265Async, rpy_from_R_rel_project
 
# Seuils pour considérer un delta "significatif"
POS_DELTA_MIN = 0.01      # 1 cm
ANG_DELTA_MIN_DEG = 0.5   # 0.5°
PRINT_EVERY = 5           # réduire le spam: imprime 1 ligne sur N

def quat_to_R(qx, qy, qz, qw):
    xx, yy, zz = qx*qx, qy*qy, qz*qz
    xy, xz, yz = qx*qy, qx*qz, qy*qz
    wx, wy, wz = qw*qx, qw*qy, qw*qz
    return [
        [1 - 2*(yy+zz),   2*(xy - wz),   2*(xz + wy)],
        [  2*(xy + wz), 1 - 2*(xx+zz),   2*(yz - wx)],
        [  2*(xz - wy),   2*(yz + wx), 1 - 2*(xx+yy)],
    ]

@dataclass
class Telemetry:
    x: float; y: float; z: float
    roll: float; pitch: float; yaw: float

def extract_telemetry(s) -> Telemetry:
    qx, qy, qz, qw = s.rotation.x, s.rotation.y, s.rotation.z, s.rotation.w
    R = quat_to_R(qx, qy, qz, qw)  # s.rotation est DEJA une rotation RELATIVE (calibrée)
    r, p, y = rpy_from_R_rel_project(R)
    return Telemetry(
        x=s.translation.x, y=s.translation.y, z=s.translation.z,
        roll=r, pitch=p, yaw=y
    )

def sign_ok(delta: float, should_be_pos: bool) -> str:
    if abs(delta) < POS_DELTA_MIN:
        return "·"  # trop petit / neutre
    return "OK" if (delta > 0) == should_be_pos else "!"

def sign_ok_deg(delta_deg: float, should_be_pos: bool) -> str:
    if abs(delta_deg) < ANG_DELTA_MIN_DEG:
        return "·"
    return "OK" if (delta_deg > 0) == should_be_pos else "!"

async def main() -> None:
    t265 = T265Async()
    stopping = False

    def _handle_sigint(*_):
        nonlocal stopping
        stopping = True

    try:
        try:
            signal.signal(signal.SIGINT, _handle_sigint)
        except Exception:
            pass

        print("\n=== Vérification calibration T265 ===")
        print("1) Place la caméra immobile, calibration en cours...")
        _ = await t265.get_state()
        await t265.calibrate()
        print("   → OK. Pose courante = (0,0,0), orientation identité en repère PROJET.\n")
        print("2) Tests en live :")
        print("   - Avancer  : x doit ↑")
        print("   - Gauche   : y doit ↑")
        print("   - Monter   : z doit ↑")
        print("   - Roll→droite : roll ↑")
        print("   - Pitch vers l'avant : pitch ↓")
        print("   - Yaw à gauche (CCW) : yaw ↑")
        print("Ctrl+C pour quitter.\n")

        # Init pour deltas
        prev = extract_telemetry(await t265.get_calibrated_state())

        k = 0
        while not stopping:
            s = await t265.get_calibrated_state()
            cur = extract_telemetry(s)

            # Deltas
            dx = cur.x - prev.x
            dy = cur.y - prev.y
            dz = cur.z - prev.z
            dr = cur.roll - prev.roll
            dp = cur.pitch - prev.pitch
            dyaw = cur.yaw - prev.yaw

            # Checks de signe (OK/!/·)
            chk_x   = sign_ok(dx, True)      # avancer → x ↑
            chk_y   = sign_ok(dy, True)      # gauche  → y ↑
            chk_z   = sign_ok(dz, True)      # monter  → z ↑
            chk_roll = sign_ok_deg(dr, True) # pencher à droite → roll ↑
            chk_pitch= sign_ok_deg(dp, False)# nez vers l'avant → pitch ↓
            chk_yaw  = sign_ok_deg(dyaw, True)# tourner à gauche → yaw ↑

            if k % PRINT_EVERY == 0:
                print(
                    f"pos [m] x={cur.x:+.3f} y={cur.y:+.3f} z={cur.z:+.3f}  "
                    f"RPY [deg] r={cur.roll:+6.1f} p={cur.pitch:+6.1f} y={cur.yaw:+6.1f}  "
                    f"| Δpos [m] dx={dx:+.3f}({chk_x}) dy={dy:+.3f}({chk_y}) dz={dz:+.3f}({chk_z})  "
                    f"ΔRPY [deg] dr={dr:+5.2f}({chk_roll}) dp={dp:+5.2f}({chk_pitch}) dy={dyaw:+5.2f}({chk_yaw})",
                    end="\r", flush=True
                )
            k += 1
            prev = cur
            await asyncio.sleep(0.05)

    finally:
        print("\n\nArrêt en cours...")
        await t265.stop()
        print("Fini.")

if __name__ == "__main__":
    asyncio.run(main())
