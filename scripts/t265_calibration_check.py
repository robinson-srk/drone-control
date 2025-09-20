#!/usr/bin/env python3
"""
Petit script de vérification de la calibration T265.

Usage:
  - Placez la caméra immobile.
  - Lancez le script: venv_py39\Scripts\python.exe scripts/t265_calibration_check.py
  - Le script calibre sur la pose initiale (origine + orientation identité).
  - Soulevez la caméra (~10 cm): la coordonnée z calibrée doit AUGMENTER.
  - Déplacez la caméra selon x/y: vérifiez les signes et la cohérence.
  - Ctrl+C pour arrêter proprement.
"""

import asyncio
import signal
import sys
import math
from pathlib import Path

# S'assurer que la racine du projet est dans sys.path pour importer `src/...`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.core.t265.t265_interface import T265Async, rpy_from_R_rel_project


async def main() -> None:
    t265 = T265Async()
    stopping = False

    def _handle_sigint(*_):
        nonlocal stopping
        stopping = True

    try:
        # Gestion Ctrl+C
        try:
            signal.signal(signal.SIGINT, _handle_sigint)
        except Exception:
            # Environnements où signal peut ne pas être disponible
            pass

        print("\n=== Vérification calibration T265 ===")
        print("Placer la caméra immobile, calibration en cours sur la pose initiale...")

        # Assure le démarrage
        _ = await t265.get_state()

        # Calibrer sur la pose actuelle
        await t265.calibrate()
        print("Calibration OK. La pose actuelle correspond à (0, 0, 0) en position calibrée.")
        print("Soulevez la caméra (≈10 cm): z calibré doit AUGMENTER.")
        print("Déplacez la caméra selon x/y: vérifiez les signes et l'orientation.")
        print("Appuyez sur Ctrl+C pour arrêter.\n")

        # Boucle d'affichage
        while not stopping:
            s = await t265.get_calibrated_state()
            # Conversion quaternion -> RPY (degrés) - méthode propre avec helper
            qx, qy, qz, qw = s.rotation.x, s.rotation.y, s.rotation.z, s.rotation.w
            
            # Reconstruire la matrice de rotation depuis le quaternion
            def quat_to_R(qx, qy, qz, qw):
                xx, yy, zz = qx*qx, qy*qy, qz*qz
                xy, xz, yz = qx*qy, qx*qz, qy*qz
                wx, wy, wz = qw*qx, qw*qy, qw*qz
                return [
                    [1 - 2*(yy+zz),   2*(xy - wz),   2*(xz + wy)],
                    [  2*(xy + wz), 1 - 2*(xx+zz),   2*(yz - wx)],
                    [  2*(xz - wy),   2*(yz + wx), 1 - 2*(xx+yy)],
                ]
            
            R = quat_to_R(qx, qy, qz, qw)   # ATTENTION: s.rotation EST DEJA une rotation RELATIVE
            # Si tu observes "roll/pitch inversés", passe swap_pitch_roll=True une bonne fois pour toutes.
            roll, pitch, yaw = rpy_from_R_rel_project(R, swap_pitch_roll=True, pitch_forward_negative=True)
            print(
                f"pos_cal [m]  x={s.translation.x:+.3f}  y={s.translation.y:+.3f}  z={s.translation.z:+.3f}  |  RPY [deg]  r={roll:+6.1f}  p={pitch:+6.1f}  y={yaw:+6.1f}",
                end="\r",
                flush=True,
            )
            await asyncio.sleep(0.1)

    finally:
        print("\nArrêt en cours...")
        await t265.stop()
        print("Fini.")


if __name__ == "__main__":
    asyncio.run(main())


