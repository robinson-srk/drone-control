#!/usr/bin/env python3
"""
Script principal pour créer des vidéos de suivi de waypoints
Permet de choisir entre différentes options
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

import argparse
from video_waypoint_demo import WaypointVideoDemo
from video_quick_demo import create_quick_video


def main():
    """Fonction principale avec options"""
    parser = argparse.ArgumentParser(description='Générateur de vidéos de suivi de waypoints pour drone FPV')
    
    parser.add_argument('--mode', choices=['quick', 'full', 'custom'], default='quick',
                       help='Mode de génération (quick: analyse rapide, full: vidéo complète, custom: personnalisé)')
    parser.add_argument('--fps', type=int, default=10,
                       help='Images par seconde (défaut: 10)')
    parser.add_argument('--duration', type=int, default=12,
                       help='Durée en secondes (défaut: 12)')
    parser.add_argument('--output', type=str, default='waypoint_demo.gif',
                       help='Nom du fichier de sortie (défaut: waypoint_demo.gif)')
    
    args = parser.parse_args()
    
    print("🚁 GÉNÉRATEUR DE VIDÉOS - SUIVI DE WAYPOINTS")
    print("=" * 50)
    print(f"Mode sélectionné: {args.mode}")
    
    if args.mode == 'quick':
        print("\n📊 Mode analyse rapide (image statique)...")
        results = create_quick_video()
        
        print("\n✅ Résultats:")
        print(f"   📈 Performance: Erreur moyenne {results['mean_error']:.2f}m")
        if results['mean_error'] < 5.0:
            print("   🎯 Performance: BONNE")
        elif results['mean_error'] < 15.0:
            print("   ⚠️ Performance: MOYENNE")
        else:
            print("   ❌ Performance: MAUVAISE")
            
    elif args.mode == 'full':
        print(f"\n🎬 Mode vidéo complète ({args.fps} FPS, {args.duration}s)...")
        demo = WaypointVideoDemo(drone_mass=1.0, dt=0.01)
        demo.create_video(filename=args.output, fps=args.fps, duration=args.duration)
        
    elif args.mode == 'custom':
        print(f"\n🎨 Mode personnalisé ({args.fps} FPS, {args.duration}s)...")
        demo = WaypointVideoDemo(drone_mass=1.0, dt=0.01)
        demo.create_video(filename=args.output, fps=args.fps, duration=args.duration)
    
    print("\n🎉 Terminé !")


def interactive_mode():
    """Mode interactif pour les utilisateurs"""
    print("🚁 GÉNÉRATEUR DE VIDÉOS - SUIVI DE WAYPOINTS")
    print("=" * 50)
    print("Choisissez une option:")
    print("1. 📊 Analyse rapide (image statique, ~5 secondes)")
    print("2. 🎬 Vidéo courte (GIF, ~2 minutes)")
    print("3. 🎥 Vidéo complète (GIF, ~5 minutes)")
    print("4. 🎨 Vidéo personnalisée")
    print("0. Quitter")
    
    try:
        choice = input("\nVotre choix (0-4): ").strip()
        
        if choice == "0":
            print("👋 Au revoir !")
            return
            
        elif choice == "1":
            print("\n📊 Analyse rapide en cours...")
            results = create_quick_video()
            print(f"\n✅ Erreur moyenne: {results['mean_error']:.2f}m")
            
        elif choice == "2":
            print("\n🎬 Création d'une vidéo courte...")
            demo = WaypointVideoDemo(drone_mass=1.0, dt=0.01)
            demo.create_video(filename='waypoint_short.gif', fps=8, duration=8)
            
        elif choice == "3":
            print("\n🎥 Création d'une vidéo complète...")
            demo = WaypointVideoDemo(drone_mass=1.0, dt=0.01)
            demo.create_video(filename='waypoint_full.gif', fps=10, duration=15)
            
        elif choice == "4":
            fps = int(input("FPS (recommandé: 8-12): ") or "10")
            duration = int(input("Durée en secondes (recommandé: 8-15): ") or "12")
            filename = input("Nom du fichier (avec .gif): ") or "waypoint_custom.gif"
            
            print(f"\n🎨 Création personnalisée ({fps} FPS, {duration}s)...")
            demo = WaypointVideoDemo(drone_mass=1.0, dt=0.01)
            demo.create_video(filename=filename, fps=fps, duration=duration)
            
        else:
            print("❌ Choix invalide")
            
    except KeyboardInterrupt:
        print("\n👋 Interrupted !")
    except Exception as e:
        print(f"❌ Erreur: {e}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        # Mode ligne de commande
        main()
    else:
        # Mode interactif
        interactive_mode()
