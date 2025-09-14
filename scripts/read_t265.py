#!/usr/bin/env python3
import argparse
import time

try:
    import pyrealsense2 as rs
except ImportError:
    raise SystemExit("pyrealsense2 n'est pas installé. Faites: pip install pyrealsense2")


def run(duration_s: float, print_rate_hz: float) -> None:
    ctx = rs.context()
    devices = ctx.query_devices()
    if len(devices) == 0:
        raise SystemExit("Aucune caméra détectée. Branche une T265 et réessaie.")

    t265_present = any(d.get_info(rs.camera_info.product_line) == 'T200' for d in devices)
    if not t265_present:
        print("Attention: aucune T265 détectée (product_line != T200). Le flux pose peut échouer.")

    pipeline = rs.pipeline()
    config = rs.config()
    config.enable_stream(rs.stream.pose)

    print("Démarrage du pipeline...")
    profile = pipeline.start(config)

    try:
        dev = profile.get_device()
        name = dev.get_info(rs.camera_info.name)
        serial = dev.get_info(rs.camera_info.serial_number)
        product_line = dev.get_info(rs.camera_info.product_line)
        print(f"Device: {name} | S/N: {serial} | Ligne de produit: {product_line}")

        start_time = time.time()
        last_print = 0.0
        print_interval = 1.0 / max(1e-3, print_rate_hz)

        frames_ok = 0
        while (time.time() - start_time) < duration_s:
            frames = pipeline.wait_for_frames()
            pose_frame = frames.get_pose_frame()
            if not pose_frame:
                continue
            data = pose_frame.get_pose_data()
            now = time.time()
            if (now - last_print) >= print_interval:
                t = data.translation
                r = data.rotation
                v = data.velocity
                tc = data.tracker_confidence
                mc = data.mapper_confidence
                print(
                    f"Pose | T[m]=({t.x:+.3f},{t.y:+.3f},{t.z:+.3f}) "
                    f"V[m/s]=({v.x:+.3f},{v.y:+.3f},{v.z:+.3f}) "
                    f"Conf(trk,map)=({tc},{mc}) "
                    f"Quat=({r.w:+.3f},{r.x:+.3f},{r.y:+.3f},{r.z:+.3f})"
                )
                last_print = now
                frames_ok += 1

        if frames_ok == 0:
            raise SystemExit("Aucune frame de pose reçue pendant la durée spécifiée.")

        print(f"OK: {frames_ok} frames de pose reçues en {duration_s:.1f}s.")
    finally:
        print("Arrêt du pipeline.")
        pipeline.stop()


def main() -> None:
    parser = argparse.ArgumentParser(description="Lecture de la pose T265 (pyrealsense2)")
    parser.add_argument("--duration", type=float, default=6.0, help="Durée d'exécution en secondes (défaut: 6)")
    parser.add_argument("--print-rate", type=float, default=10.0, help="Fréquence d'impression en Hz (défaut: 10)")
    args = parser.parse_args()

    run(duration_s=args.duration, print_rate_hz=args.print_rate)


if __name__ == "__main__":
    main()


