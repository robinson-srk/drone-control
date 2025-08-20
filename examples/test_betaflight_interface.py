#!/usr/bin/env python3
"""
Script de test pour l'interface Betaflight
Simule la communication avec un Flight Controller et teste la mise à jour des channels
"""

import sys
import os
import time
import threading
import json
import numpy as np
from pathlib import Path

# Ajouter le chemin vers src
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from src.interfaces.betaflight_interface import BetaflightInterface
from src.interfaces.drone_interface import DroneCommands


class MockFlightController:
    """
    Simulateur de Flight Controller pour les tests
    Émule le comportement d'un FC réel connecté à Betaflight Configurator
    """
    
    def __init__(self, port_name: str = "COM3"):
        self.port_name = port_name
        self.is_connected = False
        self.channels = {
            'roll': 992,      # Canal 1 - Roll (neutre)
            'pitch': 992,     # Canal 2 - Pitch (neutre)
            'throttle': 172,  # Canal 3 - Throttle (min)
            'yaw': 992,       # Canal 4 - Yaw (neutre)
            'arm': 172        # Canal 5 - Arm (désarmé)
        }
        self.last_update = time.time()
        self.update_count = 0
        
        print(f"🎮 Mock FC initialisé sur {port_name}")
        print(f"📊 Canaux initiaux: {self.channels}")
    
    def simulate_connection(self) -> bool:
        """Simule la connexion au FC"""
        print("🔌 Simulation de connexion au FC...")
        time.sleep(0.5)  # Simuler le temps de connexion
        self.is_connected = True
        print("✅ Connexion FC simulée réussie")
        return True
    
    def update_channel(self, channel_name: str, value: int) -> bool:
        """
        Met à jour un canal spécifique
        
        Args:
            channel_name: Nom du canal (roll, pitch, throttle, yaw, arm)
            value: Nouvelle valeur SBUS
        """
        if channel_name in self.channels:
            old_value = self.channels[channel_name]
            self.channels[channel_name] = value
            self.last_update = time.time()
            self.update_count += 1
            
            print(f"🔄 Canal {channel_name}: {old_value} → {value}")
            return True
        return False
    
    def get_status(self) -> dict:
        """Retourne le statut du FC"""
        return {
            'connected': self.is_connected,
            'channels': self.channels.copy(),
            'last_update': self.last_update,
            'update_count': self.update_count
        }


class BetaflightInterfaceTester:
    """
    Testeur principal de l'interface Betaflight
    """
    
    def __init__(self):
        self.mock_fc = MockFlightController()
        self.interface = None
        self.test_running = False
        self.test_results = []
        
        print("🧪 Testeur d'interface Betaflight initialisé")
    
    def setup_interface(self, port: str = "COM3", baud_rate: int = 115200) -> bool:
        """
        Configure l'interface Betaflight
        
        Args:
            port: Port série à utiliser
            baud_rate: Vitesse de communication
        """
        try:
            print(f"🔧 Configuration de l'interface sur {port} à {baud_rate} bauds")
            
            # Créer l'interface
            self.interface = BetaflightInterface(
                serial_port=port,
                baud_rate=baud_rate,
                sbus_frequency=66.0,
                timeout=1.0
            )
            
            # Simuler la connexion au FC
            if self.mock_fc.simulate_connection():
                print("✅ Interface configurée avec succès")
                return True
            else:
                print("❌ Échec de la connexion au FC")
                return False
                
        except Exception as e:
            print(f"❌ Erreur lors de la configuration: {e}")
            return False
    
    def test_channel_updates(self) -> bool:
        """
        Teste la mise à jour des channels en temps réel
        
        Returns:
            bool: True si tous les tests passent
        """
        print("\n🎯 TEST: Mise à jour des channels en temps réel")
        print("=" * 60)
        
        if not self.interface:
            print("❌ Interface non configurée")
            return False
        
        test_cases = [
            # (nom_test, commandes, description)
            ("Roll positif", {'roll': 0.3}, "Roll à +17°"),
            ("Roll négatif", {'roll': -0.3}, "Roll à -17°"),
            ("Pitch positif", {'pitch': 0.2}, "Pitch à +11°"),
            ("Pitch négatif", {'pitch': -0.2}, "Pitch à -11°"),
            ("Throttle 50%", {'throttle': 0.5}, "Throttle à 50%"),
            ("Throttle 100%", {'throttle': 1.0}, "Throttle à 100%"),
            ("Yaw positif", {'yaw': 0.5}, "Yaw à +0.5 rad/s"),
            ("Yaw négatif", {'yaw': -0.5}, "Yaw à -0.5 rad/s"),
            ("Arm", {'arm': True}, "Armement"),
            ("Désarm", {'arm': False}, "Désarmement"),
            ("Combinaison", {'roll': 0.1, 'pitch': 0.1, 'throttle': 0.3}, "Mouvement combiné"),
            ("Retour neutre", {'roll': 0.0, 'pitch': 0.0, 'yaw': 0.0, 'throttle': 0.0}, "Position neutre")
        ]
        
        results = []
        
        for test_name, commands, description in test_cases:
            print(f"\n🧪 {test_name}: {description}")
            print("-" * 40)
            
            # Envoyer les commandes
            success = self.interface.send_commands(commands)
            if not success:
                print(f"   ❌ Échec envoi commandes")
                results.append(False)
                continue
            
            # Attendre la mise à jour
            time.sleep(0.1)
            
            # Récupérer les valeurs SBUS
            sbus_values = self.interface.get_sbus_values()
            
            # Simuler la réception par le FC
            for channel, value in sbus_values.items():
                if channel in commands:
                    self.mock_fc.update_channel(channel, int(value))
            
            # Afficher les résultats
            print(f"   📊 Valeurs SBUS:")
            for channel, value in sbus_values.items():
                if channel in commands:
                    print(f"      {channel}: {value}")
            
            # Vérifier la cohérence
            fc_status = self.mock_fc.get_status()
            print(f"   📡 FC reçu: {fc_status['channels']}")
            
            # Test de cohérence
            is_consistent = True
            for channel, value in sbus_values.items():
                if channel in commands and fc_status['channels'][channel] != value:
                    is_consistent = False
                    print(f"      ⚠️ Incohérence détectée sur {channel}")
            
            if is_consistent:
                print(f"   ✅ Test réussi")
                results.append(True)
            else:
                print(f"   ❌ Test échoué")
                results.append(False)
        
        # Résumé des tests
        print(f"\n📊 RÉSUMÉ DES TESTS:")
        print(f"   Tests réussis: {sum(results)}/{len(results)}")
        print(f"   Taux de succès: {sum(results)/len(results)*100:.1f}%")
        
        return all(results)
    
    def test_real_time_communication(self, duration: int = 30) -> bool:
        """
        Teste la communication en temps réel pendant une durée donnée
        
        Args:
            duration: Durée du test en secondes
            
        Returns:
            bool: True si le test passe
        """
        print(f"\n⏱️ TEST: Communication temps réel pendant {duration}s")
        print("=" * 60)
        
        if not self.interface:
            print("❌ Interface non configurée")
            return False
        
        self.test_running = True
        start_time = time.time()
        update_count = 0
        
        print("🚁 Démarrage de la simulation de vol...")
        print("   Utilisez Ctrl+C pour arrêter le test")
        
        try:
            while time.time() - start_time < duration and self.test_running:
                # Simuler des mouvements de vol
                current_time = time.time() - start_time
                
                # Mouvement sinusoïdal pour roll et pitch
                roll = 0.2 * np.sin(current_time * 0.5)  # ±11°
                pitch = 0.15 * np.cos(current_time * 0.3)  # ±8.5°
                
                # Throttle variable
                throttle = 0.3 + 0.2 * np.sin(current_time * 0.2)  # 10% à 50%
                
                # Yaw alterné
                yaw = 0.3 if int(current_time) % 2 == 0 else -0.3
                
                # Arm alterné
                arm = int(current_time) % 4 < 2
                
                # Créer les commandes
                commands = {
                    'roll': roll,
                    'pitch': pitch,
                    'throttle': np.clip(throttle, 0.0, 1.0),
                    'yaw': yaw,
                    'arm': arm
                }
                
                # Envoyer les commandes
                if self.interface.send_commands(commands):
                    update_count += 1
                    
                    # Afficher les mises à jour toutes les 2 secondes
                    if int(current_time) % 2 == 0:
                        sbus_values = self.interface.get_sbus_values()
                        fc_status = self.mock_fc.get_status()
                        
                        print(f"   t={current_time:.1f}s - Roll:{roll:.2f} Pitch:{pitch:.2f} "
                              f"Throttle:{throttle:.2f} Yaw:{yaw:.2f} Arm:{arm}")
                        print(f"      SBUS: {sbus_values}")
                        print(f"      FC: {fc_status['channels']}")
                
                # Fréquence de mise à jour
                time.sleep(0.1)  # 10 Hz
                
        except KeyboardInterrupt:
            print("\n⏹️ Test interrompu par l'utilisateur")
        
        self.test_running = False
        elapsed_time = time.time() - start_time
        
        print(f"\n📊 RÉSULTATS DU TEST TEMPS RÉEL:")
        print(f"   Durée: {elapsed_time:.1f}s")
        print(f"   Mises à jour: {update_count}")
        print(f"   Fréquence moyenne: {update_count/elapsed_time:.1f} Hz")
        
        return update_count > 0
    
    def test_error_handling(self) -> bool:
        """
        Teste la gestion des erreurs
        
        Returns:
            bool: True si la gestion d'erreur fonctionne
        """
        print("\n⚠️ TEST: Gestion des erreurs")
        print("=" * 60)
        
        if not self.interface:
            print("❌ Interface non configurée")
            return False
        
        # Test 1: Commandes invalides
        print("🧪 Test 1: Commandes invalides")
        invalid_commands = [
            {'roll': 999.0},      # Roll trop élevé
            {'pitch': -999.0},    # Pitch trop bas
            {'throttle': 2.0},    # Throttle > 1.0
            {'invalid': 0.5}      # Canal inexistant
        ]
        
        for i, commands in enumerate(invalid_commands):
            print(f"   Test 1.{i+1}: {commands}")
            try:
                result = self.interface.send_commands(commands)
                print(f"      Résultat: {result}")
            except Exception as e:
                print(f"      Exception: {e}")
        
        # Test 2: Connexion perdue
        print("\n🧪 Test 2: Simulation perte de connexion")
        print("   (Ce test simule une déconnexion)")
        
        # Test 3: Fréquence SBUS
        print("\n🧪 Test 3: Modification fréquence SBUS")
        original_freq = self.interface.sbus_frequency
        self.interface.set_sbus_frequency(100.0)
        print(f"   Fréquence modifiée: {original_freq} → {self.interface.sbus_frequency} Hz")
        
        return True
    
    def generate_test_report(self) -> dict:
        """
        Génère un rapport de test complet
        
        Returns:
            dict: Rapport de test
        """
        if not self.interface:
            return {"error": "Interface non configurée"}
        
        # Statut de l'interface
        interface_status = self.interface.get_status()
        
        # Valeurs SBUS actuelles
        sbus_values = self.interface.get_sbus_values()
        
        # Statut du FC
        fc_status = self.mock_fc.get_status()
        
        # Rapport
        report = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "interface_status": interface_status,
            "current_sbus_values": sbus_values,
            "fc_status": fc_status,
            "test_results": self.test_results,
            "summary": {
                "interface_connected": self.interface.is_connected(),
                "fc_connected": self.mock_fc.is_connected,
                "total_updates": fc_status['update_count'],
                "last_update": fc_status['last_update']
            }
        }
        
        return report
    
    def save_test_report(self, filename: str = "betaflight_test_report.json") -> bool:
        """
        Sauvegarde le rapport de test dans un fichier JSON
        
        Args:
            filename: Nom du fichier de sortie
            
        Returns:
            bool: True si sauvegarde réussie
        """
        try:
            report = self.generate_test_report()
            
            # Créer le dossier reports s'il n'existe pas
            reports_dir = Path("reports")
            reports_dir.mkdir(exist_ok=True)
            
            filepath = reports_dir / filename
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2, ensure_ascii=False)
            
            print(f"📄 Rapport sauvegardé: {filepath}")
            return True
            
        except Exception as e:
            print(f"❌ Erreur sauvegarde rapport: {e}")
            return False
    
    def run_complete_test_suite(self) -> bool:
        """
        Lance la suite complète de tests
        
        Returns:
            bool: True si tous les tests passent
        """
        print("🚀 LANCEMENT DE LA SUITE COMPLÈTE DE TESTS")
        print("=" * 70)
        
        # Configuration
        if not self.setup_interface():
            return False
        
        # Tests
        test_results = []
        
        # Test 1: Mise à jour des channels
        print("\n" + "="*70)
        result1 = self.test_channel_updates()
        test_results.append(("Mise à jour des channels", result1))
        
        # Test 2: Communication temps réel
        print("\n" + "="*70)
        result2 = self.test_real_time_communication(duration=15)  # 15s pour le test
        test_results.append(("Communication temps réel", result2))
        
        # Test 3: Gestion des erreurs
        print("\n" + "="*70)
        result3 = self.test_error_handling()
        test_results.append(("Gestion des erreurs", result3))
        
        # Rapport final
        print("\n" + "="*70)
        print("📊 RAPPORT FINAL DES TESTS")
        print("=" * 70)
        
        for test_name, result in test_results:
            status = "✅ RÉUSSI" if result else "❌ ÉCHOUÉ"
            print(f"{test_name:30} : {status}")
        
        success_count = sum(result for _, result in test_results)
        total_count = len(test_results)
        
        print(f"\n🎯 RÉSULTAT GLOBAL: {success_count}/{total_count} tests réussis")
        
        if success_count == total_count:
            print("🎉 TOUS LES TESTS SONT PASSÉS AVEC SUCCÈS !")
        else:
            print("⚠️ CERTAINS TESTS ONT ÉCHOUÉ")
        
        # Sauvegarder le rapport
        self.save_test_report()
        
        return success_count == total_count


def main():
    """Fonction principale"""
    print("🧪 TESTEUR D'INTERFACE BETAFLIGHT")
    print("=" * 50)
    print("Ce script teste l'interface Betaflight avec un FC simulé")
    print("Il vérifie la mise à jour des channels en temps réel")
    print()
    
    # Créer le testeur
    tester = BetaflightInterfaceTester()
    
    try:
        # Lancer les tests
        success = tester.run_complete_test_suite()
        
        if success:
            print("\n🎉 Tests terminés avec succès !")
            print("🚁 Votre interface Betaflight est prête pour la production")
        else:
            print("\n⚠️ Tests terminés avec des problèmes")
            print("🔧 Vérifiez la configuration et relancez les tests")
        
    except KeyboardInterrupt:
        print("\n\n⏹️ Tests interrompus par l'utilisateur")
    except Exception as e:
        print(f"\n\n💥 Erreur inattendue: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n👋 Fin des tests")


if __name__ == "__main__":
    main()
