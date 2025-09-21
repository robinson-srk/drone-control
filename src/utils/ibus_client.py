"""
Client Python asynchrone pour l'API iBus Server
Basé sur la spécification OpenAPI pour contrôler un drone via iBus
Refactorisé pour utiliser l'interface commune IBusClientInterface
"""

import aiohttp
import asyncio
import time
from typing import Dict, Any, Optional, List
import logging

from .ibus_interface import (
    IBusClientInterface, 
    IBusChannelValues, 
    IBusServerStatus, 
    IBusChannelInfo,
    IBusClientConfig
)


class IBusClient(IBusClientInterface):
    """
    Client asynchrone pour l'API iBus Server (REST)
    
    Implémentation REST de l'interface IBusClientInterface.
    Permet de contrôler un drone via les endpoints REST :
    - GET /api/v1/control/status : Statut du serveur
    - GET/POST /api/v1/control/command : Commandes de contrôle
    - GET /api/v1/control/channels : État des canaux
    - POST /api/v1/control/reset : Réinitialisation à neutre
    - POST /api/v1/control/emergency : Arrêt d'urgence
    """
    
    def __init__(self, base_url: str = "http://localhost:5000", timeout: float = 5.0):
        """
        Initialise le client iBus REST
        
        Args:
            base_url: URL de base du serveur iBus
            timeout: Timeout des requêtes en secondes
        """
        # Créer la configuration
        config = IBusClientConfig(
            server_url=base_url,
            timeout=timeout,
            client_type="rest"
        )
        
        # Initialiser l'interface commune
        super().__init__(config)
        
        self.base_url = base_url.rstrip('/')
        self.timeout = aiohttp.ClientTimeout(total=timeout)
        self.session: Optional[aiohttp.ClientSession] = None
        
        # Configuration du logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
        
        self.logger.info(f"Client iBus REST initialisé pour {self.base_url}")
    
    async def _make_request(self, method: str, endpoint: str, **kwargs) -> aiohttp.ClientResponse:
        """
        Effectue une requête HTTP asynchrone vers l'API
        
        Args:
            method: Méthode HTTP (GET, POST, etc.)
            endpoint: Endpoint de l'API (ex: /api/v1/control/status)
            **kwargs: Arguments supplémentaires pour aiohttp
            
        Returns:
            Response de la requête
            
        Raises:
            aiohttp.ClientError: En cas d'erreur de requête
        """
        if not self.session:
            raise RuntimeError("Session non initialisée. Appelez start() d'abord.")
            
        url = f"{self.base_url}{endpoint}"
        
        try:
            async with self.session.request(
                method=method,
                url=url,
                timeout=self.timeout,
                **kwargs
            ) as response:
                response.raise_for_status()
                return response
                
        except aiohttp.ClientError as e:
            self.logger.error(f"Erreur de requête {method} {endpoint}: {e}")
            raise
    
    async def get_server_status(self) -> IBusServerStatus:
        """
        Récupère le statut du serveur iBus
        
        Returns:
            Statut du serveur
            
        Raises:
            aiohttp.ClientError: En cas d'erreur de requête
        """
        response = await self._make_request('GET', '/api/v1/control/status')
        data = await response.json()
        
        return IBusServerStatus(
            is_running=data['is_running'],
            ibus_active=data['ibus_active'],
            last_command_time=data.get('last_command_time'),
            uptime=data['uptime'],
            total_commands_sent=data['total_commands_sent'],
            timestamp=data['timestamp']
        )
    
    async def get_current_command(self) -> IBusChannelValues:
        """
        Récupère la commande de contrôle actuelle
        
        Returns:
            Valeurs actuelles des canaux
            
        Raises:
            aiohttp.ClientError: En cas d'erreur de requête
        """
        response = await self._make_request('GET', '/api/v1/control/command')
        data = await response.json()
        
        return IBusChannelValues.from_dict(data)
    
    async def send_command(self, command: IBusChannelValues) -> bool:
        """
        Envoie une commande de contrôle
        
        Args:
            command: Valeurs des canaux iBus
            
        Returns:
            True si la commande est envoyée avec succès, False sinon
        """
        try:
            # Valider la commande
            self.validate_command(command)
            
            response = await self._make_request(
                'POST', 
                '/api/v1/control/command',
                json=command.to_dict()
            )
            
            self._update_command_sent()
            self.logger.debug(f"Commande envoyée: {command.to_dict()}")
            return True
            
        except Exception as e:
            self.logger.error(f"Erreur lors de l'envoi de commande: {e}")
            return False
    
    async def get_channels_status(self) -> List[IBusChannelInfo]:
        """
        Récupère l'état de tous les canaux
        
        Returns:
            Liste des informations des canaux
            
        Raises:
            aiohttp.ClientError: En cas d'erreur de requête
        """
        response = await self._make_request('GET', '/api/v1/control/channels')
        data = await response.json()
        
        channels = []
        for channel_data in data['channels']:
            channels.append(IBusChannelInfo(
                name=channel_data['name'],
                value=channel_data['value'],
                description=channel_data['description']
            ))
        
        return channels
    
    async def reset_command(self) -> bool:
        """
        Remet tous les canaux à la position neutre
        
        Returns:
            True si la commande est envoyée avec succès, False sinon
        """
        try:
            response = await self._make_request('POST', '/api/v1/control/reset')
            self._update_command_sent()
            self.logger.info("Commande de reset envoyée")
            return True
            
        except Exception as e:
            self.logger.error(f"Erreur lors du reset: {e}")
            return False
    
    async def emergency_stop(self) -> bool:
        """
        Arrêt d'urgence (throttle à 0)
        
        Returns:
            True si la commande est envoyée avec succès, False sinon
        """
        try:
            response = await self._make_request('POST', '/api/v1/control/emergency')
            self._update_command_sent()
            self.logger.warning("Arrêt d'urgence envoyé")
            return True
            
        except Exception as e:
            self.logger.error(f"Erreur lors de l'arrêt d'urgence: {e}")
            return False
    
    async def set_throttle(self, value: int) -> Dict[str, Any]:
        """
        Définit uniquement la valeur du throttle
        
        Args:
            value: Valeur du throttle (0-2000)
            
        Returns:
            Réponse de l'API
        """
        current = await self.get_current_command()
        current.throttle = max(0, min(2000, value))
        return await self.update_control_command(current)
    
    async def set_roll(self, value: int) -> Dict[str, Any]:
        """
        Définit uniquement la valeur du roll
        
        Args:
            value: Valeur du roll (0-2000)
            
        Returns:
            Réponse de l'API
        """
        current = await self.get_current_command()
        current.roll = max(0, min(2000, value))
        return await self.update_control_command(current)
    
    async def set_pitch(self, value: int) -> Dict[str, Any]:
        """
        Définit uniquement la valeur du pitch
        
        Args:
            value: Valeur du pitch (0-2000)
            
        Returns:
            Réponse de l'API
        """
        current = await self.get_current_command()
        current.pitch = max(0, min(2000, value))
        return await self.update_control_command(current)
    
    async def set_yaw(self, value: int) -> Dict[str, Any]:
        """
        Définit uniquement la valeur du yaw
        
        Args:
            value: Valeur du yaw (0-2000)
            
        Returns:
            Réponse de l'API
        """
        current = await self.get_current_command()
        current.yaw = max(0, min(2000, value))
        return await self.update_control_command(current)
    
    async def set_aux_channel(self, channel: int, value: int) -> Dict[str, Any]:
        """
        Définit la valeur d'un canal auxiliaire
        
        Args:
            channel: Numéro du canal (1-10)
            value: Valeur du canal (0-2000)
            
        Returns:
            Réponse de l'API
            
        Raises:
            ValueError: Si le numéro de canal est invalide
        """
        if not 1 <= channel <= 10:
            raise ValueError("Le numéro de canal doit être entre 1 et 10")
        
        current = await self.get_current_command()
        setattr(current, f'aux{channel}', max(0, min(2000, value)))
        return await self.update_control_command(current)
    
    async def is_server_healthy(self) -> bool:
        """
        Vérifie si le serveur est en bonne santé
        
        Returns:
            True si le serveur répond, False sinon
        """
        try:
            status = await self.get_server_status()
            return status.is_running and status.ibus_active
        except:
            return False
    
    async def connect(self) -> bool:
        """
        Se connecte au serveur iBus (démarre la session HTTP)
        
        Returns:
            True si la connexion réussit, False sinon
        """
        try:
            if not self.session:
                self.session = aiohttp.ClientSession(timeout=self.timeout)
            
            # Test de connexion en récupérant le statut
            await self.get_server_status()
            self._update_connection_status(True)
            self.logger.info("Connecté au serveur iBus REST")
            return True
            
        except Exception as e:
            self.logger.error(f"Erreur de connexion: {e}")
            self._update_connection_status(False)
            return False
    
    async def disconnect(self) -> None:
        """Se déconnecte du serveur iBus (ferme la session HTTP)"""
        if self.session:
            await self.session.close()
            self.session = None
        self._update_connection_status(False)
        self.logger.info("Déconnecté du serveur iBus REST")
    
    async def __aenter__(self):
        """Context manager entry"""
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        await self.disconnect()


# Fonctions utilitaires pour la conversion
def normalize_stick_to_ibus(stick_value: float) -> int:
    """
    Convertit une valeur de stick normalisée (-1.0 à 1.0) en valeur iBus (0-2000)
    
    Args:
        stick_value: Valeur de stick normalisée (-1.0 à 1.0)
        
    Returns:
        Valeur iBus (0-2000)
    """
    # Clamper entre -1 et 1
    stick_value = max(-1.0, min(1.0, stick_value))
    
    # Convertir en valeur iBus (0-2000)
    # -1.0 -> 0, 0.0 -> 1000, 1.0 -> 2000
    return int(1000 + (stick_value * 1000))


def normalize_throttle_to_ibus(throttle_value: float) -> int:
    """
    Convertit une valeur de throttle normalisée (0.0 à 1.0) en valeur iBus (0-2000)
    
    Args:
        throttle_value: Valeur de throttle normalisée (0.0 à 1.0)
        
    Returns:
        Valeur iBus (0-2000)
    """
    # Clamper entre 0 et 1
    throttle_value = max(0.0, min(1.0, throttle_value))
    
    # Convertir en valeur iBus (0-2000)
    # 0.0 -> 0, 1.0 -> 2000
    return int(throttle_value * 2000)



