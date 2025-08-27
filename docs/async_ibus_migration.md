# Migration vers le Client iBus Asynchrone

## Vue d'ensemble

Le client iBus a été converti en version asynchrone pour améliorer les performances et permettre une meilleure gestion des requêtes concurrentes. La version asynchrone utilise `aiohttp` au lieu de `requests`.

## Changements principaux

### 1. Nouvelle classe asynchrone : `AsyncIBusClient`

```python
from utils.ibus_client import AsyncIBusClient

# Utilisation avec context manager (recommandé)
async with AsyncIBusClient(base_url="http://localhost:5000") as client:
    status = await client.get_server_status()
    await client.set_throttle(1500)
```

### 2. Toutes les méthodes sont maintenant des coroutines

**Avant (synchrone) :**

```python
client = IBusClient()
status = client.get_server_status()
client.set_throttle(1500)
```

**Après (asynchrone) :**

```python
async with AsyncIBusClient() as client:
    status = await client.get_server_status()
    await client.set_throttle(1500)
```

### 3. Gestion de session asynchrone

```python
# Démarrage manuel de la session
client = AsyncIBusClient()
await client.start()

# ... utilisation ...

# Fermeture manuelle
await client.close()

# Ou utilisation avec context manager (recommandé)
async with AsyncIBusClient() as client:
    # ... utilisation automatique ...
```

## Compatibilité

### Interface synchrone maintenue

La classe `IBusClient` originale est maintenue pour la compatibilité. Elle encapsule `AsyncIBusClient` et exécute les coroutines de manière synchrone :

```python
# Fonctionne toujours (mais moins performant)
client = IBusClient()
status = client.get_server_status()  # Bloque jusqu'à la réponse
```

### Migration recommandée

Pour de meilleures performances, migrez vers l'interface asynchrone :

```python
# Avant
def control_loop():
    client = IBusClient()
    while running:
        client.set_throttle(throttle_val)
        time.sleep(0.01)

# Après
async def control_loop():
    async with AsyncIBusClient() as client:
        while running:
            await client.set_throttle(throttle_val)
            await asyncio.sleep(0.01)
```

## Avantages de la version asynchrone

### 1. Performance améliorée

- Gestion non-bloquante des requêtes HTTP
- Possibilité d'envoyer plusieurs commandes en parallèle
- Meilleure utilisation des ressources réseau

### 2. Concurrence

```python
async def send_multiple_commands():
    async with AsyncIBusClient() as client:
        # Envoi concurrent de plusieurs commandes
        tasks = [
            client.set_throttle(1500),
            client.set_roll(1100),
            client.set_pitch(900)
        ]
        await asyncio.gather(*tasks)
```

### 3. Gestion d'erreurs améliorée

```python
try:
    async with AsyncIBusClient() as client:
        await client.set_throttle(1500)
except aiohttp.ClientError as e:
    print(f"Erreur réseau: {e}")
except Exception as e:
    print(f"Erreur inattendue: {e}")
```

## Exemples d'utilisation

### Boucle de contrôle à haute fréquence

```python
async def high_frequency_control():
    async with AsyncIBusClient() as client:
        while True:
            # Lecture de l'état
            status = await client.get_server_status()

            # Calcul de la commande
            command = compute_command(status)

            # Envoi de la commande
            await client.update_control_command(command)

            # Attente non-bloquante
            await asyncio.sleep(0.01)  # 100 Hz
```

### Gestion de plusieurs drones

```python
async def control_multiple_drones():
    clients = [
        AsyncIBusClient(base_url=f"http://drone{i}:5000")
        for i in range(3)
    ]

    # Démarrage de toutes les sessions
    for client in clients:
        await client.start()

    try:
        # Contrôle concurrent
        tasks = [
            control_drone(client, i)
            for i, client in enumerate(clients)
        ]
        await asyncio.gather(*tasks)
    finally:
        # Fermeture de toutes les sessions
        for client in clients:
            await client.close()
```

## Dépendances

### Installation

```bash
pip install aiohttp
```

### Versions minimales

- Python 3.7+ (pour `asyncio.run()`)
- aiohttp 3.0+

## Tests et validation

### Démonstration

```bash
# Test complet
python examples/async_ibus_demo.py

# Test spécifique
python examples/async_ibus_demo.py --demo concurrent
python examples/async_ibus_demo.py --demo performance
```

### Validation des performances

La version asynchrone devrait permettre d'envoyer plus de commandes par seconde, particulièrement lors de l'envoi de commandes concurrentes.

## Dépannage

### Erreurs courantes

1. **"Session non initialisée"**

   ```python
   # ❌ Incorrect
   client = AsyncIBusClient()
   await client.set_throttle(1500)

   # ✅ Correct
   async with AsyncIBusClient() as client:
       await client.set_throttle(1500)
   ```

2. **"Event loop is closed"**

   ```python
   # Utilisez asyncio.run() pour la fonction principale
   if __name__ == "__main__":
       asyncio.run(main())
   ```

3. **Requêtes bloquantes**

   ```python
   # ❌ Bloque l'event loop
   time.sleep(0.01)

   # ✅ Non-bloquant
   await asyncio.sleep(0.01)
   ```

### Support

Pour toute question ou problème, consultez :

- La documentation d'aiohttp
- Les exemples dans `examples/async_ibus_demo.py`
- Les tests dans le dossier `tests/`
