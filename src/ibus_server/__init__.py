"""
Module serveur WebSocket iBus.

Ce module contient le serveur WebSocket iBus qui expose les fonctionnalités
iBus via WebSocket pour une communication temps réel plus fiable.
"""

from .websocket_server import WebSocketIBusServer

__all__ = ['WebSocketIBusServer']
