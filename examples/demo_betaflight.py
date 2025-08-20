#!/usr/bin/env python3
"""
Démonstration simple de l'interface Betaflight
Montre comment envoyer des commandes et voir les valeurs SBUS
"""

import sys
import os
import time

# Ajouter le chemin vers src
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from src.interfaces.betaflight_interface import BetaflightInterface


def demo_basic_usage():
    """Démonstration basique de l'interface"""
    print("🚁 DÉMONSTRATION BETAFLIGHT")
    print("=" * 40)
    
    # Créer l'interface (sans connexion réelle)
    interface = BetaflightInterface(
        serial_port="COM3",  # Sera simulé
        baud_rate=115200,
        sbus_frequency=66.0
    )
    
    print("✅ Interface créée")
    print(f"📡 Port: {interface.serial_port}")
    print(f"⚡ Fréquence SBUS: {interface.sbus_frequency} Hz")
    print()
    
    # Afficher les valeurs par défaut
    print("📊 VALEURS PAR DÉFAUT:")
    sbus_defaults = interface.get_sbus_values()
    for channel, value in sbus_defaults.items():
        print(f"   {channel:10}: {value}")
    print()
    
    # Test 1: Roll positif
    print("🧪 TEST 1: Roll positif (+15°)")
    commands = {'roll': 0.262}  # 15° en radians
    print(f"   Commande: roll = {commands['roll']:.3f} rad")
    
    # Simuler l'envoi (sans connexion réelle)
    print("   ⚠️ Simulation (pas de connexion réelle)")
    
    # Afficher les valeurs SBUS calculées
    sbus_values = interface.get_sbus_values()
    print(f"   Valeurs SBUS calculées:")
    for channel, value in sbus_values.items():
        print(f"      {channel}: {value}")
    print()
    
    # Test 2: Throttle à 50%
    print("🧪 TEST 2: Throttle à 50%")
    commands = {'throttle': 0.5}
    print(f"   Commande: throttle = {commands['throttle']:.1f}")
    
    # Simuler l'envoi
    print("   ⚠️ Simulation (pas de connexion réelle)")
    
    # Afficher les valeurs SBUS
    sbus_values = interface.get_sbus_values()
    print(f"   Valeurs SBUS calculées:")
    for channel, value in sbus_values.items():
        print(f"      {channel}: {value}")
    print()
    
    # Test 3: Armement
    print("🧪 TEST 3: Armement")
    commands = {'arm': True}
    print(f"   Commande: arm = {commands['arm']}")
    
    # Simuler l'envoi
    print("   ⚠️ Simulation (pas de connexion réelle)")
    
    # Afficher les valeurs SBUS
    sbus_values = interface.get_sbus_values()
    print(f"   Valeurs SBUS calculées:")
    for channel, value in sbus_values.items():
        print(f"      {channel}: {value}")
    print()
    
    # Test 4: Mouvement combiné
    print("🧪 TEST 4: Mouvement combiné")
    commands = {
        'roll': 0.2,      # +11.5°
        'pitch': -0.15,   # -8.6°
        'throttle': 0.7,  # 70%
        'yaw': 0.3,       # +0.3 rad/s
        'arm': True       # Armé
    }
    print("   Commandes combinées:")
    for channel, value in commands.items():
        if channel == 'arm':
            print(f"      {channel}: {value}")
        elif channel == 'throttle':
            print(f"      {channel}: {value:.1f} ({value*100:.0f}%)")
        else:
            degrees = value * 180 / 3.14159
            print(f"      {channel}: {value:.3f} rad ({degrees:.1f}°)")
    
    # Simuler l'envoi
    print("   ⚠️ Simulation (pas de connexion réelle)")
    
    # Afficher les valeurs SBUS finales
    sbus_values = interface.get_sbus_values()
    print(f"   Valeurs SBUS finales:")
    for channel, value in sbus_values.items():
        print(f"      {channel}: {value}")
    print()
    
    # Afficher le statut complet
    print("📡 STATUT COMPLET DE L'INTERFACE:")
    status = interface.get_status()
    for key, value in status.items():
        if key == 'sbus_data':
            print(f"   {key}:")
            for subkey, subvalue in value.items():
                if subkey == 'ch':
                    print(f"      {subkey}: {subvalue[:5]}... (16 canaux)")
                else:
                    print(f"      {subkey}: {subvalue}")
        else:
            print(f"   {key}: {value}")


def demo_sbus_conversion():
    """Démonstration de la conversion SBUS"""
    print("\n🔄 DÉMONSTRATION CONVERSION SBUS")
    print("=" * 40)
    
    interface = BetaflightInterface()
    
    # Valeurs de test
    test_values = [
        ("Roll neutre", {'roll': 0.0}),
        ("Roll +45°", {'roll': 0.785}),
        ("Roll -45°", {'roll': -0.785}),
        ("Pitch +30°", {'pitch': 0.524}),
        ("Throttle 0%", {'throttle': 0.0}),
        ("Throttle 50%", {'throttle': 0.5}),
        ("Throttle 100%", {'throttle': 1.0}),
        ("Yaw +90°/s", {'yaw': 1.571}),
        ("Arm désarmé", {'arm': False}),
        ("Arm armé", {'arm': True})
    ]
    
    print("📊 CONVERSION COMMANDES → VALEURS SBUS:")
    print("-" * 50)
    
    for description, commands in test_values:
        print(f"\n🧪 {description}")
        
        # Afficher la commande
        for channel, value in commands.items():
            if channel == 'arm':
                print(f"   Commande: {channel} = {value}")
            elif channel == 'throttle':
                print(f"   Commande: {channel} = {value:.1f} ({value*100:.0f}%)")
            else:
                degrees = value * 180 / 3.14159
                print(f"   Commande: {channel} = {value:.3f} rad ({degrees:.1f}°)")
        
        # Simuler l'envoi
        interface.send_commands(commands)
        
        # Afficher les valeurs SBUS
        sbus_values = interface.get_sbus_values()
        print(f"   SBUS: {sbus_values}")
        
        # Afficher les plages
        if channel in ['roll', 'pitch']:
            print(f"   Plage: ±45° → {interface.SBUS_MIN} à {interface.SBUS_MAX}")
        elif channel == 'throttle':
            print(f"   Plage: 0-100% → {interface.SBUS_MIN} à {interface.SBUS_MAX}")
        elif channel == 'yaw':
            print(f"   Plage: ±90°/s → {interface.SBUS_MIN} à {interface.SBUS_MAX}")
        elif channel == 'arm':
            print(f"   Plage: False/True → {interface.SBUS_MIN} / {interface.SBUS_MAX}")


def main():
    """Fonction principale"""
    print("🚁 DÉMONSTRATION INTERFACE BETAFLIGHT")
    print("=" * 60)
    print("Ce script démontre l'utilisation de l'interface Betaflight")
    print("⚠️  ATTENTION: Aucune connexion réelle n'est établie")
    print("   Les tests sont simulés pour la démonstration")
    print()
    
    try:
        # Démonstration basique
        demo_basic_usage()
        
        # Démonstration conversion SBUS
        demo_sbus_conversion()
        
        print("\n🎉 Démonstration terminée !")
        print("\n💡 Pour tester avec un vrai FC:")
        print("   1. Connectez votre FC via USB")
        print("   2. Ouvrez Betaflight Configurator")
        print("   3. Lancez le script de test interactif:")
        print("      python examples/quick_betaflight_test.py")
        
    except Exception as e:
        print(f"\n❌ Erreur lors de la démonstration: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
