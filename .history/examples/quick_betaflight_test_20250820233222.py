#!/usr/bin/env python3
"""
Test rapide et interactif de l'interface Betaflight
Permet de tester manuellement les channels en temps réel
"""

import sys
import os
import time
import json
import numpy as np
from pathlib import Path

# Ajouter le chemin vers src
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from src.interfaces.betaflight_interface import BetaflightInterface


class QuickBetaflightTester:
    """
    Testeur rapide et interactif pour l'interface Betaflight
    """
    
    def __init__(self):
        self.interface = None
        self.test_values = {
            'roll': 0.0,      # -π/4 à π/4 rad
            'pitch': 0.0,     # -π/4 à π/4 rad
            'yaw': 0.0,       # -π/2 à π/2 rad/s
            'throttle': 0.0,  # 0.0 à 1.0
            'arm': False      # True/False
        }
        
        print("🚀 TESTEUR RAPIDE BETAFLIGHT")
        print("=" * 40)
        print("Test interactif des channels en temps réel")
        print()
    
    def setup_interface(self, port: str = "COM3") -> bool:
        """
        Configure l'interface Betaflight
        
        Args:
            port: Port série à utiliser
        """
        try:
            print(f"🔧 Configuration sur {port}...")
            
            self.interface = BetaflightInterface(
                serial_port=port,
                baud_rate=115200,
                sbus_frequency=66.0,
                timeout=1.0
            )
            
            print("✅ Interface configurée")
            return True
            
        except Exception as e:
            print(f"❌ Erreur: {e}")
            return False
    
    def display_current_values(self):
        """Affiche les valeurs actuelles"""
        print("\n📊 VALEURS ACTUELLES:")
        print("-" * 30)
        
        for channel, value in self.test_values.items():
            if channel == 'arm':
                status = "🟢 ARMÉ" if value else "🔴 DÉSARMÉ"
                print(f"{channel:10}: {status}")
            elif channel == 'throttle':
                print(f"{channel:10}: {value:.2f} ({value*100:.0f}%)")
            elif channel in ['roll', 'pitch']:
                degrees = value * 180 / 3.14159
                print(f"{channel:10}: {value:.3f} rad ({degrees:.1f}°)")
            else:
                print(f"{channel:10}: {value:.3f}")
        
        # Afficher les valeurs SBUS
        if self.interface:
            sbus_values = self.interface.get_sbus_values()
            print(f"\n📡 VALEURS SBUS:")
            print("-" * 30)
            for channel, value in sbus_values.items():
                print(f"{channel:10}: {value}")
    
    def update_channel(self, channel: str, value: float) -> bool:
        """
        Met à jour un channel spécifique
        
        Args:
            channel: Nom du channel
            value: Nouvelle valeur
        """
        if channel not in self.test_values:
            print(f"❌ Channel invalide: {channel}")
            return False
        
        # Validation des valeurs
        if channel == 'roll' or channel == 'pitch':
            if abs(value) > 0.785:  # π/4
                print(f"⚠️ {channel} limité à ±π/4 rad (±45°)")
                value = np.clip(value, -0.785, 0.785)
        elif channel == 'yaw':
            if abs(value) > 1.57:  # π/2
                print(f"⚠️ {channel} limité à ±π/2 rad/s (±90°/s)")
                value = np.clip(value, -1.57, 1.57)
        elif channel == 'throttle':
            if value < 0.0 or value > 1.0:
                print(f"⚠️ {channel} limité à [0.0, 1.0]")
                value = np.clip(value, 0.0, 1.0)
        
        # Mise à jour
        old_value = self.test_values[channel]
        self.test_values[channel] = value
        
        print(f"🔄 {channel}: {old_value:.3f} → {value:.3f}")
        
        # Envoyer les commandes
        if self.interface:
            success = self.interface.send_commands({channel: value})
            if success:
                print(f"✅ Commande envoyée")
            else:
                print(f"❌ Échec envoi commande")
        
        return True
    
    def run_interactive_test(self):
        """Lance le test interactif"""
        print("\n🎮 MODE INTERACTIF")
        print("=" * 30)
        print("Commandes disponibles:")
        print("  roll <valeur>     - Roll en radians")
        print("  pitch <valeur>    - Pitch en radians")
        print("  yaw <valeur>      - Yaw en rad/s")
        print("  throttle <valeur> - Throttle 0.0-1.0")
        print("  arm <0/1>         - Armement")
        print("  show              - Afficher valeurs")
        print("  status            - Statut interface")
        print("  quit              - Quitter")
        print()
        
        while True:
            try:
                command = input("🎮 Commande > ").strip().lower()
                
                if command == "quit" or command == "exit":
                    break
                elif command == "show":
                    self.display_current_values()
                elif command == "status":
                    if self.interface:
                        status = self.interface.get_status()
                        print(f"📡 Statut: {status}")
                    else:
                        print("❌ Interface non configurée")
                elif command.startswith("roll "):
                    try:
                        value = float(command.split()[1])
                        self.update_channel('roll', value)
                    except (IndexError, ValueError):
                        print("❌ Usage: roll <valeur>")
                elif command.startswith("pitch "):
                    try:
                        value = float(command.split()[1])
                        self.update_channel('pitch', value)
                    except (IndexError, ValueError):
                        print("❌ Usage: pitch <valeur>")
                elif command.startswith("yaw "):
                    try:
                        value = float(command.split()[1])
                        self.update_channel('yaw', value)
                    except (IndexError, ValueError):
                        print("❌ Usage: yaw <valeur>")
                elif command.startswith("throttle "):
                    try:
                        value = float(command.split()[1])
                        self.update_channel('throttle', value)
                    except (IndexError, ValueError):
                        print("❌ Usage: throttle <valeur>")
                elif command.startswith("arm "):
                    try:
                        value = int(command.split()[1])
                        self.update_channel('arm', bool(value))
                    except (IndexError, ValueError):
                        print("❌ Usage: arm <0/1>")
                else:
                    print("❌ Commande invalide")
                
            except KeyboardInterrupt:
                print("\n⏹️ Interruption")
                break
            except Exception as e:
                print(f"❌ Erreur: {e}")
    
    def run_automated_test(self, duration: int = 10):
        """
        Lance un test automatisé
        
        Args:
            duration: Durée du test en secondes
        """
        print(f"\n🤖 TEST AUTOMATISÉ ({duration}s)")
        print("=" * 40)
        
        if not self.interface:
            print("❌ Interface non configurée")
            return
        
        print("🚁 Simulation de vol automatisée...")
        print("   Utilisez Ctrl+C pour arrêter")
        
        start_time = time.time()
        update_count = 0
        
        try:
            while time.time() - start_time < duration:
                current_time = time.time() - start_time
                
                # Mouvements sinusoïdaux
                roll = 0.3 * np.sin(current_time * 1.0)
                pitch = 0.2 * np.cos(current_time * 0.8)
                yaw = 0.2 * np.sin(current_time * 0.5)
                throttle = 0.3 + 0.2 * np.sin(current_time * 0.3)
                arm = int(current_time) % 3 < 2
                
                # Mettre à jour les valeurs
                self.test_values.update({
                    'roll': roll,
                    'pitch': pitch,
                    'yaw': yaw,
                    'throttle': np.clip(throttle, 0.0, 1.0),
                    'arm': arm
                })
                
                # Envoyer les commandes
                if self.interface.send_commands(self.test_values):
                    update_count += 1
                    
                    # Afficher toutes les secondes
                    if int(current_time) % 1 == 0:
                        print(f"   t={current_time:.1f}s - Roll:{roll:.2f} Pitch:{pitch:.2f} "
                              f"Throttle:{throttle:.2f} Arm:{arm}")
                
                time.sleep(0.1)  # 10 Hz
                
        except KeyboardInterrupt:
            print("\n⏹️ Test interrompu")
        
        elapsed_time = time.time() - start_time
        print(f"\n📊 Résultats: {update_count} mises à jour en {elapsed_time:.1f}s")
        print(f"   Fréquence: {update_count/elapsed_time:.1f} Hz")


def main():
    """Fonction principale"""
    print("🧪 TESTEUR RAPIDE BETAFLIGHT")
    print("=" * 50)
    
    # Créer le testeur
    tester = QuickBetaflightTester()
    
    # Configuration
    port = input("🔌 Port série (défaut: COM3): ").strip() or "COM3"
    
    if not tester.setup_interface(port):
        print("❌ Impossible de configurer l'interface")
        return
    
    # Afficher les valeurs initiales
    tester.display_current_values()
    
    # Menu principal
    while True:
        print("\n🎯 MODES DE TEST:")
        print("1. Mode interactif (commandes manuelles)")
        print("2. Test automatisé (simulation de vol)")
        print("3. Quitter")
        
        choice = input("\n🎮 Votre choix (1-3): ").strip()
        
        if choice == "1":
            tester.run_interactive_test()
        elif choice == "2":
            duration = input("⏱️ Durée du test en secondes (défaut: 10): ").strip()
            duration = int(duration) if duration.isdigit() else 10
            tester.run_automated_test(duration)
        elif choice == "3":
            break
        else:
            print("❌ Choix invalide")
    
    print("\n👋 Fin des tests")


if __name__ == "__main__":
    main()
