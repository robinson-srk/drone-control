#!/usr/bin/env python3
"""
Test final de l'interface Betaflight
Utilise la configuration centralisée et teste tous les aspects
"""

import sys
import os
import time
import json
from pathlib import Path

# Ajouter le chemin vers src
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from src.interfaces.betaflight_interface import BetaflightInterface
from examples.betaflight_config import (
    SERIAL_CONFIG, SBUS_CONFIG, CHANNEL_MAPPING,
    COMMAND_LIMITS, SAFETY_VALUES, TEST_VALUES,
    AUTOMATED_MOVEMENTS, validate_command,
    get_safety_commands, get_test_commands,
    get_automated_movement
)


class FinalBetaflightTester:
    """
    Testeur final utilisant la configuration centralisée
    """
    
    def __init__(self):
        self.interface = None
        self.test_results = []
        self.start_time = time.time()
        
        print("🚁 TEST FINAL BETAFLIGHT")
        print("=" * 50)
        print("Utilise la configuration centralisée")
        print("Teste tous les aspects de l'interface")
        print()
    
    def setup_interface(self, port: str = None) -> bool:
        """Configure l'interface"""
        if port is None:
            port = SERIAL_CONFIG['default_port']
        
        try:
            print(f"🔧 Configuration sur {port}")
            
            self.interface = BetaflightInterface(
                serial_port=port,
                baud_rate=SERIAL_CONFIG['baud_rate'],
                sbus_frequency=SBUS_CONFIG['frequency'],
                timeout=SERIAL_CONFIG['timeout']
            )
            
            print("✅ Interface configurée")
            return True
            
        except Exception as e:
            print(f"❌ Erreur configuration: {e}")
            return False
    
    def test_configuration(self) -> bool:
        """Teste la configuration"""
        print("\n⚙️ TEST: Configuration")
        print("-" * 30)
        
        # Vérifier la configuration
        print(f"📡 Port: {self.interface.serial_port}")
        print(f"⚡ Fréquence SBUS: {self.interface.sbus_frequency} Hz")
        print(f"🎮 Channels: {len(CHANNEL_MAPPING)}")
        
        # Vérifier les valeurs SBUS
        sbus_values = self.interface.get_sbus_values()
        print(f"📊 Valeurs SBUS initiales: {sbus_values}")
        
        return True
    
    def test_command_validation(self) -> bool:
        """Teste la validation des commandes"""
        print("\n✅ TEST: Validation des commandes")
        print("-" * 40)
        
        test_cases = [
            ('roll', 0.5, True),
            ('roll', 1.0, False),  # Trop élevé
            ('pitch', -0.3, True),
            ('pitch', -1.0, False),  # Trop bas
            ('throttle', 0.7, True),
            ('throttle', 1.5, False),  # Trop élevé
            ('yaw', 0.8, True),
            ('yaw', 2.0, False),  # Trop élevé
            ('arm', True, True),
            ('arm', False, True),
            ('invalid', 0.5, False),  # Channel inexistant
        ]
        
        results = []
        
        for channel, value, expected_valid in test_cases:
            is_valid, message = validate_command(channel, value)
            result = (is_valid == expected_valid)
            results.append(result)
            
            status = "✅" if result else "❌"
            print(f"   {status} {channel}={value}: {message}")
        
        success_count = sum(results)
        total_count = len(results)
        
        print(f"\n📊 Résultats: {success_count}/{total_count} tests réussis")
        return success_count == total_count
    
    def test_channel_mapping(self) -> bool:
        """Teste le mapping des channels"""
        print("\n🎮 TEST: Mapping des channels")
        print("-" * 35)
        
        # Vérifier que tous les channels principaux sont mappés
        main_channels = ['roll', 'pitch', 'throttle', 'yaw', 'arm']
        
        for channel in main_channels:
            if channel in CHANNEL_MAPPING:
                channel_num = CHANNEL_MAPPING[channel]
                print(f"   ✅ {channel} → Canal {channel_num}")
            else:
                print(f"   ❌ {channel} non mappé")
                return False
        
        # Vérifier que l'interface utilise le bon mapping
        interface_mapping = self.interface.channel_mapping
        for channel, expected_num in CHANNEL_MAPPING.items():
            if channel in main_channels:
                actual_num = interface_mapping.get(channel, -1)
                if actual_num == expected_num:
                    print(f"   ✅ Mapping {channel}: {expected_num} (interface: {actual_num})")
                else:
                    print(f"   ❌ Mapping {channel}: attendu {expected_num}, reçu {actual_num}")
                    return False
        
        return True
    
    def test_sbus_conversion(self) -> bool:
        """Teste la conversion SBUS"""
        print("\n🔄 TEST: Conversion SBUS")
        print("-" * 30)
        
        # Test des valeurs limites
        test_commands = [
            ('roll', 0.0, 'neutre'),
            ('roll', 0.785, '+45°'),
            ('roll', -0.785, '-45°'),
            ('pitch', 0.0, 'neutre'),
            ('pitch', 0.524, '+30°'),
            ('throttle', 0.0, '0%'),
            ('throttle', 0.5, '50%'),
            ('throttle', 1.0, '100%'),
            ('yaw', 0.0, 'neutre'),
            ('yaw', 1.571, '+90°/s'),
            ('arm', False, 'désarmé'),
            ('arm', True, 'armé')
        ]
        
        results = []
        
        for channel, value, description in test_commands:
            # Envoyer la commande
            success = self.interface.send_commands({channel: value})
            if not success:
                print(f"   ❌ Échec envoi {channel}={value}")
                results.append(False)
                continue
            
            # Récupérer la valeur SBUS
            sbus_values = self.interface.get_sbus_values()
            sbus_value = sbus_values[channel]
            
            # Vérifier que la valeur est dans la plage
            if SBUS_CONFIG['min_value'] <= sbus_value <= SBUS_CONFIG['max_value']:
                print(f"   ✅ {channel}={value} ({description}) → SBUS {sbus_value}")
                results.append(True)
            else:
                print(f"   ❌ {channel}={value} → SBUS {sbus_value} hors plage")
                results.append(False)
        
        success_count = sum(results)
        total_count = len(results)
        
        print(f"\n📊 Résultats: {success_count}/{total_count} tests réussis")
        return success_count == total_count
    
    def test_automated_movements(self) -> bool:
        """Teste les mouvements automatisés"""
        print("\n🤖 TEST: Mouvements automatisés")
        print("-" * 40)
        
        results = []
        
        for movement_name, movement_config in AUTOMATED_MOVEMENTS.items():
            print(f"\n🧪 {movement_name}: {movement_config['description']}")
            
            # Extraire les commandes (sans description)
            commands = {k: v for k, v in movement_config.items() if k != 'description'}
            
            # Envoyer les commandes
            success = self.interface.send_commands(commands)
            if success:
                print(f"   ✅ Commandes envoyées")
                
                # Afficher les valeurs SBUS
                sbus_values = self.interface.get_sbus_values()
                print(f"   📊 SBUS: {sbus_values}")
                
                results.append(True)
            else:
                print(f"   ❌ Échec envoi commandes")
                results.append(False)
            
            # Attendre un peu
            time.sleep(0.2)
        
        # Retour aux valeurs de sécurité
        safety_commands = get_safety_commands()
        self.interface.send_commands(safety_commands)
        print(f"\n🔒 Retour aux valeurs de sécurité")
        
        success_count = sum(results)
        total_count = len(results)
        
        print(f"\n📊 Résultats: {success_count}/{total_count} tests réussis")
        return success_count == total_count
    
    def test_error_handling(self) -> bool:
        """Teste la gestion des erreurs"""
        print("\n⚠️ TEST: Gestion des erreurs")
        print("-" * 35)
        
        # Test avec des commandes invalides
        invalid_commands = [
            {'roll': 999.0},      # Roll trop élevé
            {'pitch': -999.0},    # Pitch trop bas
            {'throttle': 2.0},    # Throttle > 1.0
            {'yaw': 999.0},       # Yaw trop élevé
            {'invalid': 0.5},     # Channel inexistant
        ]
        
        results = []
        
        for commands in invalid_commands:
            try:
                # L'interface devrait gérer ces erreurs gracieusement
                success = self.interface.send_commands(commands)
                print(f"   ✅ Commandes invalides gérées: {commands}")
                results.append(True)
            except Exception as e:
                print(f"   ❌ Exception non gérée: {e}")
                results.append(False)
        
        # Test de modification de fréquence
        original_freq = self.interface.sbus_frequency
        self.interface.set_sbus_frequency(100.0)
        new_freq = self.interface.sbus_frequency
        
        if new_freq == 100.0:
            print(f"   ✅ Fréquence modifiée: {original_freq} → {new_freq} Hz")
            results.append(True)
        else:
            print(f"   ❌ Échec modification fréquence")
            results.append(False)
        
        # Restaurer la fréquence originale
        self.interface.set_sbus_frequency(original_freq)
        
        success_count = sum(results)
        total_count = len(results)
        
        print(f"\n📊 Résultats: {success_count}/{total_count} tests réussis")
        return success_count == total_count
    
    def generate_final_report(self) -> dict:
        """Génère le rapport final"""
        end_time = time.time()
        duration = end_time - self.start_time
        
        # Nettoyer le statut de l'interface pour la sérialisation JSON
        interface_status = None
        if self.interface:
            try:
                status = self.interface.get_status()
                # Convertir les valeurs numpy en types Python natifs
                if 'sbus_data' in status and 'ch' in status['sbus_data']:
                    status['sbus_data']['ch'] = [int(x) for x in status['sbus_data']['ch']]
                interface_status = status
            except Exception:
                interface_status = {"error": "Impossible de récupérer le statut"}
        
        report = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "duration_seconds": duration,
            "test_results": self.test_results,
            "interface_status": interface_status,
            "configuration": {
                "serial": SERIAL_CONFIG,
                "sbus": SBUS_CONFIG,
                "channels": len(CHANNEL_MAPPING)
            },
            "summary": {
                "total_tests": len(self.test_results),
                "passed_tests": sum(1 for result in self.test_results if result),
                "success_rate": sum(1 for result in self.test_results if result) / len(self.test_results) if self.test_results else 0
            }
        }
        
        return report
    
    def save_report(self, report: dict) -> bool:
        """Sauvegarde le rapport"""
        try:
            # Créer le dossier reports
            reports_dir = Path("reports")
            reports_dir.mkdir(exist_ok=True)
            
            # Nom de fichier avec timestamp
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = f"final_betaflight_test_{timestamp}.json"
            filepath = reports_dir / filename
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2, ensure_ascii=False)
            
            print(f"📄 Rapport sauvegardé: {filepath}")
            return True
            
        except Exception as e:
            print(f"❌ Erreur sauvegarde: {e}")
            return False
    
    def run_all_tests(self) -> bool:
        """Lance tous les tests"""
        print("🚀 LANCEMENT DE TOUS LES TESTS")
        print("=" * 50)
        
        # Configuration
        if not self.setup_interface():
            return False
        
        # Tests
        tests = [
            ("Configuration", self.test_configuration),
            ("Validation des commandes", self.test_command_validation),
            ("Mapping des channels", self.test_channel_mapping),
            ("Conversion SBUS", self.test_sbus_conversion),
            ("Mouvements automatisés", self.test_automated_movements),
            ("Gestion des erreurs", self.test_error_handling)
        ]
        
        for test_name, test_func in tests:
            print(f"\n{'='*60}")
            print(f"🎯 {test_name.upper()}")
            print(f"{'='*60}")
            
            try:
                result = test_func()
                self.test_results.append(result)
                
                status = "✅ RÉUSSI" if result else "❌ ÉCHOUÉ"
                print(f"\n🎯 {test_name}: {status}")
                
            except Exception as e:
                print(f"\n💥 Erreur dans {test_name}: {e}")
                import traceback
                traceback.print_exc()
                self.test_results.append(False)
        
        # Rapport final
        print(f"\n{'='*70}")
        print("📊 RAPPORT FINAL COMPLET")
        print(f"{'='*70}")
        
        for i, (test_name, _) in enumerate(tests):
            if i < len(self.test_results):
                status = "✅ RÉUSSI" if self.test_results[i] else "❌ ÉCHOUÉ"
                print(f"{test_name:30} : {status}")
        
        success_count = sum(self.test_results)
        total_count = len(self.test_results)
        
        print(f"\n🎯 RÉSULTAT GLOBAL: {success_count}/{total_count} tests réussis")
        print(f"📈 TAUX DE SUCCÈS: {success_count/total_count*100:.1f}%")
        
        if success_count == total_count:
            print("🎉 TOUS LES TESTS SONT PASSÉS AVEC SUCCÈS !")
            print("🚁 Votre interface Betaflight est prête pour la production !")
        else:
            print("⚠️ CERTAINS TESTS ONT ÉCHOUÉ")
            print("🔧 Vérifiez la configuration et relancez les tests")
        
        # Sauvegarder le rapport
        report = self.generate_final_report()
        self.save_report(report)
        
        return success_count == total_count


def main():
    """Fonction principale"""
    print("🚁 TEST FINAL COMPLET BETAFLIGHT")
    print("=" * 60)
    print("Ce script teste tous les aspects de l'interface")
    print("Utilise la configuration centralisée")
    print()
    
    # Créer le testeur
    tester = FinalBetaflightTester()
    
    try:
        # Lancer tous les tests
        success = tester.run_all_tests()
        
        if success:
            print("\n🎉 Tests terminés avec succès !")
        else:
            print("\n⚠️ Tests terminés avec des problèmes")
        
    except KeyboardInterrupt:
        print("\n\n⏹️ Tests interrompus par l'utilisateur")
    except Exception as e:
        print(f"\n\n💥 Erreur inattendue: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n👋 Fin des tests")


if __name__ == "__main__":
    main()
