# Interface Commune iBus

## Vue d'ensemble

L'interface commune iBus permet d'utiliser de manière transparente les clients iBus REST et WebSocket dans votre application. Cette interface unifie les deux implémentations sous une même API, permettant de choisir le type de client à l'initialisation sans modifier le code d'utilisation.

## Architecture

### Classes principales

- **`IBusClientInterface`** : Interface abstraite commune
- **`IBusChannelValues`** : Modèle Pydantic pour les commandes iBus
- **`IBusServerStatus`** : Modèle Pydantic pour le statut du serveur
- **`IBusClientConfig`** : Configuration commune pour tous les clients
- **`IBusClientFactory`** : Factory pour créer le bon client selon la configuration

### Implémentations

- **`IBusClient`** : Client REST (port 5000)
- **`WebSocketIBusClient`** : Client WebSocket (port 5010)

## Utilisation

### Configuration de base

```python
from src.utils.ibus_interface import IBusClientConfig, IBusClientFactory

# Configuration pour client REST
rest_config = IBusClientConfig(
    server_url="http://localhost:5000",
    client_type="rest",
    timeout=5.0
)

# Configuration pour client WebSocket
websocket_config = IBusClientConfig(
    server_url="http://localhost:5010",
    client_type="websocket",
    timeout=10.0,
    reconnect=True,
    max_reconnect_attempts=5
)
```

### Création de client

```python
# Créer le client approprié
client = IBusClientFactory.create_client(config)

# Le code reste identique quel que soit le client
async with client:
    # Connexion automatique
    command = IBusChannelValues(throttle=1500, roll=1200)
    await client.send_command(command)
    
    # Récupération du statut
    status = await client.get_server_status()
    
    # Reset
    await client.reset_command()
    
    # Arrêt d'urgence
    await client.emergency_stop()
# Déconnexion automatique
```

### Utilisation dans l'orchestrateur

```python
from src.core.orchestrator import DroneOrchestrator

# Orchestrateur avec client REST
orchestrator_rest = DroneOrchestrator(ibus_client_type="rest")

# Orchestrateur avec client WebSocket
orchestrator_ws = DroneOrchestrator(ibus_client_type="websocket")

# Le reste du code reste identique
await orchestrator_rest.arm()
await orchestrator_rest.start_control_loop()
```

## API Commune

### Méthodes principales

```python
# Connexion/Déconnexion
await client.connect() -> bool
await client.disconnect() -> None

# Envoi de commandes
await client.send_command(command: IBusChannelValues) -> bool
await client.send_throttle(throttle: int) -> bool
await client.send_roll_pitch_yaw(roll: int, pitch: int, yaw: int) -> bool

# Contrôle
await client.reset_command() -> bool
await client.emergency_stop() -> bool

# Information
await client.get_server_status() -> Optional[IBusServerStatus]
await client.get_current_command() -> Optional[IBusChannelValues]

# Propriétés
client.is_connected: bool
client.connection_time: Optional[float]
client.last_command_time: Optional[float]
client.total_commands_sent: int
```

### Modèles Pydantic

#### IBusChannelValues

```python
command = IBusChannelValues(
    throttle=1500,  # 0-2000, 1000 = neutre
    roll=1200,      # 0-2000, 1000 = neutre
    pitch=1300,     # 0-2000, 1000 = neutre
    yaw=1100,       # 0-2000, 1000 = neutre
    aux1=1000,      # Canaux auxiliaires
    # ... aux10
)

# Méthodes utilitaires
command.is_neutral() -> bool
command.is_emergency_stop() -> bool
command.reset_to_neutral() -> IBusChannelValues
command.to_dict() -> Dict[str, int]
IBusChannelValues.from_dict(data) -> IBusChannelValues
```

#### IBusServerStatus

```python
status = IBusServerStatus(
    is_running=True,
    ibus_active=True,
    last_command_time=1234567890.0,
    uptime=3600.0,
    total_commands_sent=150
)

# Méthodes utilitaires
status.is_recent_command(max_age_seconds=5.0) -> bool
```

## Fonctions utilitaires

```python
from src.utils.ibus_interface import (
    create_neutral_command,
    create_emergency_stop_command,
    create_test_command
)

# Créer des commandes prédéfinies
neutral = create_neutral_command()
emergency = create_emergency_stop_command()
test = create_test_command(throttle=1500, roll=1200)
```

## Gestion des événements

```python
# Enregistrer des callbacks
def on_connected(data):
    print("Connecté au serveur")

def on_disconnected(data):
    print("Déconnecté du serveur")

client.on_event('connected', on_connected)
client.on_event('disconnected', on_disconnected)
```

## Validation

```python
# Validation automatique des valeurs
try:
    command = IBusChannelValues(throttle=2500)  # Valeur invalide
except ValueError as e:
    print(f"Erreur de validation: {e}")

# Validation manuelle
client.validate_channel_value(1500)  # True
client.validate_command(command)     # True
```

## Avantages

### 1. **Code unifié**
- Même API pour REST et WebSocket
- Pas de duplication de code
- Facile à maintenir

### 2. **Choix flexible**
- Sélection du client à l'initialisation
- Changement facile entre les implémentations
- Configuration centralisée

### 3. **Type safety**
- Modèles Pydantic pour la validation
- Type hints complets
- Validation automatique

### 4. **Extensibilité**
- Interface facilement extensible
- Nouveaux clients facilement ajoutables
- Factory pattern pour la création

### 5. **Robustesse**
- Gestion d'erreurs commune
- Reconnexion automatique
- Callbacks d'événements

## Comparaison des clients

| Fonctionnalité | REST | WebSocket |
|----------------|------|-----------|
| **Port** | 5000 | 5010 |
| **Protocole** | HTTP | Socket.IO |
| **Latence** | Plus élevée | Plus faible |
| **Reconnexion** | Manuelle | Automatique |
| **Événements** | Polling | Temps réel |
| **Fiabilité** | Bonne | Excellente |
| **Complexité** | Simple | Modérée |

## Exemples d'utilisation

### Exemple 1 : Contrôle basique

```python
import asyncio
from src.utils.ibus_interface import IBusClientConfig, IBusClientFactory, IBusChannelValues

async def basic_control():
    config = IBusClientConfig(client_type="websocket")
    client = IBusClientFactory.create_client(config)
    
    async with client:
        # Décollage
        await client.send_command(IBusChannelValues(throttle=1500))
        await asyncio.sleep(2)
        
        # Vol stationnaire
        await client.send_command(IBusChannelValues(throttle=1500, roll=1000, pitch=1000))
        await asyncio.sleep(2)
        
        # Atterrissage
        await client.send_command(IBusChannelValues(throttle=1000))
        await asyncio.sleep(2)
        
        # Arrêt d'urgence
        await client.emergency_stop()

asyncio.run(basic_control())
```

### Exemple 2 : Monitoring

```python
async def monitor_drone():
    config = IBusClientConfig(client_type="rest")
    client = IBusClientFactory.create_client(config)
    
    async with client:
        while True:
            status = await client.get_server_status()
            if status:
                print(f"Statut: {'✅' if status.is_running else '❌'}")
                print(f"Commandes: {status.total_commands_sent}")
                print(f"Uptime: {status.uptime:.1f}s")
            
            await asyncio.sleep(1)

asyncio.run(monitor_drone())
```

### Exemple 3 : Orchestrateur

```python
from src.core.orchestrator import DroneOrchestrator

async def run_orchestrator():
    # Choisir le type de client
    client_type = "websocket"  # ou "rest"
    
    orchestrator = DroneOrchestrator(
        target_position=(0.0, 0.0, 1.0),
        ibus_client_type=client_type
    )
    
    try:
        await orchestrator.arm()
        await orchestrator.start_control_loop()
    except KeyboardInterrupt:
        await orchestrator.stop_control_loop()
    finally:
        await orchestrator.disarm()

asyncio.run(run_orchestrator())
```

## Tests

### Tests unitaires

```bash
# Exécuter tous les tests
python -m pytest tests/test_ibus_interface.py -v

# Test spécifique
python -m pytest tests/test_ibus_interface.py::TestIBusChannelValues -v
```

### Test rapide

```bash
# Script de test rapide
python scripts/test_ibus_interface.py
```

### Démonstration

```bash
# Démonstration complète
python examples/ibus_interface_demo.py
```

## Dépannage

### Problèmes courants

1. **Erreur de connexion**
   - Vérifier que le serveur correspondant est démarré
   - Vérifier l'URL et le port
   - Vérifier les dépendances

2. **Erreur de validation**
   - Vérifier que les valeurs sont entre 0 et 2000
   - Utiliser les modèles Pydantic pour la validation

3. **Erreur d'import**
   - Vérifier que les dépendances sont installées
   - Vérifier le PYTHONPATH

### Logs

```python
import logging
logging.basicConfig(level=logging.DEBUG)

# Les clients loggent automatiquement leurs actions
```

## Conclusion

L'interface commune iBus offre une solution élégante pour unifier les clients REST et WebSocket. Elle permet de choisir le client approprié selon les besoins tout en gardant un code unifié et maintenable.

**Points clés :**
- ✅ Code unifié pour REST et WebSocket
- ✅ Choix du client à l'initialisation
- ✅ Validation automatique avec Pydantic
- ✅ Gestion d'erreurs robuste
- ✅ Extensible et maintenable


