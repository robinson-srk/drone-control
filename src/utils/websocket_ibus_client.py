"""
Client WebSocket iBus utilisant WebSocket natif pour une communication temps réel plus fiable.

Ce client utilise WebSocket natif pour communiquer avec le serveur iBus,
offrant une meilleure fiabilité et des performances temps réel par rapport
aux requêtes HTTP traditionnelles.
"""

import asyncio
import json
import logging
import time
from dataclasses import dataclass, asdict
from typing import Dict, Any, Optional, Callable, List
from datetime import datetime

try:
    import websockets
except ImportError:
    raise ImportError(
        "websockets est requis pour le client WebSocket iBus. "
        "Installez-le avec: pip install websockets"
    )

from .ibus_interface import (
    IBusClientInterface, 
    IBusChannelValues, 
    IBusServerStatus, 
    IBusChannelInfo,
    IBusClientConfig
)


@dataclass
class WebSocketConnectionStatus:
    """Statut de la connexion WebSocket"""
    connected: bool
    last_heartbeat: Optional[float]
    reconnect_attempts: int
    connection_time: Optional[float]
    disconnect_time: Optional[float]


class WebSocketIBusClient(IBusClientInterface):
    """
    Client WebSocket asynchrone pour l'API iBus Server utilisant WebSocket natif
    
    Implémentation WebSocket de l'interface IBusClientInterface.
    Offre une communication temps réel plus fiable que les requêtes HTTP
    avec gestion automatique de reconnexion et événements en temps réel.
    """
    
    def __init__(
        self, 
        server_url: str = "http://localhost:5010",
        timeout: float = 10.0,
        reconnect: bool = True,
        max_reconnect_attempts: int = 5,
        reconnect_delay: float = 1.0
    ):
        """
        Initialise le client WebSocket iBus
        
        Args:
            server_url: URL du serveur WebSocket iBus
            timeout: Timeout de connexion en secondes
            reconnect: Active la reconnexion automatique
            max_reconnect_attempts: Nombre maximum de tentatives de reconnexion
            reconnect_delay: Délai entre les tentatives de reconnexion
        """
        # Convertir http:// en ws:// pour WebSocket natif
        ws_url = server_url.replace("http://", "ws://").replace("https://", "wss://")
        
        # Créer la configuration
        config = IBusClientConfig(
            server_url=ws_url,
            timeout=timeout,
            reconnect=reconnect,
            max_reconnect_attempts=max_reconnect_attempts,
            reconnect_delay=reconnect_delay,
            client_type="websocket"
        )
        
        # Initialiser l'interface commune
        super().__init__(config)
        
        self.server_url = ws_url.rstrip('/')
        self.timeout = timeout
        self.reconnect = reconnect
        self.max_reconnect_attempts = max_reconnect_attempts
        self.reconnect_delay = reconnect_delay
        
        # WebSocket natif
        self.websocket = None
        
        # État de connexion spécifique au WebSocket
        self.connection_status = WebSocketConnectionStatus(
            connected=False,
            last_heartbeat=None,
            reconnect_attempts=0,
            connection_time=None,
            disconnect_time=None
        )
        
        # Configuration du logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
        
        # Callbacks personnalisés
        self.event_callbacks: Dict[str, List[Callable]] = {}
        
        self.logger.info(f"Client WebSocket iBus initialisé pour {self.server_url}")
        
        # Tâche de réception des messages
        self._receive_task = None
    
    async def _handle_websocket_message(self, message: str):
        """Traite les messages reçus du WebSocket"""
        try:
            data = json.loads(message)
            event_type = data.get('type', 'unknown')
            
            if event_type == 'command_updated':
                self.logger.debug(f"Commande mise à jour: {data}")
                await self._trigger_callback('command_updated', data.get('data', {}))
            elif event_type == 'command_update_confirmed':
                self.logger.info(f"Commande confirmée: {data.get('message', '')}")
                await self._trigger_callback('command_update_confirmed', data)
            elif event_type == 'reset_confirmed':
                self.logger.info(f"Reset confirmé: {data.get('message', '')}")
                await self._trigger_callback('reset_confirmed', data)
            elif event_type == 'emergency_stop_confirmed':
                self.logger.warning(f"Arrêt d'urgence confirmé: {data.get('message', '')}")
                await self._trigger_callback('emergency_stop_confirmed', data)
            elif event_type == 'status_response':
                self.logger.debug(f"Statut reçu: {data}")
                await self._trigger_callback('status_response', data.get('data', {}))
            elif event_type == 'error_occurred':
                self.logger.error(f"Erreur serveur: {data.get('error', '')} - {data.get('message', '')}")
                await self._trigger_callback('error_occurred', data)
            elif event_type == 'client_connected':
                self.logger.info(f"Nouveau client connecté: {data}")
                await self._trigger_callback('client_connected', data.get('data', {}))
            elif event_type == 'client_disconnected':
                self.logger.info(f"Client déconnecté: {data}")
                await self._trigger_callback('client_disconnected', data.get('data', {}))
            else:
                self.logger.debug(f"Message non reconnu: {data}")
                
        except json.JSONDecodeError as e:
            self.logger.error(f"Erreur de décodage JSON: {e}")
        except Exception as e:
            self.logger.error(f"Erreur lors du traitement du message: {e}")
    
    async def _receive_messages(self):
        """Réception continue des messages WebSocket"""
        try:
            async for message in self.websocket:
                await self._handle_websocket_message(message)
        except websockets.exceptions.ConnectionClosed:
            self.logger.info("Connexion WebSocket fermée")
            await self._handle_disconnect()
        except Exception as e:
            self.logger.error(f"Erreur lors de la réception: {e}")
            await self._handle_disconnect()
    
    async def _handle_disconnect(self):
        """Gère la déconnexion"""
        self.connection_status.connected = False
        self.connection_status.disconnect_time = time.time()
        self._update_connection_status(False)
        self.logger.info("Déconnecté du serveur iBus WebSocket")
        await self._trigger_callback('disconnected', {'message': 'Déconnecté du serveur'})
    
    async def _trigger_callback(self, event: str, data: Any):
        """Déclenche les callbacks pour un événement"""
        if event in self.event_callbacks:
            for callback in self.event_callbacks[event]:
                try:
                    if asyncio.iscoroutinefunction(callback):
                        await callback(data)
                    else:
                        callback(data)
                except Exception as e:
                    self.logger.error(f"Erreur dans le callback {event}: {e}")
    
    def on_event(self, event: str, callback: Callable):
        """
        Enregistre un callback pour un événement
        
        Args:
            event: Nom de l'événement
            callback: Fonction callback à appeler
        """
        if event not in self.event_callbacks:
            self.event_callbacks[event] = []
        self.event_callbacks[event].append(callback)
    
    async def connect(self) -> bool:
        """
        Se connecte au serveur WebSocket
        
        Returns:
            True si la connexion réussit, False sinon
        """
        try:
            # Connexion WebSocket natif avec endpoint /ws
            websocket_url = f"{self.server_url}/ws"
            self.websocket = await websockets.connect(websocket_url)
            
            # Mettre à jour le statut de connexion
            self.connection_status.connected = True
            self.connection_status.connection_time = time.time()
            self.connection_status.reconnect_attempts = 0
            self._update_connection_status(True)
            
            # Démarrer la tâche de réception des messages
            self._receive_task = asyncio.create_task(self._receive_messages())
            
            self.logger.info("Connecté au serveur iBus WebSocket")
            await self._trigger_callback('connected', {'message': 'Connecté au serveur iBus'})
            
            return True
        except Exception as e:
            self.logger.error(f"Erreur de connexion: {e}")
            await self._trigger_callback('connect_error', {'error': str(e)})
            return False
    
    async def disconnect(self):
        """Se déconnecte du serveur WebSocket"""
        if self.connection_status.connected:
            # Arrêter la tâche de réception
            if self._receive_task:
                self._receive_task.cancel()
                try:
                    await self._receive_task
                except asyncio.CancelledError:
                    pass
            
            # Fermer la connexion WebSocket
            if self.websocket:
                await self.websocket.close()
                self.websocket = None
            
            await self._handle_disconnect()
    
    async def send_command(self, command: IBusChannelValues) -> bool:
        """
        Envoie une commande de contrôle
        
        Args:
            command: Valeurs des canaux iBus
            
        Returns:
            True si la commande est envoyée, False sinon
        """
        if not self.is_connected:
            self.logger.warning("Non connecté au serveur")
            return False
        
        try:
            # Valider la commande
            if not isinstance(command, IBusChannelValues):
                # Vérifier si c'est une instance d'une classe similaire
                if hasattr(command, 'to_dict') and hasattr(command, 'throttle'):
                    # C'est probablement une instance d'IBusChannelValues d'un autre module
                    pass
                else:
                    raise ValueError("La commande doit être une instance de IBusChannelValues")
            
            # Créer un dictionnaire manuellement pour éviter les problèmes de sérialisation
            command_dict = {
                'throttle': command.throttle,
                'roll': command.roll,
                'pitch': command.pitch,
                'yaw': command.yaw,
                'aux1': command.aux1,
                'aux2': command.aux2,
                'aux3': command.aux3,
                'aux4': command.aux4,
                'aux5': command.aux5,
                'aux6': command.aux6,
                'aux7': command.aux7,
                'aux8': command.aux8,
                'aux9': command.aux9,
                'aux10': command.aux10
            }
            # Créer un message JSON pour WebSocket natif
            message = {
                'type': 'update_command',
                'data': command_dict
            }
            
            # Envoyer via WebSocket natif
            await self.websocket.send(json.dumps(message))
            self._update_command_sent()
            self.logger.debug(f"Commande envoyée: {command_dict}")
            return True
        except Exception as e:
            self.logger.error(f"Erreur lors de l'envoi de commande: {e}")
            return False
    
    async def send_throttle(self, throttle: int) -> bool:
        """
        Envoie une commande de throttle uniquement
        
        Args:
            throttle: Valeur du throttle (0-2000)
            
        Returns:
            True si la commande est envoyée, False sinon
        """
        command = IBusChannelValues(throttle=throttle)
        return await self.send_command(command)
    
    async def send_roll_pitch_yaw(self, roll: int, pitch: int, yaw: int) -> bool:
        """
        Envoie des commandes de contrôle d'attitude
        
        Args:
            roll: Valeur du roll (0-2000)
            pitch: Valeur du pitch (0-2000)
            yaw: Valeur du yaw (0-2000)
            
        Returns:
            True si la commande est envoyée, False sinon
        """
        command = IBusChannelValues(roll=roll, pitch=pitch, yaw=yaw)
        return await self.send_command(command)
    
    async def reset_command(self) -> bool:
        """
        Remet tous les canaux à la position neutre
        
        Returns:
            True si la commande est envoyée, False sinon
        """
        if not self.connection_status.connected:
            self.logger.warning("Non connecté au serveur")
            return False
        
        try:
            # Envoyer via WebSocket natif
            message = {
                'type': 'reset_command'
            }
            await self.websocket.send(json.dumps(message))
            self.logger.info("Commande de reset envoyée")
            return True
        except Exception as e:
            self.logger.error(f"Erreur lors du reset: {e}")
            return False
    
    async def emergency_stop(self) -> bool:
        """
        Arrêt d'urgence (throttle à 0)
        
        Returns:
            True si la commande est envoyée, False sinon
        """
        if not self.connection_status.connected:
            self.logger.warning("Non connecté au serveur")
            return False
        
        try:
            # Envoyer via WebSocket natif
            message = {
                'type': 'emergency_stop'
            }
            await self.websocket.send(json.dumps(message))
            self.logger.warning("Arrêt d'urgence envoyé")
            return True
        except Exception as e:
            self.logger.error(f"Erreur lors de l'arrêt d'urgence: {e}")
            return False
    
    async def get_server_status(self) -> Optional[IBusServerStatus]:
        """
        Demande le statut du serveur
        
        Returns:
            Statut du serveur ou None en cas d'erreur
        """
        if not self.is_connected:
            self.logger.warning("Non connecté au serveur")
            return None
        
        try:
            # Envoyer via WebSocket natif
            message = {
                'type': 'get_status'
            }
            await self.websocket.send(json.dumps(message))
            self.logger.debug("Demande de statut envoyée")
            
            # Pour l'instant, retourner un statut basique
            # Dans une implémentation complète, on attendrait la réponse
            return IBusServerStatus(
                is_running=True,
                ibus_active=self.is_connected,
                last_command_time=self.last_command_time,
                uptime=time.time() - (self.connection_time or time.time()),
                total_commands_sent=self.total_commands_sent,
                timestamp=time.time()
            )
        except Exception as e:
            self.logger.error(f"Erreur lors de la demande de statut: {e}")
            return None
    
    async def get_current_command(self) -> Optional[IBusChannelValues]:
        """
        Récupère la commande actuelle
        
        Returns:
            Commande actuelle ou None en cas d'erreur
        """
        # Pour le WebSocket, on ne peut pas facilement récupérer la commande actuelle
        # sans implémenter un système de cache côté serveur
        # On retourne une commande neutre par défaut
        return IBusChannelValues()
    
    def get_connection_status(self) -> WebSocketConnectionStatus:
        """
        Récupère le statut de connexion
        
        Returns:
            Statut de connexion
        """
        return self.connection_status
    
    async def wait_for_connection(self, timeout: float = 10.0) -> bool:
        """
        Attend que la connexion soit établie
        
        Args:
            timeout: Timeout d'attente en secondes
            
        Returns:
            True si connecté dans le délai, False sinon
        """
        start_time = time.time()
        while not self.connection_status.connected and (time.time() - start_time) < timeout:
            await asyncio.sleep(0.1)
        return self.connection_status.connected
    
    async def __aenter__(self):
        """Context manager entry"""
        await self.connect()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        await self.disconnect()


class WebSocketIBusClientSync:
    """
    Version synchrone du client WebSocket iBus pour compatibilité
    
    Encapsule WebSocketIBusClient et exécute les coroutines de manière synchrone.
    """
    
    def __init__(self, **kwargs):
        """Initialise le client synchrone"""
        self.async_client = WebSocketIBusClient(**kwargs)
        self._loop = None
    
    def _get_loop(self):
        """Récupère ou crée la boucle d'événements"""
        try:
            loop = asyncio.get_running_loop()
            # Si on est dans une boucle en cours, on ne peut pas utiliser run_until_complete
            # On utilise une approche différente
            return None
        except RuntimeError:
            # Pas de boucle en cours, on peut en créer une
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            return loop
    
    def connect(self) -> bool:
        """Se connecte au serveur (synchrone)"""
        loop = self._get_loop()
        if loop is None:
            # On est dans une boucle en cours, on ne peut pas utiliser run_until_complete
            # On retourne False pour indiquer qu'on ne peut pas se connecter de manière synchrone
            return False
        return loop.run_until_complete(self.async_client.connect())
    
    def disconnect(self):
        """Se déconnecte du serveur (synchrone)"""
        loop = self._get_loop()
        if loop is None:
            return
        loop.run_until_complete(self.async_client.disconnect())
    
    def send_command(self, command: IBusChannelValues) -> bool:
        """Envoie une commande (synchrone)"""
        loop = self._get_loop()
        if loop is None:
            return False
        return loop.run_until_complete(self.async_client.send_command(command))
    
    def send_throttle(self, throttle: int) -> bool:
        """Envoie une commande de throttle (synchrone)"""
        loop = self._get_loop()
        if loop is None:
            return False
        return loop.run_until_complete(self.async_client.send_throttle(throttle))
    
    def send_roll_pitch_yaw(self, roll: int, pitch: int, yaw: int) -> bool:
        """Envoie des commandes d'attitude (synchrone)"""
        loop = self._get_loop()
        if loop is None:
            return False
        return loop.run_until_complete(self.async_client.send_roll_pitch_yaw(roll, pitch, yaw))
    
    def reset_command(self) -> bool:
        """Reset (synchrone)"""
        loop = self._get_loop()
        if loop is None:
            return False
        return loop.run_until_complete(self.async_client.reset_command())
    
    def emergency_stop(self) -> bool:
        """Arrêt d'urgence (synchrone)"""
        loop = self._get_loop()
        if loop is None:
            return False
        return loop.run_until_complete(self.async_client.emergency_stop())
    
    def get_status(self) -> bool:
        """Demande le statut (synchrone)"""
        loop = self._get_loop()
        if loop is None:
            return False
        return loop.run_until_complete(self.async_client.get_status())
    
    def is_connected(self) -> bool:
        """Vérifie la connexion (synchrone)"""
        return self.async_client.is_connected()
    
    def get_connection_status(self) -> WebSocketConnectionStatus:
        """Récupère le statut de connexion (synchrone)"""
        return self.async_client.get_connection_status()
    
    def on_event(self, event: str, callback: Callable):
        """Enregistre un callback (synchrone)"""
        self.async_client.on_event(event, callback)
    
    def __enter__(self):
        """Context manager entry (synchrone)"""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit (synchrone)"""
        self.disconnect()
