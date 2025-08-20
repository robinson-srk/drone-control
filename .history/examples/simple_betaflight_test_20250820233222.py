#!/usr/bin/env python3
"""
Test simple de l'interface Betaflight
Vérifie rapidement que l'interface fonctionne
"""

import sys
import os
import time

# Ajouter le chemin vers src
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from src.interfaces.betaflight_interface import BetaflightInterface


def simple_test():
    """Test simple de l'interface"""
    print("🧪 TEST SIMPLE BETAFLIGHT")
    print("=" * 40)
    
    # Créer l'interface
    interface = BetaflightInterface(
        serial_port="COM3",  # Sera simulé
        baud_rate=115200,
        sbus_frequency=66.0
    )
    
    print("✅ Interface créée")
    
    # Test 1: Valeurs par défaut
    print("\n📊 Valeurs par défaut:")
    sbus_values = interface.get_sbus_values()
    for channel, value in sbus_values.items():
        print(f"   {channel}: {value}")
    
    # Test 2: Roll positif
    print("\n🧪 Test roll +15°:")
    commands = {'roll': 0.262}  # 15° en radians
    success = interface.send_commands(commands)
    print(f"   Envoi: {'✅' if success else '❌'}")
    
    sbus_values = interface.get_sbus_values()
    print(f"   SBUS roll: {sbus_values['roll']}")
    
    # Test 3: Throttle 50%
    print("\n🧪 Test throttle 50%:")
    commands = {'throttle': 0.5}
    success = interface.send_commands(commands)
    print(f"   Envoi: {'✅' if success else '❌'}")
    
    sbus_values = interface.get_sbus_values()
    print(f"   SBUS throttle: {sbus_values['throttle']}")
    
    # Test 4: Arm
    print("\n🧪 Test arm:")
    commands = {'arm': True}
    success = interface.send_commands(commands)
    print(f"   Envoi: {'✅' if success else '❌'}")
    
    sbus_values = interface.get_sbus_values()
    print(f"   SBUS arm: {sbus_values['arm']}")
    
    # Test 5: Retour neutre
    print("\n🧪 Test retour neutre:")
    commands = {
        'roll': 0.0,
        'pitch': 0.0,
        'yaw': 0.0,
        'throttle': 0.0,
        'arm': False
    }
    success = interface.send_commands(commands)
    print(f"   Envoi: {'✅' if success else '❌'}")
    
    sbus_values = interface.get_sbus_values()
    print(f"   SBUS final: {sbus_values}")
    
    print("\n🎉 Test simple terminé !")


if __name__ == "__main__":
    try:
        simple_test()
    except Exception as e:
        print(f"❌ Erreur: {e}")
        import traceback
        traceback.print_exc()
