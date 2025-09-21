#!/usr/bin/env python3
"""
Orchestrateur principal asynchrone pour le contrôle de drone
Coordonne la caméra T265, le contrôleur, le mapper iBus et le client iBus
"""

import asyncio
import time
import signal
import sys
import logging
from typing import Optional, Tuple, List
import numpy as np
from collections import deque

# Import des composants
from src.core.t265.t265_interface import T265Async
from src.core.controllers_robust_offsets import DroneControllerRobust, AcroCommand
from src.utils.ibus_mapper import map_command_to_ibus, IBusCommand, AngularRates3D as MapperAngularRates3D
from src.utils.ibus_interface import IBusClientInterface, IBusClientFactory, IBusClientConfig, IBusChannelValues


class DroneOrchestrator:
    """
    Orchestrateur principal asynchrone qui coordonne tous les composants du système de contrôle
    """
    
    def __init__(self, 
                 target_position: Tuple[float, float, float] = (0.0, 0.0, 1.0),
                 target_yaw: float = 0.0,
                 mass: float = 1.0,
                 ibus_client_type: str = "rest",
                 enable_offset_estimation: bool = True,
                 loop_rate_hz: float = 1.0,
                 max_logs: int = 1000):
        """
        Initialise l'orchestrateur
        
        Args:
            target_position: Position cible (x, y, z) en mètres
            target_yaw: Yaw cible en radians
            mass: Masse du drone en kg
            ibus_client_type: Type de client iBus ("rest" ou "websocket")
            enable_offset_estimation: Active l'estimation d'offset d'angle
            loop_rate_hz: Fréquence de la boucle de contrôle en Hz
            max_logs: Nombre maximum de logs à conserver
        """
        self.target_position = np.array(target_position, dtype=float)
        self.target_yaw = target_yaw
        self.mass = mass
        self.loop_rate_hz = loop_rate_hz
        self.dt = 1.0 / loop_rate_hz
        
        # Système de logs
        self.logs = deque(maxlen=max_logs)
        self.logger = logging.getLogger(f"DroneOrchestrator_{id(self)}")
        self.logger.setLevel(logging.INFO)
        
        # Composants
        self.controller = DroneControllerRobust(mass=mass, enable_offset_estimation=enable_offset_estimation)
        
        # Configuration du client iBus (créé seulement quand nécessaire)
        self.ibus_client_type = ibus_client_type
        self.ibus_client: IBusClientInterface = None
        self.t265 = T265Async()
        
        # État de contrôle
        self.armed = False
        self.running = False
        
        # Dernières commandes iBus pour le stream SSE
        self.last_ibus_command = {
            "throttle": 1000,
            "roll": 1500,
            "pitch": 1500,
            "yaw": 1500
        }
        self.control_task: Optional[asyncio.Task] = None
        
        # Statistiques
        self.loop_count = 0
        self.start_time = None
        
        # Configuration du logging
        self.print_interval = max(1, int(loop_rate_hz / 10))  # Affiche toutes les 10 boucles
        
        self.log("🚁 Orchestrateur asynchrone initialisé:")
        self.log(f"   Position cible: {self.target_position} m")
        self.log(f"   Yaw cible: {np.degrees(self.target_yaw):.1f}°")
        self.log(f"   Fréquence: {loop_rate_hz} Hz")
        self.log(f"   Masse: {mass} kg")
    
    def log(self, message: str, level: str = "INFO"):
        """Ajoute un message aux logs avec timestamp"""
        timestamp = time.strftime("%H:%M:%S")
        log_entry = {
            "timestamp": timestamp,
            "level": level,
            "message": message
        }
        self.logs.append(log_entry)
        
        # Affiche aussi dans la console pour le debug
        print(f"[{timestamp}] {level}: {message}")
    
    def get_logs(self, last_n: Optional[int] = None) -> List[dict]:
        """Récupère les logs (optionnellement les N derniers)"""
        if last_n is None:
            return list(self.logs)
        return list(self.logs)[-last_n:]
    
    async def calibrate(self) -> dict:
        """Lance la calibration du T265"""
        self.log("🎯 Démarrage de la calibration T265...")
        
        try:
            if not self.t265:
                raise Exception("T265 non initialisé")
            
            # Appeler la méthode calibrate du T265
            calibration_result = await self.t265.calibrate()
            
            self.log(f"✅ Calibration T265 réussie: {calibration_result}")
            return {
                "success": True,
                "message": "Calibration T265 réussie",
                "result": calibration_result
            }
            
        except Exception as e:
            error_msg = f"❌ Erreur lors de la calibration T265: {e}"
            self.log(error_msg, "ERROR")
            return {
                "success": False,
                "message": error_msg,
                "error": str(e)
            }
    
    async def _get_state(self) -> dict:
        """Récupère l'état actuel du drone (position, orientation, vitesse)"""
        if not self.t265:
            # Retourner un état mock pour les tests
            return {
                "success": True,
                "message": "État mock (T265 non disponible)",
                "data": {
                    "position": {"x": 0.0, "y": 0.0, "z": 1.0},
                    "velocity": {"x": 0.0, "y": 0.0, "z": 0.0},
                    "orientation": {
                        "roll": 0.0,
                        "pitch": 0.0,
                        "yaw": 0.0,
                        "quaternion": {"x": 0.0, "y": 0.0, "z": 0.0, "w": 1.0}
                    },
                    "angular_velocity": {"roll": 0.0, "pitch": 0.0, "yaw": 0.0},
                    "target_position": {"x": self.target_position[0], "y": self.target_position[1], "z": self.target_position[2]},
                    "target_yaw": self.target_yaw,
                    "armed": self.armed,
                    "loop_count": self.loop_count,
                    "uptime": getattr(self, 'uptime', 0.0),
                    "timestamp": time.time()
                }
            }
        
        # Récupérer l'état calibré du T265
        try:
            state = await self.t265.get_calibrated_state()
            if not state:
                return {
                    "success": False,
                    "message": "État T265 non disponible",
                    "data": None
                }
        except Exception as e:
            return {
                "success": False,
                "message": f"Erreur T265: {e}",
                "data": None
            }
        
        # Extraire les données de position et orientation
        position = (
            state.translation.x,
            state.translation.y,
            state.translation.z
        )
        
        velocity = (
            state.velocity.x,
            state.velocity.y,
            state.velocity.z
        )
        
        # Convertir la quaternion en angles d'Euler (roll, pitch, yaw)
        roll, pitch, yaw = state.euler_rpy()
            
        orientation = {
            "roll": roll,
            "pitch": pitch,
            "yaw": yaw,
            "quaternion": {
                "x": state.rotation.x,
                "y": state.rotation.y,
                "z": state.rotation.z,
                "w": state.rotation.w
            }
        }
        
        # Informations supplémentaires
        angular_velocity = (
            state.angular_velocity.x,
            state.angular_velocity.y,
            state.angular_velocity.z
        )
        
        return {
            "success": True,
            "message": "État récupéré avec succès",
            "data": {
                "position": {
                    "x": position[0],
                    "y": position[1],
                    "z": position[2]
                },
                "velocity": {
                    "x": velocity[0],
                    "y": velocity[1],
                    "z": velocity[2]
                },
                "orientation": orientation,
                "angular_velocity": {
                    "roll": angular_velocity[0],
                    "pitch": angular_velocity[1],
                    "yaw": angular_velocity[2]
                },
                "target_position": {
                    "x": self.target_position[0],
                    "y": self.target_position[1],
                    "z": self.target_position[2]
                },
                "target_yaw": self.target_yaw,
                "armed": self.armed,
                "loop_count": self.loop_count,
                "uptime": getattr(self, 'uptime', 0.0),
                "ibus_commands": self.last_ibus_command,
                "timestamp": time.time()
            }
        }
    
    async def start(self) -> bool:
        """Démarre l'orchestrateur"""
        self.log("🚀 Démarrage de l'orchestrateur...")
        
        try:
            # Initialisation des composants (iBus sera connecté seulement quand armé)
            self.log("📡 iBus sera connecté quand le drone sera armé")
            
            # Test de connexion T265
            try:
                self.log("🔌 Test de connexion T265...")
                test_state = await self.t265.get_state()
                pos = test_state.translation
                self.log(f"✅ T265 connectée ! Position initiale: ({pos.x:+.3f}, {pos.y:+.3f}, {pos.z:+.3f}) m")
            except Exception as e:
                self.log(f"❌ Erreur T265: {e}", "ERROR")
            
            # Démarrage de la boucle de contrôle
            self.running = True
            self.start_time = time.time()
            # Créer une nouvelle boucle d'événements pour ce thread
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                # Si pas de boucle dans ce thread, en créer une nouvelle
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            
            self.control_task = loop.create_task(self._control_loop())
            
            self.log("✅ Orchestrateur démarré")
            return True
            
        except Exception as e:
            self.log(f"❌ Erreur lors du démarrage: {e}", "ERROR")
            return False
    
    async def stop(self):
        """Arrête l'orchestrateur"""
        self.log("⏹️  Arrêt de l'orchestrateur...")
        
        self.running = False
        
        if self.control_task and not self.control_task.done():
            self.control_task.cancel()
            try:
                await self.control_task
            except asyncio.CancelledError:
                pass
            self.control_task = None
        
        # Arrêt des composants
        await self.t265.stop()
        if self.ibus_client:
            await self.ibus_client.disconnect()
        
        # Statistiques finales
        if self.start_time:
            total_time = time.time() - self.start_time
            self.log(f"📊 Statistiques finales:")
            self.log(f"   Boucles exécutées: {self.loop_count}")
            self.log(f"   Temps total: {total_time:.2f}s")
            if total_time > 0:
                self.log(f"   Fréquence moyenne: {self.loop_count/total_time:.1f} Hz")
        
        self.log("✅ Orchestrateur arrêté")
    
    def set_target_position(self, x: float, y: float, z: float):
        """Change la position cible"""
        self.target_position = np.array([x, y, z], dtype=float)
        self.log(f"🎯 Nouvelle position cible: ({x}, {y}, {z}) m")
    
    def set_target_yaw(self, yaw_rad: float):
        """Change le yaw cible"""
        self.target_yaw = yaw_rad
        self.log(f"🎯 Nouveau yaw cible: {np.degrees(yaw_rad):.1f}°")
    
    async def arm(self):
        """Arme le drone pour le vol"""
        try:
            # Créer le client iBus seulement si nécessaire
            if self.ibus_client is None:
                ibus_config = IBusClientConfig(
                    server_url="http://localhost:5000" if self.ibus_client_type == "rest" else "http://localhost:5010",
                    client_type=self.ibus_client_type,
                    timeout=5.0,
                    reconnect=True
                )
                self.ibus_client = IBusClientFactory.create_client(ibus_config)
            
            # Établir la connexion iBus seulement quand armé
            await self.ibus_client.connect()
            if await self.ibus_client.get_server_status():
                self.log("✅ Serveur iBus connecté")
                
                # Envoyer une commande initiale pour tester la connexion
                # Canal 5 (aux5) à 1500 pour l'armement
                initial_command = IBusChannelValues(
                    throttle=1000,  # Position neutre
                    roll=1500,       # Position neutre
                    pitch=1500,      # Position neutre
                    yaw=1500,        # Position neutre
                    aux5=1500        # Canal 5 pour l'armement
                )
                await self.ibus_client.send_command(initial_command)
            else:
                self.log("⚠️  Serveur iBus non accessible, mode simulation")
            
            self.armed = True
            self.log("🔓 Drone armé - Prêt au vol")
            return True
        except Exception as e:
            self.log(f"❌ Erreur lors de l'armement: {e}", "ERROR")
            self.armed = False
            return False
    
    async def disarm(self):
        """Désarme le drone"""
        self.armed = False
        
        # Reset du contrôleur pour éviter l'accumulation d'erreurs d'intégration
        if self.controller:
            self.controller.reset()
            self.log("🔄 Contrôleur réinitialisé")
        
        try:
            if self.ibus_client:
                await self.ibus_client.disconnect()
                self.log("📡 Connexion iBus fermée")
        except Exception as e:
            self.log(f"⚠️  Erreur lors de la fermeture iBus: {e}", "WARNING")
        self.log("🔒 Drone désarmé")
    
    def is_armed(self) -> bool:
        """Vérifie si le drone est armé"""
        return self.armed
    
    def convert_acro_to_mapper_format(self, acro: AcroCommand) -> MapperAngularRates3D:
        """Convertit le format AngularRates3D du contrôleur vers celui du mapper"""
        return MapperAngularRates3D(
            roll=acro.rates.p,
            pitch=acro.rates.q,
            yaw=acro.rates.r
        )
    
    async def send_ibus_command(self, ibus_cmd: IBusCommand) -> bool:
        """Envoie la commande iBus au serveur"""
        try:
            # Créer le client iBus seulement si nécessaire
            if self.ibus_client is None:
                ibus_config = IBusClientConfig(
                    server_url="http://localhost:5000" if self.ibus_client_type == "rest" else "http://localhost:5010",
                    client_type=self.ibus_client_type,
                    timeout=5.0,
                    reconnect=True
                )
                self.ibus_client = IBusClientFactory.create_client(ibus_config)
            
            # Conversion des valeurs µs vers le format attendu par le client
            throttle = int(ibus_cmd.throttle_us)
            roll = int(ibus_cmd.roll_us)
            pitch = int(ibus_cmd.pitch_us)
            yaw = int(ibus_cmd.yaw_us)
            
            # Stocker les dernières commandes pour le stream SSE
            self.last_ibus_command = {
                "throttle": throttle,
                "roll": roll,
                "pitch": pitch,
                "yaw": yaw
            }
            
            # Mise à jour des commandes
            # Envoyer les commandes via l'interface commune
            command = IBusChannelValues(throttle=throttle, roll=roll, pitch=pitch, yaw=yaw)
            await self.ibus_client.send_command(command)
            
            return True
            
        except Exception as e:
            self.log(f"❌ Erreur envoi iBus: {e}", "ERROR")
            return False
    
    def print_status(self, acro_cmd: AcroCommand, ibus_cmd: IBusCommand, 
                    current_state, loop_time: float):
        """Affiche le statut de la boucle de contrôle"""
        if self.loop_count % self.print_interval == 0:
            pos = current_state.translation
            vel = current_state.velocity
            r, p, y = current_state.euler_rpy()
            
            self.log(f"\n🔄 Boucle #{self.loop_count:04d} | Temps: {loop_time:.3f}s | Armé: {'🔓' if self.armed else '🔒'}")
            self.log(f"📍 Position actuelle: ({pos.x:+.3f}, {pos.y:+.3f}, {pos.z:+.3f}) m")
            self.log(f"🎯 Position cible:    ({self.target_position[0]:+.3f}, {self.target_position[1]:+.3f}, {self.target_position[2]:+.3f}) m")
            self.log(f"📊 Vitesse: ({vel.x:+.3f}, {vel.y:+.3f}, {vel.z:+.3f}) m/s")
            self.log(f"🔄 Angles RPY: ({np.degrees(r):+.1f}, {np.degrees(p):+.1f}, {np.degrees(y):+.1f})°")
            self.log(f"🚀 Commande ACRO: thrust={acro_cmd.thrust:.2f}N, rates=({np.degrees(acro_cmd.rates.p):+.1f}, {np.degrees(acro_cmd.rates.q):+.1f}, {np.degrees(acro_cmd.rates.r):+.1f})°/s")
            self.log(f"📡 Commande iBus: throttle={ibus_cmd.throttle_us}µs, roll={ibus_cmd.roll_us}µs, pitch={ibus_cmd.pitch_us}µs, yaw={ibus_cmd.yaw_us}µs")
            
            # Info du contrôleur
            controller_info = self.controller.get_controller_info()
            self.log(f"🎛️  Offsets estimés: {controller_info['estimated_angle_offset_deg']}°")
    
    async def _control_loop(self):
        """Boucle principale de contrôle à 100Hz"""
        self.log(f"🚀 Démarrage de la boucle de contrôle à {self.loop_rate_hz} Hz")
        
        while self.running:
            loop_start = time.time()
            
            try:
                # 1. Lecture de l'état T265 calibré
                current_state = await self.t265.get_calibrated_state()
                
                # Affichage des positions T265 (toutes les 50 boucles = 0.5s à 100Hz)
                if self.loop_count % 200 == 0:
                    pos = current_state.translation
                    vel = current_state.velocity
                    self.log(f"📡 T265 - Position: ({pos.x:+.3f}, {pos.y:+.3f}, {pos.z:+.3f}) m | Vitesse: ({vel.x:+.3f}, {vel.y:+.3f}, {vel.z:+.3f}) m/s")
                
                # 2. Calcul de la commande de contrôle (seulement si armé)
                if self.armed:
                    acro_cmd = self.controller.compute_control(
                        current_state=current_state,
                        target_position=self.target_position,
                        target_yaw=self.target_yaw,
                        dt=self.dt
                    )
                    if self.loop_count % 200 == 0:
                        self.log(f"🔍 Debug: acro_cmd.rates type: {type(acro_cmd.rates)}, has .p: {hasattr(acro_cmd.rates, 'p')}")
                    
                    # 3. Conversion vers format iBus
                    rates_mapper = self.convert_acro_to_mapper_format(acro_cmd)
                    ibus_cmd = map_command_to_ibus(
                        thrust_newton=acro_cmd.thrust,
                        angular_rates_rad_s=rates_mapper
                    )
                    
                    # 4. Envoi de la commande iBus
                    success = await self.send_ibus_command(ibus_cmd)
                    
                    # 5. Affichage du statut
                    loop_time = time.time() - loop_start
                    self.print_status(acro_cmd, ibus_cmd, current_state, loop_time)
                else:
                    # Mode désarmé - reset à neutre et pas de commandes iBus
                    # Seulement si le client iBus est initialisé
                    if self.ibus_client and self.ibus_client.is_connected:
                        try:
                            await self.ibus_client.reset_command()
                        except Exception as e:
                            self.log(f"⚠️  Erreur reset_to_neutral: {e}", "WARNING")
                    
                    # Affichage du statut (sans commandes)
                    loop_time = time.time() - loop_start
                    if self.loop_count % self.print_interval == 0:
                        pos = current_state.translation
                        self.log(f"\n🔄 Boucle #{self.loop_count:04d} | Temps: {loop_time:.3f}s | Armé: 🔒 (Mode surveillance)")
                        self.log(f"📍 Position actuelle: ({pos.x:+.3f}, {pos.y:+.3f}, {pos.z:+.3f}) m")
                        self.log(f"🎯 Position cible:    ({self.target_position[0]:+.3f}, {self.target_position[1]:+.3f}, {self.target_position[2]:+.3f}) m")
                
                # 6. Contrôle du timing
                elapsed = time.time() - loop_start
                if elapsed < self.dt:
                    await asyncio.sleep(self.dt - elapsed)
                else:
                    self.log(f"⚠️  Boucle trop lente: {elapsed*1000:.1f}ms > {self.dt*1000:.1f}ms", "WARNING")
                
                self.loop_count += 1
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.log(f"❌ Erreur dans la boucle de contrôle: {e}", "ERROR")
                await asyncio.sleep(self.dt)
    
    async def emergency_stop(self):
        """Arrêt d'urgence"""
        self.log("🛑 ARRÊT D'URGENCE!", "ERROR")
        await self.disarm()
        try:
            await self.ibus_client.emergency_stop()
        except Exception as e:
            self.log(f"⚠️  Erreur lors de l'arrêt d'urgence: {e}", "ERROR")
    
    async def __aenter__(self):
        """Context manager entry"""
        await self.start()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        await self.stop()


def signal_handler(signum, frame):
    """Gestionnaire de signal pour arrêt propre"""
    print(f"\n📡 Signal {signum} reçu, arrêt en cours...")
    if hasattr(signal_handler, 'orchestrator'):
        # Créer une tâche pour arrêter l'orchestrateur
        loop = asyncio.get_event_loop()
        if loop.is_running():
            loop.create_task(signal_handler.orchestrator.stop())
        else:
            asyncio.run(signal_handler.orchestrator.stop())
    sys.exit(0)


async def main():
    """Fonction principale"""
    print("🚁 Orchestrateur de contrôle de drone asynchrone")
    print("=" * 50)
    
    # Configuration
    target_pos = (0.0, 0.0, 1.0)  # 1m au-dessus de (0,0,0)
    target_yaw = 0.0  # radians
    
    # Création de l'orchestrateur
    orchestrator = DroneOrchestrator(
        target_position=target_pos,
        target_yaw=target_yaw,
        mass=1.0,
        loop_rate_hz=100.0,
        enable_offset_estimation=True
    )
    
    # Enregistrement pour le gestionnaire de signal
    signal_handler.orchestrator = orchestrator
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # Démarrage
        if await orchestrator.start():
            print("\n🎮 Orchestrateur en cours d'exécution...")
            print("   Ctrl+C pour arrêter")
            print("   Position cible: 1m au-dessus de (0,0,0)")
            print("   Utilisez .arm() pour activer le contrôle")
            
            # Boucle principale (attente)
            while orchestrator.running:
                await asyncio.sleep(0.1)
                
    except KeyboardInterrupt:
        print("\n⏹️  Arrêt demandé par l'utilisateur")
    except Exception as e:
        print(f"❌ Erreur fatale: {e}")
    finally:
        await orchestrator.stop()


if __name__ == "__main__":
    # Exécution de la boucle d'événements asyncio
    asyncio.run(main())
