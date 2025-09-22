# Modifications de l'API pour utiliser WebSocket par défaut

## Résumé des changements

L'API `async_app.py` a été modifiée pour utiliser le client WebSocket iBus par défaut au lieu du client REST, tout en gardant la possibilité de choisir le type de client.

## Modifications apportées

### 1. **Modèle de requête StartRequest**

```python
class StartRequest(BaseModel):
    # ... autres champs ...
    ibus_client_type: str = "websocket"  # WebSocket par défaut
```

### 2. **Configuration par défaut**

```python
DEFAULT_CONFIG = {
    # ... autres paramètres ...
    "ibus_client_type": "websocket"  # WebSocket par défaut
}
```

### 3. **Création de l'orchestrateur**

```python
# L'orchestrateur utilise maintenant le paramètre ibus_client_type
orchestrator = DroneOrchestrator(
    # ... autres paramètres ...
    ibus_client_type=request.ibus_client_type
)
```

### 4. **Nouveaux endpoints**

#### `/api/ibus_client_types` (GET)

Récupère la liste des types de clients iBus disponibles :

```json
{
  "success": true,
  "available_types": [
    {
      "type": "rest",
      "name": "REST Client",
      "description": "Client HTTP REST (port 5000)",
      "features": ["Simple", "HTTP", "Polling"]
    },
    {
      "type": "websocket",
      "name": "WebSocket Client",
      "description": "Client WebSocket Socket.IO (port 5010)",
      "features": ["Temps réel", "Socket.IO", "Reconnexion automatique"]
    }
  ],
  "default_type": "websocket"
}
```

#### `/api/ibus_client_info` (GET)

Récupère les informations du client iBus actuel :

```json
{
  "success": true,
  "ibus_client_info": {
    "client_type": "websocket",
    "server_url": "http://localhost:5010",
    "is_connected": true,
    "connection_time": 1234567890.0,
    "last_command_time": 1234567890.0,
    "total_commands_sent": 150
  }
}
```

#### `/api/set_ibus_client_type` (POST)

Change le type de client iBus à la volée :

```json
{
  "ibus_client_type": "websocket" // ou "rest"
}
```

### 5. **État de l'API enrichi**

L'endpoint `/api/status` inclut maintenant :

```json
{
  "status": "running",
  "armed": true,
  "target_position": [0.0, 0.0, 1.0],
  "target_yaw": 0.0,
  "loop_count": 1500,
  "uptime": 15.5,
  "ibus_client_type": "websocket",
  "ibus_server_url": "http://localhost:5010",
  "ibus_connected": true
}
```

## Utilisation

### Démarrage avec WebSocket (par défaut)

```bash
curl -X POST "http://localhost:5001/api/start" \
  -H "Content-Type: application/json" \
  -d '{
    "target_position": [0.0, 0.0, 1.0],
    "target_yaw": 0.0,
    "mass": 1.0,
    "ibus_client_type": "websocket"
  }'
```

### Démarrage avec REST

```bash
curl -X POST "http://localhost:5001/api/start" \
  -H "Content-Type: application/json" \
  -d '{
    "target_position": [0.0, 0.0, 1.0],
    "target_yaw": 0.0,
    "mass": 1.0,
    "ibus_client_type": "rest"
  }'
```

### Changement de type de client à la volée

```bash
# Passer à REST
curl -X POST "http://localhost:5001/api/set_ibus_client_type" \
  -H "Content-Type: application/json" \
  -d '{"ibus_client_type": "rest"}'

# Revenir à WebSocket
curl -X POST "http://localhost:5001/api/set_ibus_client_type" \
  -H "Content-Type: application/json" \
  -d '{"ibus_client_type": "websocket"}'
```

### Récupération des informations

```bash
# Types disponibles
curl "http://localhost:5001/api/ibus_client_types"

# Informations du client actuel
curl "http://localhost:5001/api/ibus_client_info"

# État complet
curl "http://localhost:5001/api/status"
```

## Avantages

### 1. **WebSocket par défaut**

- Communication temps réel plus fiable
- Reconnexion automatique
- Latence réduite
- Meilleure performance

### 2. **Flexibilité**

- Choix du client à l'initialisation
- Changement à la volée sans redémarrage
- Fallback vers REST si nécessaire

### 3. **Monitoring**

- Informations détaillées sur le client iBus
- État de connexion en temps réel
- Statistiques de commandes

### 4. **Compatibilité**

- API rétrocompatible
- Paramètres optionnels
- Valeurs par défaut intelligentes

## Configuration des ports

- **API Orchestrateur** : `http://localhost:5001`
- **Serveur iBus REST** : `http://localhost:5000`
- **Serveur iBus WebSocket** : `http://localhost:5010`

## Test

Un script de test est disponible pour vérifier le fonctionnement :

```bash
python scripts/test_api_websocket_default.py
```

Ce script teste :

- ✅ WebSocket par défaut
- ✅ Changement de type de client
- ✅ Informations du client iBus
- ✅ État de l'API
- ✅ Fonctionnement complet

## Conclusion

L'API utilise maintenant WebSocket par défaut pour une communication iBus plus fiable, tout en gardant la flexibilité de choisir le type de client selon les besoins. L'interface commune permet une transition transparente entre les deux implémentations.


