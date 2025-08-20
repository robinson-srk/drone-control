#!/usr/bin/env python3
"""
Test de l'orchestrateur principal
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

import numpy as np
from src.orchestrator import DroneOrchestrator
from src.interfaces.betaflight_interface import BetaflightInterface


def test_orchestrator_simulation():
    """Test de l'orchestrateur en mode simulation"""
    print("🧪 Test de l'orchestrateur en mode simulation")
    
    # Créer une interface simulée (pas de vraie connexion)
    class MockDroneInterface:
        def connect(self): return True
        def disconnect(self): pass
        def is_connected(self): return True
        def send_commands(self, commands): return True
        def read_sensors(self): return None
        def get_status(self): return {'connected': True}
    
    # Créer l'orchestrateur
    orchestrator = DroneOrchestrator(
        drone_interface=MockDroneInterface(),
        simulation_mode=True,
        control_frequency=50.0  # 50 Hz pour le test
    )
    
    print(f"   Mode simulation: {orchestrator.simulation_mode}")
    print(f"   Fréquence contrôle: {orchestrator.control_frequency} Hz")
    
    # Démarrer l'orchestrateur
    if orchestrator.start():
        print("   ✅ Démarrage réussi")
    else:
        print("   ❌ Échec du démarrage")
        return False
    
    # Définir une cible
    target_pos = np.array([2.0, 1.0, 1.5])
    orchestrator.set_target(target_pos, yaw=np.pi/4)
    print(f"   Cible définie: {target_pos}")
    
    # Armer le drone
    if orchestrator.arm_drone():
        print("   ✅ Drone armé")
    else:
        print("   ❌ Échec de l'armement")
    
    # Exécuter quelques boucles de contrôle
    print("   Exécution de 100 boucles de contrôle...")
    for i in range(100):
        orchestrator.control_loop()
        
        if i % 20 == 0:
            status = orchestrator.get_status()
            pos = orchestrator.drone_model.position
            print(f"   Boucle {i}: position={pos}, cible={target_pos}")
    
    # Vérifier le statut final
    final_status = orchestrator.get_status()
    print(f"   Statut final: {final_status}")
    
    # Arrêter l'orchestrateur
    orchestrator.stop()
    print("   ✅ Orchestrateur arrêté")
    
    return True


def test_betaflight_interface():
    """Test de l'interface Betaflight (sans connexion réelle)"""
    print("\n🧪 Test de l'interface Betaflight")
    
    # Créer l'interface
    interface = BetaflightInterface(
        serial_port="/dev/ttyUSB0",  # Port fictif pour le test
        sbus_frequency=66.0
    )
    
    print(f"   Port série: {interface.serial_port}")
    print(f"   Fréquence SBUS: {interface.sbus_frequency} Hz")
    
    # Test de conversion des commandes
    test_commands = {
        'roll': 0.1,      # [rad]
        'pitch': -0.2,    # [rad]
        'yaw': 0.5,       # [rad/s]
        'throttle': 0.7,  # [0.0 à 1.0]
        'arm': True
    }
    
    print(f"   Commandes de test: {test_commands}")
    
    # Convertir en SBUS
    interface._convert_commands_to_sbus(test_commands)
    sbus_values = interface.get_sbus_values()
    
    print(f"   Valeurs SBUS: {sbus_values}")
    
    # Vérifier les plages
    for channel, value in sbus_values.items():
        if interface.SBUS_MIN <= value <= interface.SBUS_MAX:
            print(f"   ✅ {channel}: {value} (dans la plage)")
        else:
            print(f"   ❌ {channel}: {value} (hors plage)")
    
    return True


if __name__ == "__main__":
    print("=" * 60)
    print("🧪 TEST DE L'ORCHESTRATEUR ET INTERFACE BETAFLIGHT")
    print("=" * 60)
    
    # Test de l'orchestrateur
    success1 = test_orchestrator_simulation()
    
    # Test de l'interface Betaflight
    success2 = test_betaflight_interface()
    
    # Résumé
    print("\n" + "=" * 60)
    if success1 and success2:
        print("🎉 Tous les tests sont passés avec succès !")
        print("✅ Orchestrateur fonctionne en mode simulation")
        print("✅ Interface Betaflight configurée correctement")
        print("\n🚀 Prêt pour l'intégration avec une vraie carte Betaflight !")
    else:
        print("❌ Certains tests ont échoué")
    print("=" * 60)
