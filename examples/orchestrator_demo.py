#!/usr/bin/env python3
"""
Démonstration de l'orchestrateur de drone
Teste l'orchestrateur avec des composants simulés
"""

import sys
import os
import asyncio
import time
import numpy as np

# Ajout du chemin src au PYTHONPATH
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from core.orchestrator import DroneOrchestrator
from core.t265.poc import DroneStateT265, Translation3D, LinearVelocity3D, QuaternionXYZW
from utils.ibus_mapper import AngularRates3D


class SimulatedT265:
    """Simulation de l'interface T265 pour les tests sans matériel"""
    
    def __init__(self):
        self.position = np.array([0.0, 0.0, 0.5])  # Position initiale à 0.5m
        self.velocity = np.array([0.0, 0.0, 0.0])
        self.orientation = np.array([0.0, 0.0, 0.0])  # roll, pitch, yaw
        
        # Simulation de mouvement
        self.time = 0.0
        self.target_reached = False
    
    async def get_state(self):
        """Retourne un état simulé du drone"""
        # Simulation de mouvement vers la cible
        if not self.target_reached:
            # Légère dérive aléatoire
            drift = np.random.normal(0, 0.01, 3)
            self.position += drift
            
            # Mouvement vers la cible (0, 0, 1)
            target = np.array([0.0, 0.0, 1.0])
            direction = target - self.position
            distance = np.linalg.norm(direction)
            
            if distance > 0.01:
                # Mouvement progressif
                step = 0.001  # 1mm par boucle
                if distance > step:
                    self.position += (direction / distance) * step
                else:
                    self.position = target
                    self.target_reached = True
            else:
                self.target_reached = True
        
        # Création de l'état simulé
        state = DroneStateT265(
            translation=Translation3D(*self.position),
            velocity=LinearVelocity3D(*self.velocity),
            rotation=QuaternionXYZW(0.0, 0.0, 0.0, 1.0)
        )
        
        self.time += 0.01  # 10ms par boucle
        return state
    
    async def stop(self):
        """Arrêt de la simulation"""
        pass


class SimulatedIBusClient:
    """Simulation du client iBus pour les tests sans serveur"""
    
    def __init__(self):
        self.current_values = {
            'throttle': 1000,
            'roll': 1000,
            'pitch': 1000,
            'yaw': 1000
        }
        self.commands_sent = 0
    
    async def start(self):
        """Démarrage simulé"""
        pass
    
    async def close(self):
        """Fermeture simulée"""
        pass
    
    async def is_server_healthy(self):
        """Simulation de serveur en bonne santé"""
        return True
    
    async def set_throttle(self, value):
        """Simulation de commande throttle"""
        self.current_values['throttle'] = value
        self.commands_sent += 1
    
    async def set_roll(self, value):
        """Simulation de commande roll"""
        self.current_values['roll'] = value
        self.commands_sent += 1
    
    async def set_pitch(self, value):
        """Simulation de commande pitch"""
        self.current_values['pitch'] = value
        self.commands_sent += 1
    
    async def set_yaw(self, value):
        """Simulation de commande yaw"""
        self.current_values['yaw'] = value
        self.commands_sent += 1
    
    async def reset_to_neutral(self):
        """Simulation de reset neutre"""
        self.current_values = {
            'throttle': 1000,
            'roll': 1000,
            'pitch': 1000,
            'yaw': 1000
        }
    
    async def emergency_stop(self):
        """Simulation d'arrêt d'urgence"""
        self.current_values['throttle'] = 0
        print("🛑 ARRÊT D'URGENCE simulé - Throttle à 0")


async def demo_basic_control():
    """Démonstration basique du contrôle de position"""
    print("🚁 Démonstration de l'orchestrateur de drone (simulation)")
    print("=" * 60)
    
    # Création de l'orchestrateur avec composants simulés
    orchestrator = DroneOrchestrator(
        target_position=(0.0, 0.0, 1.0),  # 1m au-dessus de l'origine
        target_yaw=0.0,                     # Yaw à 0°
        mass=1.0,                           # Masse de 1kg
        loop_rate_hz=10.0,                  # Boucle à 10Hz pour la démo
        enable_offset_estimation=True       # Estimation d'offset activée
    )
    
    # Remplacement par les composants simulés
    orchestrator.t265 = SimulatedT265()
    orchestrator.ibus_client = SimulatedIBusClient()
    
    try:
        # Démarrage
        if await orchestrator.start():
            print("\n🎮 Orchestrateur démarré en mode simulation")
            print("   Position cible: 1m au-dessus de (0,0,0)")
            print("   Fréquence: 10 Hz")
            
            # Test 1: Mode désarmé (commandes neutres)
            print("\n🔒 Test 1: Mode désarmé (commandes neutres)")
            await asyncio.sleep(2.0)  # 2 secondes
            
            # Test 2: Armement et contrôle
            print("\n🔓 Test 2: Armement et contrôle actif")
            orchestrator.arm()
            await asyncio.sleep(3.0)  # 3 secondes de contrôle
            
            # Test 3: Changement de position cible
            print("\n🎯 Test 3: Changement de position cible")
            orchestrator.set_target_position(0.5, 0.0, 1.5)  # Déplacement latéral et montée
            await asyncio.sleep(3.0)
            
            # Test 4: Changement de yaw
            print("\n🔄 Test 4: Rotation de yaw")
            orchestrator.set_target_yaw(np.pi/2)  # 90°
            await asyncio.sleep(2.0)
            
            # Test 5: Retour à la position initiale
            print("\n🏠 Test 5: Retour à la position initiale")
            orchestrator.set_target_position(0.0, 0.0, 1.0)
            orchestrator.set_target_yaw(0.0)
            await asyncio.sleep(3.0)
            
            # Test 6: Arrêt d'urgence
            print("\n🛑 Test 6: Arrêt d'urgence")
            await orchestrator.emergency_stop()
            await asyncio.sleep(1.0)
            
            # Désarmement
            orchestrator.disarm()
            
    except KeyboardInterrupt:
        print("\n⏹️  Arrêt demandé par l'utilisateur")
    except Exception as e:
        print(f"❌ Erreur: {e}")
    finally:
        await orchestrator.stop()


async def demo_position_sequence():
    """Démonstration avec séquence de positions prédéfinies"""
    print("\n🚁 Démonstration avec séquence de positions")
    print("=" * 60)
    
    orchestrator = DroneOrchestrator(
        target_position=(0.0, 0.0, 1.0),
        loop_rate_hz=10.0
    )
    
    # Composants simulés
    orchestrator.t265 = SimulatedT265()
    orchestrator.ibus_client = SimulatedIBusClient()
    
    try:
        await orchestrator.start()
        orchestrator.arm()
        
        # Séquence de positions
        positions = [
            (0.0, 0.0, 1.0),    # Position initiale
            (1.0, 0.0, 1.0),    # Avant
            (1.0, 1.0, 1.0),    # Avant-droite
            (0.0, 1.0, 1.0),    # Droite
            (-1.0, 1.0, 1.0),   # Arrière-droite
            (-1.0, 0.0, 1.0),   # Arrière
            (-1.0, -1.0, 1.0),  # Arrière-gauche
            (0.0, -1.0, 1.0),   # Gauche
            (0.0, 0.0, 1.0),    # Retour au centre
        ]
        
        for i, pos in enumerate(positions):
            print(f"\n🎯 Position {i+1}/{len(positions)}: {pos}")
            orchestrator.set_target_position(*pos)
            await asyncio.sleep(2.0)  # 2 secondes par position
        
        orchestrator.disarm()
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
    finally:
        await orchestrator.stop()


async def demo_performance_test():
    """Test de performance de l'orchestrateur"""
    print("\n🚁 Test de performance")
    print("=" * 60)
    
    orchestrator = DroneOrchestrator(
        target_position=(0.0, 0.0, 1.0),
        loop_rate_hz=50.0  # 50Hz pour le test
    )
    
    # Composants simulés
    orchestrator.t265 = SimulatedT265()
    orchestrator.ibus_client = SimulatedIBusClient()
    
    try:
        await orchestrator.start()
        orchestrator.arm()
        
        print("🚀 Test de performance avec 100 boucles...")
        start_time = time.time()
        
        # Laisser tourner 100 boucles
        await asyncio.sleep(2.0)  # 100 boucles à 50Hz
        
        elapsed = time.time() - start_time
        actual_loops = orchestrator.loop_count
        
        print(f"✅ {actual_loops} boucles exécutées en {elapsed:.2f}s")
        if elapsed > 0:
            frequency = actual_loops / elapsed
            print(f"   Fréquence moyenne: {frequency:.1f} Hz")
            print(f"   Commandes envoyées: {orchestrator.ibus_client.commands_sent}")
        
        orchestrator.disarm()
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
    finally:
        await orchestrator.stop()


async def main():
    """Fonction principale"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Démonstration de l'orchestrateur de drone")
    parser.add_argument("--demo", choices=["basic", "sequence", "performance", "all"], 
                       default="all", help="Type de démonstration")
    
    args = parser.parse_args()
    
    try:
        if args.demo == "basic" or args.demo == "all":
            await demo_basic_control()
        
        if args.demo == "sequence" or args.demo == "all":
            await demo_position_sequence()
        
        if args.demo == "performance" or args.demo == "all":
            await demo_performance_test()
            
    except KeyboardInterrupt:
        print("\n⏹️  Arrêt demandé par l'utilisateur")
    except Exception as e:
        print(f"❌ Erreur fatale: {e}")


if __name__ == "__main__":
    # Exécution de la boucle d'événements asyncio
    asyncio.run(main())
