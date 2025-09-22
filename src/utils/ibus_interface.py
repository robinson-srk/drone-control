"""
Interface commune abstraite pour les clients iBus.

Cette interface définit le contrat commun entre le client iBus REST
et le client iBus WebSocket, permettant une utilisation interchangeable
dans l'orchestrateur et autres composants.
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, Callable, List
from pydantic import BaseModel, Field
from dataclasses import dataclass
import time


class IBusChannelValues(BaseModel):
    """
    Modèle Pydantic pour les valeurs des canaux iBus.
    
    Cette classe définit la structure standard des commandes iBus
    utilisée par tous les clients (REST et WebSocket).
    """
    throttle: int = Field(default=1000, ge=0, le=2000, description="Valeur du throttle (0-2000)")
    roll: int = Field(default=1000, ge=0, le=2000, description="Valeur du roll (0-2000)")
    pitch: int = Field(default=1000, ge=0, le=2000, description="Valeur du pitch (0-2000)")
    yaw: int = Field(default=1000, ge=0, le=2000, description="Valeur du yaw (0-2000)")
    aux1: int = Field(default=1000, ge=0, le=2000, description="Valeur du canal auxiliaire 1")
    aux2: int = Field(default=1000, ge=0, le=2000, description="Valeur du canal auxiliaire 2")
    aux3: int = Field(default=1000, ge=0, le=2000, description="Valeur du canal auxiliaire 3")
    aux4: int = Field(default=1000, ge=0, le=2000, description="Valeur du canal auxiliaire 4")
    aux5: int = Field(default=1000, ge=0, le=2000, description="Valeur du canal auxiliaire 5")
    aux6: int = Field(default=1000, ge=0, le=2000, description="Valeur du canal auxiliaire 6")
    aux7: int = Field(default=1000, ge=0, le=2000, description="Valeur du canal auxiliaire 7")
    aux8: int = Field(default=1000, ge=0, le=2000, description="Valeur du canal auxiliaire 8")
    aux9: int = Field(default=1000, ge=0, le=2000, description="Valeur du canal auxiliaire 9")
    aux10: int = Field(default=1000, ge=0, le=2000, description="Valeur du canal auxiliaire 10")

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'IBusChannelValues':
        """Crée une instance à partir d'un dictionnaire"""
        return cls(**data)

    def to_dict(self) -> Dict[str, Any]:
        """Convertit en dictionnaire"""
        return self.model_dump()

    def is_neutral(self) -> bool:
        """Vérifie si tous les canaux sont en position neutre"""
        return all(value == 1000 for value in [
            self.throttle, self.roll, self.pitch, self.yaw,
            self.aux1, self.aux2, self.aux3, self.aux4, self.aux5,
            self.aux6, self.aux7, self.aux8, self.aux9, self.aux10
        ])

    def is_emergency_stop(self) -> bool:
        """Vérifie si c'est un arrêt d'urgence (throttle à 0)"""
        return self.throttle == 0

    def reset_to_neutral(self) -> 'IBusChannelValues':
        """Remet tous les canaux à la position neutre"""
        return IBusChannelValues()


class IBusServerStatus(BaseModel):
    """
    Modèle Pydantic pour le statut du serveur iBus.
    
    Cette classe définit la structure standard des informations
    de statut retournées par tous les clients.
    """
    is_running: bool = Field(description="Serveur en cours d'exécution")
    ibus_active: bool = Field(description="iBus actif")
    last_command_time: Optional[float] = Field(default=None, description="Timestamp de la dernière commande")
    uptime: float = Field(description="Temps de fonctionnement en secondes")
    total_commands_sent: int = Field(description="Nombre total de commandes envoyées")
    timestamp: float = Field(default_factory=time.time, description="Timestamp de la réponse")

    def is_recent_command(self, max_age_seconds: float = 5.0) -> bool:
        """Vérifie si la dernière commande est récente"""
        if self.last_command_time is None:
            return False
        return (time.time() - self.last_command_time) <= max_age_seconds


class IBusChannelInfo(BaseModel):
    """
    Modèle Pydantic pour les informations d'un canal iBus.
    """
    name: str = Field(description="Nom du canal")
    value: int = Field(ge=0, le=2000, description="Valeur actuelle du canal")
    description: str = Field(description="Description du canal")


class IBusClientConfig(BaseModel):
    """
    Configuration commune pour tous les clients iBus.
    """
    server_url: str = Field(default="http://localhost:5000", description="URL du serveur iBus")
    timeout: float = Field(default=5.0, ge=0.1, le=60.0, description="Timeout en secondes")
    reconnect: bool = Field(default=True, description="Activer la reconnexion automatique")
    max_reconnect_attempts: int = Field(default=5, ge=1, le=20, description="Nombre max de tentatives de reconnexion")
    reconnect_delay: float = Field(default=1.0, ge=0.1, le=10.0, description="Délai entre reconnexions en secondes")
    client_type: str = Field(default="rest", description="Type de client (rest ou websocket)")


class IBusEventCallback(BaseModel):
    """
    Modèle Pydantic pour les callbacks d'événements.
    """
    event_name: str = Field(description="Nom de l'événement")
    callback: Callable = Field(description="Fonction callback")
    is_async: bool = Field(default=False, description="Callback asynchrone")


class IBusClientInterface(ABC):
    """
    Interface abstraite commune pour tous les clients iBus.
    
    Cette interface définit le contrat que doivent respecter
    tous les clients iBus (REST et WebSocket).
    """

    def __init__(self, config: IBusClientConfig):
        """
        Initialise le client iBus avec la configuration donnée.
        
        Args:
            config: Configuration du client iBus
        """
        self.config = config
        self._event_callbacks: Dict[str, List[Callable]] = {}
        self._is_connected = False
        self._connection_time: Optional[float] = None
        self._last_command_time: Optional[float] = None
        self._total_commands_sent = 0

    @property
    def is_connected(self) -> bool:
        """Vérifie si le client est connecté"""
        return self._is_connected

    @property
    def connection_time(self) -> Optional[float]:
        """Temps de connexion"""
        return self._connection_time

    @property
    def last_command_time(self) -> Optional[float]:
        """Temps de la dernière commande"""
        return self._last_command_time

    @property
    def total_commands_sent(self) -> int:
        """Nombre total de commandes envoyées"""
        return self._total_commands_sent

    @abstractmethod
    async def connect(self) -> bool:
        """
        Se connecte au serveur iBus.
        
        Returns:
            True si la connexion réussit, False sinon
        """
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        """Se déconnecte du serveur iBus"""
        pass

    @abstractmethod
    async def send_command(self, command: IBusChannelValues) -> bool:
        """
        Envoie une commande de contrôle.
        
        Args:
            command: Valeurs des canaux iBus
            
        Returns:
            True si la commande est envoyée avec succès, False sinon
        """
        pass

    @abstractmethod
    async def get_server_status(self) -> Optional[IBusServerStatus]:
        """
        Récupère le statut du serveur iBus.
        
        Returns:
            Statut du serveur ou None en cas d'erreur
        """
        pass

    @abstractmethod
    async def get_current_command(self) -> Optional[IBusChannelValues]:
        """
        Récupère la commande actuelle.
        
        Returns:
            Commande actuelle ou None en cas d'erreur
        """
        pass

    @abstractmethod
    async def reset_command(self) -> bool:
        """
        Remet tous les canaux à la position neutre.
        
        Returns:
            True si la commande est envoyée avec succès, False sinon
        """
        pass

    @abstractmethod
    async def emergency_stop(self) -> bool:
        """
        Arrêt d'urgence (throttle à 0).
        
        Returns:
            True si la commande est envoyée avec succès, False sinon
        """
        pass

    # Méthodes utilitaires communes
    async def send_throttle(self, throttle: int) -> bool:
        """
        Envoie une commande de throttle uniquement.
        
        Args:
            throttle: Valeur du throttle (0-2000)
            
        Returns:
            True si la commande est envoyée avec succès, False sinon
        """
        command = IBusChannelValues(throttle=throttle)
        return await self.send_command(command)

    async def send_roll_pitch_yaw(self, roll: int, pitch: int, yaw: int) -> bool:
        """
        Envoie des commandes de contrôle d'attitude.
        
        Args:
            roll: Valeur du roll (0-2000)
            pitch: Valeur du pitch (0-2000)
            yaw: Valeur du yaw (0-2000)
            
        Returns:
            True si la commande est envoyée avec succès, False sinon
        """
        command = IBusChannelValues(roll=roll, pitch=pitch, yaw=yaw)
        return await self.send_command(command)

    def on_event(self, event_name: str, callback: Callable) -> None:
        """
        Enregistre un callback pour un événement.
        
        Args:
            event_name: Nom de l'événement
            callback: Fonction callback à appeler
        """
        if event_name not in self._event_callbacks:
            self._event_callbacks[event_name] = []
        self._event_callbacks[event_name].append(callback)

    async def _trigger_callback(self, event_name: str, data: Any) -> None:
        """
        Déclenche les callbacks pour un événement.
        
        Args:
            event_name: Nom de l'événement
            data: Données à passer aux callbacks
        """
        if event_name in self._event_callbacks:
            for callback in self._event_callbacks[event_name]:
                try:
                    if hasattr(callback, '__call__'):
                        import asyncio
                        if asyncio.iscoroutinefunction(callback):
                            await callback(data)
                        else:
                            callback(data)
                except Exception as e:
                    # Log l'erreur mais ne pas faire échouer le système
                    print(f"Erreur dans le callback {event_name}: {e}")

    def _update_connection_status(self, connected: bool) -> None:
        """
        Met à jour le statut de connexion.
        
        Args:
            connected: État de connexion
        """
        self._is_connected = connected
        if connected:
            self._connection_time = time.time()
        else:
            self._connection_time = None

    def _update_command_sent(self) -> None:
        """Met à jour les statistiques de commandes"""
        self._last_command_time = time.time()
        self._total_commands_sent += 1

    # Méthodes de validation communes
    def validate_channel_value(self, value: int, channel_name: str = "channel") -> bool:
        """
        Valide une valeur de canal.
        
        Args:
            value: Valeur à valider
            channel_name: Nom du canal pour les messages d'erreur
            
        Returns:
            True si la valeur est valide, False sinon
        """
        if not isinstance(value, int):
            raise ValueError(f"{channel_name} doit être un entier")
        if not (0 <= value <= 2000):
            raise ValueError(f"{channel_name} doit être entre 0 et 2000, reçu: {value}")
        return True

    def validate_command(self, command: IBusChannelValues) -> bool:
        """
        Valide une commande complète.
        
        Args:
            command: Commande à valider
            
        Returns:
            True si la commande est valide, False sinon
            
        Raises:
            ValueError: Si la commande n'est pas valide
        """
        if not isinstance(command, IBusChannelValues):
            raise ValueError("La commande doit être une instance de IBusChannelValues")
        
        # Valider tous les canaux
        for field_name, field_info in command.model_fields.items():
            value = getattr(command, field_name)
            self.validate_channel_value(value, field_name)
        
        return True

    # Context manager
    async def __aenter__(self):
        """Context manager entry"""
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        await self.disconnect()


class IBusClientFactory:
    """
    Factory pour créer des clients iBus selon la configuration.
    """
    
    @staticmethod
    def create_client(config: IBusClientConfig):
        """
        Crée un client iBus selon la configuration.
        
        Args:
            config: Configuration du client
            
        Returns:
            Instance du client iBus approprié
            
        Raises:
            ValueError: Si le type de client n'est pas supporté
        """
        if config.client_type.lower() == "rest":
            from .ibus_client import IBusClient
            return IBusClient(
                base_url=config.server_url,
                timeout=config.timeout
            )
        elif config.client_type.lower() == "websocket":
            from .websocket_ibus_client import WebSocketIBusClient
            return WebSocketIBusClient(
                server_url=config.server_url,
                timeout=config.timeout,
                reconnect=config.reconnect,
                max_reconnect_attempts=config.max_reconnect_attempts,
                reconnect_delay=config.reconnect_delay
            )
        else:
            raise ValueError(f"Type de client non supporté: {config.client_type}")


# Fonctions utilitaires communes
def create_neutral_command() -> IBusChannelValues:
    """Crée une commande neutre"""
    return IBusChannelValues()


def create_emergency_stop_command() -> IBusChannelValues:
    """Crée une commande d'arrêt d'urgence"""
    return IBusChannelValues(throttle=0)


def create_test_command(throttle: int = 1500, roll: int = 1200, pitch: int = 1300, yaw: int = 1100) -> IBusChannelValues:
    """
    Crée une commande de test.
    
    Args:
        throttle: Valeur du throttle
        roll: Valeur du roll
        pitch: Valeur du pitch
        yaw: Valeur du yaw
        
    Returns:
        Commande de test
    """
    return IBusChannelValues(
        throttle=throttle,
        roll=roll,
        pitch=pitch,
        yaw=yaw
    )


