# 📡 Client WebSocket iBus

Ce nouveau client iBus utilise WebSocket avec Socket.IO pour une communication temps réel plus fiable que les requêtes HTTP traditionnelles.

## 🚀 Fonctionnalités

- **Communication temps réel** : WebSocket pour une latence minimale
- **Reconnexion automatique** : Gestion robuste des déconnexions
- **Événements en temps réel** : Callbacks pour tous les événements serveur
- **Interface synchrone et asynchrone** : Compatible avec tous les cas d'usage
- **Gestion d'erreurs avancée** : Retry automatique et fallback
- **Interface web moderne** : Interface utilisateur intuitive

## 📋 Prérequis

```bash
pip install python-socketio aiohttp
```

## 🔧 Installation

Le client WebSocket iBus est inclus dans le projet. Assurez-vous que le serveur WebSocket iBus est démarré sur le port 5010.

## 🚀 Démarrage rapide

### 1. Démarrer le serveur WebSocket iBus

```bash
cd src/ibus_server
python start_websocket_server.py
```

Le serveur démarre sur `http://localhost:5010`

### 2. Utilisation basique (asynchrone)

```python
import asyncio
from src.utils.websocket_ibus_client import WebSocketIBusClient
from src.utils.ibus_client import IBusChannelValues

async def main():
    async with WebSocketIBusClient() as client:
        # Envoyer une commande
        command = IBusChannelValues(throttle=1500, roll=1200, pitch=1300, yaw=1100)
        await client.send_command(command)

        # Reset
        await client.reset_command()

        # Arrêt d'urgence
        await client.emergency_stop()

asyncio.run(main())
```

### 3. Utilisation synchrone

```python
from src.utils.websocket_ibus_client import WebSocketIBusClientSync
from src.utils.ibus_client import IBusChannelValues

with WebSocketIBusClientSync() as client:
    # Envoyer une commande
    command = IBusChannelValues(throttle=1500, roll=1200, pitch=1300, yaw=1100)
    client.send_command(command)

    # Reset
    client.reset_command()

    # Arrêt d'urgence
    client.emergency_stop()
```

## 📡 Événements disponibles

### Événements de connexion

- `connected` : Connexion établie
- `disconnected` : Déconnexion
- `connect_error` : Erreur de connexion
- `reconnected` : Reconnexion réussie
- `reconnect_error` : Erreur de reconnexion
- `reconnect_failed` : Échec de reconnexion

### Événements de commande

- `command_updated` : Commande mise à jour par le serveur
- `command_update_confirmed` : Confirmation de mise à jour
- `reset_confirmed` : Confirmation de reset
- `emergency_stop_confirmed` : Confirmation d'arrêt d'urgence

### Événements système

- `status_response` : Réponse de statut du serveur
- `error_occurred` : Erreur du serveur
- `client_connected` : Nouveau client connecté
- `client_disconnected` : Client déconnecté

## 🎯 Exemples d'utilisation

### Exemple avec callbacks

```python
import asyncio
from src.utils.websocket_ibus_client import WebSocketIBusClient

async def on_connected(data):
    print(f"Connecté: {data['message']}")

async def on_command_updated(data):
    command = data['command']
    print(f"Commande: Throttle={command['throttle']}")

async def on_error(data):
    print(f"Erreur: {data['error']} - {data['message']}")

async def main():
    client = WebSocketIBusClient()

    # Enregistrer les callbacks
    client.on_event('connected', on_connected)
    client.on_event('command_updated', on_command_updated)
    client.on_event('error_occurred', on_error)

    # Connexion
    await client.connect()

    # Envoyer des commandes
    await client.send_throttle(1500)
    await client.send_roll_pitch_yaw(1200, 1300, 1100)

    # Attendre les événements
    await asyncio.sleep(5)

    # Déconnexion
    await client.disconnect()

asyncio.run(main())
```

### Exemple de contrôle en temps réel

```python
import asyncio
import time
from src.utils.websocket_ibus_client import WebSocketIBusClient

async def real_time_control():
    async with WebSocketIBusClient() as client:
        # Simulation de contrôle en temps réel
        for i in range(100):
            throttle = 1000 + int(500 * (1 + (i % 20) / 20))
            await client.send_throttle(throttle)
            await asyncio.sleep(0.1)  # 10Hz

asyncio.run(real_time_control())
```

### Exemple de gestion d'erreurs

```python
import asyncio
from src.utils.websocket_ibus_client import WebSocketIBusClient

async def robust_control():
    client = WebSocketIBusClient(
        reconnect=True,
        max_reconnect_attempts=10,
        reconnect_delay=2.0
    )

    # Callback pour les erreurs
    async def on_error(data):
        print(f"Erreur détectée: {data['error']}")
        # Logique de récupération ici

    client.on_event('error_occurred', on_error)

    try:
        await client.connect()

        # Attendre que la connexion soit stable
        await client.wait_for_connection(timeout=10.0)

        # Envoyer des commandes
        await client.send_command(IBusChannelValues(throttle=1500))

    except Exception as e:
        print(f"Erreur: {e}")
    finally:
        await client.disconnect()

asyncio.run(robust_control())
```

## 🌐 Interface Web

Une interface web moderne est disponible dans `examples/websocket_ibus_web_interface.html`.

### Utilisation de l'interface web

1. Ouvrez le fichier `websocket_ibus_web_interface.html` dans votre navigateur
2. Cliquez sur "Connexion" pour vous connecter au serveur
3. Utilisez les sliders pour contrôler le drone
4. Cliquez sur "Envoyer Commande" pour envoyer les valeurs
5. Utilisez les boutons de sécurité (Reset, Arrêt d'urgence)

### Fonctionnalités de l'interface web

- **Contrôles en temps réel** : Sliders pour throttle, roll, pitch, yaw
- **Statut de connexion** : Indicateur visuel de l'état de connexion
- **Logs en temps réel** : Messages d'événements avec horodatage
- **Statistiques** : Temps de connexion, commandes envoyées, etc.
- **Boutons de sécurité** : Reset et arrêt d'urgence
- **Design responsive** : Compatible mobile et desktop

## 🧪 Tests

Exécuter les tests du client WebSocket :

```bash
cd tests
python -m pytest test_websocket_ibus_client.py -v
```

## 📊 Démonstration

Exécuter la démonstration complète :

```bash
cd examples
python websocket_ibus_demo.py
```

La démonstration inclut :

- Test de connexion
- Contrôle de base
- Contrôle avancé
- Fonctionnalités de sécurité
- Test de performance
- Contrôle en temps réel

## 🔧 Configuration avancée

### Paramètres du client

```python
client = WebSocketIBusClient(
    server_url="http://localhost:5010",
    timeout=10.0,
    reconnect=True,
    max_reconnect_attempts=5,
    reconnect_delay=1.0
)
```

### Paramètres du serveur

```python
server = WebSocketIBusServer(
    host="0.0.0.0",
    port=5010,
    ibus_server_url="http://localhost:5000",
    debug=False
)
```

## 🚨 Bonnes pratiques

### 1. Gestion des erreurs

```python
# Toujours gérer les erreurs de connexion
try:
    await client.connect()
except Exception as e:
    print(f"Erreur de connexion: {e}")
```

### 2. Callbacks robustes

```python
async def safe_callback(data):
    try:
        # Votre logique ici
        process_data(data)
    except Exception as e:
        print(f"Erreur dans le callback: {e}")

client.on_event('command_updated', safe_callback)
```

### 3. Gestion de la reconnexion

```python
# Utiliser wait_for_connection pour s'assurer de la connexion
await client.wait_for_connection(timeout=10.0)
if not client.is_connected():
    raise Exception("Impossible de se connecter")
```

### 4. Performance

```python
# Éviter l'envoi trop fréquent de commandes
await asyncio.sleep(0.01)  # Minimum 100Hz
```

## 🔍 Dépannage

### Problèmes de connexion

1. Vérifiez que le serveur WebSocket iBus est démarré sur le port 5010
2. Vérifiez les logs du serveur pour les erreurs
3. Testez la connexion avec l'interface web

### Problèmes de performance

1. Réduisez la fréquence d'envoi des commandes
2. Vérifiez la latence réseau
3. Utilisez la reconnexion automatique

### Problèmes de compatibilité

1. Vérifiez que python-socketio est installé
2. Vérifiez la version de Python (3.7+)
3. Vérifiez les dépendances

## 📚 API Reference

### WebSocketIBusClient

#### Méthodes principales

- `connect()` : Se connecte au serveur
- `disconnect()` : Se déconnecte du serveur
- `send_command(command)` : Envoie une commande
- `send_throttle(throttle)` : Envoie une commande de throttle
- `send_roll_pitch_yaw(roll, pitch, yaw)` : Envoie des commandes d'attitude
- `reset_command()` : Remet à zéro les commandes
- `emergency_stop()` : Arrêt d'urgence
- `get_status()` : Demande le statut du serveur

#### Méthodes utilitaires

- `is_connected()` : Vérifie la connexion
- `get_connection_status()` : Récupère le statut de connexion
- `wait_for_connection(timeout)` : Attend la connexion
- `on_event(event, callback)` : Enregistre un callback

### WebSocketIBusClientSync

Version synchrone avec les mêmes méthodes (sans `await`).

## 🎉 Conclusion

Le client WebSocket iBus offre une communication temps réel robuste et performante pour le contrôle de drones. Il est compatible avec l'API REST existante tout en offrant des performances supérieures pour les applications temps réel.

Pour plus d'informations, consultez les exemples et tests inclus dans le projet.
