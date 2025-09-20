"""
Serveur WebSocket iBus utilisant Socket.IO pour une communication temps réel.

Ce serveur expose les mêmes fonctionnalités que l'API REST iBus mais via WebSocket
pour une meilleure fiabilité et des performances temps réel.
"""

import asyncio
import json
import logging
import time
from datetime import datetime
from typing import Dict, Any, Optional, List
from dataclasses import asdict

try:
    import socketio
    from aiohttp import web
except ImportError:
    raise ImportError(
        "python-socketio et aiohttp sont requis pour le serveur WebSocket iBus. "
        "Installez-les avec: pip install python-socketio aiohttp"
    )

from ..utils.ibus_client import IBusChannelValues, IBusServerStatus


class WebSocketIBusServer:
    """
    Serveur WebSocket iBus utilisant Socket.IO
    
    Expose les fonctionnalités iBus via WebSocket pour une communication
    temps réel plus fiable que les requêtes HTTP.
    """
    
    def __init__(
        self,
        host: str = "0.0.0.0",
        port: int = 5010,
        ibus_server_url: str = "http://localhost:5000",
        debug: bool = False
    ):
        """
        Initialise le serveur WebSocket iBus
        
        Args:
            host: Adresse d'écoute du serveur
            port: Port d'écoute du serveur
            ibus_server_url: URL du serveur iBus REST
            debug: Active le mode debug
        """
        self.host = host
        self.port = port
        self.ibus_server_url = ibus_server_url
        self.debug = debug
        
        # Configuration Socket.IO
        self.sio = socketio.AsyncServer(
            cors_allowed_origins="*",
            logger=debug,
            engineio_logger=debug
        )
        
        # Application web
        self.app = web.Application()
        self.sio.attach(self.app)
        
        # Configuration du logging
        logging.basicConfig(level=logging.DEBUG if debug else logging.INFO)
        self.logger = logging.getLogger(__name__)
        
        # État du serveur
        self.start_time = time.time()
        self.connected_clients: Dict[str, Dict[str, Any]] = {}
        self.current_command: Optional[IBusChannelValues] = None
        self.last_command_time: Optional[float] = None
        self.total_commands_sent = 0
        
        # Configuration des événements Socket.IO
        self._setup_socketio_events()
        
        # Configuration des routes HTTP
        self._setup_http_routes()
        
        self.logger.info(f"Serveur WebSocket iBus initialisé sur {host}:{port}")
    
    def _setup_socketio_events(self):
        """Configure les événements Socket.IO"""
        
        @self.sio.event
        async def connect(sid, environ):
            """Nouveau client connecté"""
            client_info = {
                'sid': sid,
                'connect_time': time.time(),
                'last_activity': time.time(),
                'commands_sent': 0
            }
            self.connected_clients[sid] = client_info
            
            self.logger.info(f"Client connecté: {sid}")
            
            # Envoyer un message de bienvenue
            await self.sio.emit('connected', {
                'message': 'Connecté au serveur iBus WebSocket',
                'server_time': time.time(),
                'client_id': sid
            }, room=sid)
            
            # Notifier les autres clients
            await self.sio.emit('client_connected', {
                'client_id': sid,
                'total_clients': len(self.connected_clients)
            }, skip_sid=sid)
        
        @self.sio.event
        async def disconnect(sid):
            """Client déconnecté"""
            if sid in self.connected_clients:
                del self.connected_clients[sid]
            
            self.logger.info(f"Client déconnecté: {sid}")
            
            # Notifier les autres clients
            await self.sio.emit('client_disconnected', {
                'client_id': sid,
                'total_clients': len(self.connected_clients)
            })
        
        @self.sio.event
        async def update_command(sid, data):
            """Mise à jour de commande"""
            try:
                # Valider les données
                command = IBusChannelValues.from_dict(data)
                
                # Mettre à jour l'état
                self.current_command = command
                self.last_command_time = time.time()
                self.total_commands_sent += 1
                
                # Mettre à jour les statistiques du client
                if sid in self.connected_clients:
                    self.connected_clients[sid]['last_activity'] = time.time()
                    self.connected_clients[sid]['commands_sent'] += 1
                
                self.logger.debug(f"Commande mise à jour par {sid}: {asdict(command)}")
                
                # Confirmer la mise à jour
                await self.sio.emit('command_update_confirmed', {
                    'message': 'Commande mise à jour avec succès',
                    'timestamp': time.time(),
                    'command': asdict(command)
                }, room=sid)
                
                # Diffuser la commande à tous les clients
                await self.sio.emit('command_updated', {
                    'command': asdict(command),
                    'timestamp': time.time(),
                    'from_client': sid
                })
                
            except Exception as e:
                self.logger.error(f"Erreur lors de la mise à jour de commande: {e}")
                await self.sio.emit('error_occurred', {
                    'error': 'COMMAND_UPDATE_ERROR',
                    'message': str(e),
                    'timestamp': time.time()
                }, room=sid)
        
        @self.sio.event
        async def reset_command(sid):
            """Réinitialisation des commandes"""
            try:
                # Créer une commande neutre
                reset_command = IBusChannelValues()
                self.current_command = reset_command
                self.last_command_time = time.time()
                self.total_commands_sent += 1
                
                # Mettre à jour les statistiques du client
                if sid in self.connected_clients:
                    self.connected_clients[sid]['last_activity'] = time.time()
                    self.connected_clients[sid]['commands_sent'] += 1
                
                self.logger.info(f"Reset commandé par {sid}")
                
                # Confirmer le reset
                await self.sio.emit('reset_confirmed', {
                    'message': 'Commandes réinitialisées à la position neutre',
                    'timestamp': time.time(),
                    'command': asdict(reset_command)
                }, room=sid)
                
                # Diffuser le reset à tous les clients
                await self.sio.emit('command_updated', {
                    'command': asdict(reset_command),
                    'timestamp': time.time(),
                    'from_client': sid,
                    'is_reset': True
                })
                
            except Exception as e:
                self.logger.error(f"Erreur lors du reset: {e}")
                await self.sio.emit('error_occurred', {
                    'error': 'RESET_ERROR',
                    'message': str(e),
                    'timestamp': time.time()
                }, room=sid)
        
        @self.sio.event
        async def emergency_stop(sid):
            """Arrêt d'urgence"""
            try:
                # Créer une commande d'arrêt d'urgence (throttle à 0)
                emergency_command = IBusChannelValues(throttle=0)
                self.current_command = emergency_command
                self.last_command_time = time.time()
                self.total_commands_sent += 1
                
                # Mettre à jour les statistiques du client
                if sid in self.connected_clients:
                    self.connected_clients[sid]['last_activity'] = time.time()
                    self.connected_clients[sid]['commands_sent'] += 1
                
                self.logger.warning(f"Arrêt d'urgence activé par {sid}")
                
                # Confirmer l'arrêt d'urgence
                await self.sio.emit('emergency_stop_confirmed', {
                    'message': 'Arrêt d\'urgence activé - Throttle à 0',
                    'timestamp': time.time(),
                    'command': asdict(emergency_command)
                }, room=sid)
                
                # Diffuser l'arrêt d'urgence à tous les clients
                await self.sio.emit('command_updated', {
                    'command': asdict(emergency_command),
                    'timestamp': time.time(),
                    'from_client': sid,
                    'is_emergency': True
                })
                
            except Exception as e:
                self.logger.error(f"Erreur lors de l'arrêt d'urgence: {e}")
                await self.sio.emit('error_occurred', {
                    'error': 'EMERGENCY_STOP_ERROR',
                    'message': str(e),
                    'timestamp': time.time()
                }, room=sid)
        
        @self.sio.event
        async def get_status(sid):
            """Demande de statut"""
            try:
                status = self._get_server_status()
                
                self.logger.debug(f"Statut demandé par {sid}")
                
                # Envoyer le statut
                await self.sio.emit('status_response', {
                    'status': asdict(status),
                    'timestamp': time.time(),
                    'connected_clients': len(self.connected_clients),
                    'client_info': self.connected_clients.get(sid, {})
                }, room=sid)
                
            except Exception as e:
                self.logger.error(f"Erreur lors de la demande de statut: {e}")
                await self.sio.emit('error_occurred', {
                    'error': 'STATUS_ERROR',
                    'message': str(e),
                    'timestamp': time.time()
                }, room=sid)
    
    def _setup_http_routes(self):
        """Configure les routes HTTP pour la santé et les informations"""
        
        async def health_check(request):
            """Vérification de santé du serveur"""
            return web.json_response({
                'status': 'healthy',
                'timestamp': time.time(),
                'uptime': time.time() - self.start_time,
                'connected_clients': len(self.connected_clients),
                'total_commands_sent': self.total_commands_sent
            })
        
        async def server_info(request):
            """Informations du serveur"""
            status = self._get_server_status()
            return web.json_response({
                'server_status': asdict(status),
                'websocket_info': {
                    'host': self.host,
                    'port': self.port,
                    'connected_clients': len(self.connected_clients),
                    'clients': list(self.connected_clients.keys())
                },
                'timestamp': time.time()
            })
        
        # Ajouter les routes
        self.app.router.add_get('/health', health_check)
        self.app.router.add_get('/info', server_info)
        self.app.router.add_get('/', health_check)
    
    def _get_server_status(self) -> IBusServerStatus:
        """Récupère le statut du serveur"""
        return IBusServerStatus(
            is_running=True,
            ibus_active=len(self.connected_clients) > 0,
            last_command_time=self.last_command_time,
            uptime=time.time() - self.start_time,
            total_commands_sent=self.total_commands_sent,
            timestamp=time.time()
        )
    
    async def start(self):
        """Démarre le serveur WebSocket"""
        self.logger.info(f"Démarrage du serveur WebSocket iBus sur {self.host}:{self.port}")
        
        try:
            # Démarrer le serveur
            runner = web.AppRunner(self.app)
            await runner.setup()
            
            site = web.TCPSite(runner, self.host, self.port)
            await site.start()
            
            self.logger.info(f"✅ Serveur WebSocket iBus démarré sur {self.host}:{self.port}")
            self.logger.info(f"📡 WebSocket URL: ws://{self.host}:{self.port}/socket.io/")
            self.logger.info(f"🌐 HTTP Health: http://{self.host}:{self.port}/health")
            
            # Garder le serveur en vie
            try:
                while True:
                    await asyncio.sleep(1)
            except KeyboardInterrupt:
                self.logger.info("Arrêt du serveur demandé...")
            finally:
                await runner.cleanup()
                
        except Exception as e:
            self.logger.error(f"Erreur lors du démarrage du serveur: {e}")
            raise
    
    async def stop(self):
        """Arrête le serveur WebSocket"""
        self.logger.info("Arrêt du serveur WebSocket iBus...")
        
        # Notifier tous les clients de la fermeture
        await self.sio.emit('server_shutdown', {
            'message': 'Le serveur va s\'arrêter',
            'timestamp': time.time()
        })
        
        # Fermer toutes les connexions
        await self.sio.disconnect()
        
        self.logger.info("Serveur WebSocket iBus arrêté")
    
    def get_stats(self) -> Dict[str, Any]:
        """Récupère les statistiques du serveur"""
        return {
            'uptime': time.time() - self.start_time,
            'connected_clients': len(self.connected_clients),
            'total_commands_sent': self.total_commands_sent,
            'current_command': asdict(self.current_command) if self.current_command else None,
            'last_command_time': self.last_command_time,
            'clients': {
                sid: {
                    'connect_time': client['connect_time'],
                    'last_activity': client['last_activity'],
                    'commands_sent': client['commands_sent']
                }
                for sid, client in self.connected_clients.items()
            }
        }


async def main():
    """Fonction principale pour démarrer le serveur"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Serveur WebSocket iBus')
    parser.add_argument('--host', default='0.0.0.0', help='Adresse d\'écoute')
    parser.add_argument('--port', type=int, default=5010, help='Port d\'écoute')
    parser.add_argument('--ibus-url', default='http://localhost:5000', help='URL du serveur iBus REST')
    parser.add_argument('--debug', action='store_true', help='Mode debug')
    
    args = parser.parse_args()
    
    # Créer et démarrer le serveur
    server = WebSocketIBusServer(
        host=args.host,
        port=args.port,
        ibus_server_url=args.ibus_url,
        debug=args.debug
    )
    
    try:
        await server.start()
    except KeyboardInterrupt:
        print("\nArrêt du serveur...")
    finally:
        await server.stop()


if __name__ == "__main__":
    asyncio.run(main())
