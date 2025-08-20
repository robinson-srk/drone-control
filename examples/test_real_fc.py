#!/usr/bin/env python3
"""
Test simple avec un vrai Flight Controller
Connecte l'interface Betaflight à un FC réel et teste les channels
"""

import sys
import os
import time
import signal

# Ajouter le chemin vers src
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from src.interfaces.betaflight_interface import BetaflightInterface


def signal_handler(sig, frame):
    """Gestionnaire pour Ctrl+C"""
    print("\n\n⏹️ Arrêt demandé par l'utilisateur")
    print("🔒 Envoi des commandes de sécurité...")
    if 'interface' in globals() and interface:
        safety_commands = {
            'roll': 0.0,
            'pitch': 0.0,
            'yaw': 0.0,
            'throttle': 0.0,
            'arm': False
        }
        interface.send_commands(safety_commands)
        interface.disconnect()
    print("👋 Test terminé")
    sys.exit(0)


def test_real_fc():
    """Test avec un vrai FC"""
    print("🚁 TEST AVEC VRAI FLIGHT CONTROLLER")
    print("=" * 50)
    print("⚠️  ATTENTION: Ce script se connecte à un vrai FC")
    print("   Assurez-vous que votre drone est en sécurité")
    print("   Utilisez Ctrl+C pour arrêter et désarmer")
    print()
    
    # Configuration
    port = input("🔌 Port série (ex: COM3, COM4): ").strip()
    if not port:
        print("❌ Port requis")
        return
    
    # Créer l'interface
    try:
        interface = BetaflightInterface(
            serial_port=port,
            baud_rate=115200,
            sbus_frequency=66.0,
            timeout=1.0
        )
        print(f"✅ Interface créée sur {port}")
        
    except Exception as e:
        print(f"❌ Erreur création interface: {e}")
        return
    
    # Connexion
    print("🔌 Tentative de connexion...")
    if not interface.connect():
        print("❌ Échec de la connexion")
        return
    
    print("✅ Connecté au FC !")
    
    # Afficher le statut
    status = interface.get_status()
    print(f"📡 Statut: {status}")
    
    # Test simple des channels
    print("\n🧪 TEST DES CHANNELS:")
    print("-" * 30)
    
    test_commands = [
        ("Roll neutre", {'roll': 0.0}),
        ("Roll +15°", {'roll': 0.262}),
        ("Roll -15°", {'roll': -0.262}),
        ("Pitch neutre", {'pitch': 0.0}),
        ("Pitch +10°", {'pitch': 0.175}),
        ("Throttle 0%", {'throttle': 0.0}),
        ("Throttle 25%", {'throttle': 0.25}),
        ("Throttle 50%", {'throttle': 0.5}),
        ("Yaw neutre", {'yaw': 0.0}),
        ("Arm désarmé", {'arm': False}),
        ("Arm armé", {'arm': True}),
        ("Position neutre", {
            'roll': 0.0,
            'pitch': 0.0,
            'yaw': 0.0,
            'throttle': 0.0,
            'arm': False
        })
    ]
    
    for description, commands in test_commands:
        print(f"\n🧪 {description}")
        print(f"   Commandes: {commands}")
        
        # Envoyer les commandes
        success = interface.send_commands(commands)
        if success:
            print("   ✅ Envoyé")
            
            # Afficher les valeurs SBUS
            sbus_values = interface.get_sbus_values()
            print(f"   📊 SBUS: {sbus_values}")
        else:
            print("   ❌ Échec envoi")
        
        # Attendre un peu
        time.sleep(0.5)
    
    print("\n🎉 Test des channels terminé !")
    print("🔒 Envoi des commandes de sécurité...")
    
    # Commandes de sécurité
    safety_commands = {
        'roll': 0.0,
        'pitch': 0.0,
        'yaw': 0.0,
        'throttle': 0.0,
        'arm': False
    }
    interface.send_commands(safety_commands)
    
    # Déconnexion
    interface.disconnect()
    print("✅ Déconnecté")


if __name__ == "__main__":
    # Gestionnaire de signal pour Ctrl+C
    signal.signal(signal.SIGINT, signal_handler)
    
    try:
        test_real_fc()
    except KeyboardInterrupt:
        print("\n⏹️ Interruption utilisateur")
    except Exception as e:
        print(f"\n💥 Erreur: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n👋 Fin du test")
