# Scripts de Test pour l'Interface WebSocket iBus

## Vue d'ensemble

Cette collection de scripts de test permet de vérifier le bon fonctionnement de l'interface WebSocket iBus sous tous les angles :

- **Serveur WebSocket** : Test de la connectivité et des événements
- **Client WebSocket** : Test de toutes les fonctionnalités du client
- **Interface commune** : Test de l'intégration avec l'interface abstraite
- **Performance** : Test de la vitesse et de la fiabilité

## Scripts disponibles

### 1. `test_websocket_server.py`

**Test du serveur WebSocket iBus**

Teste la connectivité et les événements du serveur WebSocket iBus.

```bash
python scripts/test_websocket_server.py
```

**Fonctionnalités testées :**

- ✅ Connexion au serveur WebSocket
- ✅ Événements de commande (`update_command`)
- ✅ Événements de reset (`reset_command`)
- ✅ Événements d'arrêt d'urgence (`emergency_stop`)
- ✅ Événements de statut (`get_status`)
- ✅ Déconnexion propre

**Prérequis :**

- Serveur WebSocket iBus démarré sur le port 5010

### 2. `test_websocket_quick.py`

**Test rapide de l'interface WebSocket**

Test rapide et basique du client WebSocket iBus.

```bash
python scripts/test_websocket_quick.py
```

**Fonctionnalités testées :**

- ✅ Création du client WebSocket
- ✅ Connexion/Déconnexion
- ✅ Envoi de commandes (complète, throttle, RPY)
- ✅ Reset et arrêt d'urgence
- ✅ Récupération du statut et de la commande actuelle
- ✅ Interface commune via factory
- ✅ Context manager
- ✅ Callbacks d'événements
- ✅ Validation de commandes
- ✅ Test de performance (10 commandes)

**Durée :** ~30 secondes

### 3. `test_websocket_interface.py`

**Test complet de l'interface WebSocket**

Test exhaustif de toutes les fonctionnalités du client WebSocket iBus.

```bash
python scripts/test_websocket_interface.py
```

**Fonctionnalités testées :**

- ✅ Connexion basique
- ✅ Envoi de commandes détaillé
- ✅ Callbacks d'événements avancés
- ✅ Reconnexion automatique
- ✅ Context manager
- ✅ Compatibilité avec l'interface commune
- ✅ Client synchrone
- ✅ Gestion d'erreurs
- ✅ Test de performance (50 commandes)

**Durée :** ~2-3 minutes

### 4. `test_websocket_suite.py`

**Suite de tests complète**

Exécute tous les tests dans l'ordre optimal.

```bash
python scripts/test_websocket_suite.py
```

**Séquence d'exécution :**

1. Test du serveur WebSocket
2. Test rapide de l'interface
3. Test complet de l'interface

**Durée totale :** ~3-4 minutes

## Utilisation

### Test rapide (recommandé pour débuter)

```bash
python scripts/test_websocket_quick.py
```

### Test complet (pour validation complète)

```bash
python scripts/test_websocket_suite.py
```

### Test spécifique

```bash
# Test du serveur uniquement
python scripts/test_websocket_server.py

# Test de l'interface uniquement
python scripts/test_websocket_interface.py
```

## Configuration

### Serveur WebSocket iBus

Le serveur WebSocket iBus doit être démarré sur le port 5010 :

```bash
# Démarrer le serveur WebSocket iBus
python src/ibus_server/start_websocket_server.py
```

### URL du serveur

Par défaut, les tests utilisent `http://localhost:5010`. Pour changer :

```bash
python scripts/test_websocket_server.py --server-url http://localhost:5010
python scripts/test_websocket_quick.py --server-url http://localhost:5010
python scripts/test_websocket_interface.py --server-url http://localhost:5010
```

## Interprétation des résultats

### ✅ Tests réussis

```
🎉 Tous les tests sont passés !
✅ L'interface WebSocket iBus fonctionne parfaitement
🚀 Prêt pour la production
```

### ❌ Tests échoués

```
🔧 Certains tests ont échoué
📋 Vérifiez les erreurs ci-dessus
🛠️ Corrigez les problèmes avant utilisation
```

### Problèmes courants

#### 1. **Serveur WebSocket non démarré**

```
❌ Connexion au serveur échouée
💡 Solution: Démarrer le serveur WebSocket iBus
```

#### 2. **Port occupé**

```
❌ Erreur de connexion: [Errno 10048] Only one usage
💡 Solution: Vérifier qu'aucun autre processus n'utilise le port 5010
```

#### 3. **Dépendances manquantes**

```
❌ ModuleNotFoundError: No module named 'socketio'
💡 Solution: pip install python-socketio
```

## Exemples de sortie

### Test rapide réussi

```
🚁 Test rapide de l'interface WebSocket iBus
==================================================

1. 🔧 Création du client WebSocket...
✅ Création client: Client WebSocket créé

2. 🔌 Test de connexion...
✅ Connexion: Connecté

3. 🎮 Test d'envoi de commande...
✅ Envoi commande: Commande envoyée

...

📊 RÉSUMÉ DU TEST RAPIDE
==================================================
📈 Tests exécutés: 15
✅ Tests réussis: 15
❌ Tests échoués: 0
📊 Taux de réussite: 100.0%

🎉 Tous les tests sont passés !
✅ L'interface WebSocket iBus fonctionne parfaitement
```

### Test du serveur réussi

```
🚁 Test du Serveur WebSocket iBus
============================================================
🌐 Serveur WebSocket: http://localhost:5010
⏰ Début des tests: 14:30:15

🔌 Test de connexion au serveur WebSocket...
📡 Événement serveur: connect - Connecté au serveur
✅ Connexion au serveur réussie

🎮 Test des événements de commande...
📤 Commande envoyée au serveur
📡 Événement serveur: command_confirmed - {'throttle': 1500, 'roll': 1200}
✅ 1 événement(s) de commande reçu(s)

...

📊 RÉSUMÉ DES TESTS SERVEUR WEBSOCKET
============================================================
📈 Tests exécutés: 6
✅ Tests réussis: 6
❌ Tests échoués: 0
📊 Taux de réussite: 100.0%

🎉 Tous les tests sont passés !
✅ Le serveur WebSocket iBus fonctionne parfaitement
```

## Intégration avec l'orchestrateur

Une fois les tests passés, l'orchestrateur peut utiliser WebSocket :

```python
from src.core.orchestrator import DroneOrchestrator

# Orchestrateur avec WebSocket par défaut
orchestrator = DroneOrchestrator(ibus_client_type="websocket")

# Ou via l'API
curl -X POST "http://localhost:5001/api/start" \
  -H "Content-Type: application/json" \
  -d '{"ibus_client_type": "websocket"}'
```

## Dépannage

### Logs détaillés

Pour plus de détails, activez les logs :

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Test manuel

Pour tester manuellement la connexion :

```python
import asyncio
from src.utils.websocket_ibus_client import WebSocketIBusClient

async def test_manual():
    client = WebSocketIBusClient()
    await client.connect()
    print(f"Connecté: {client.is_connected}")
    await client.disconnect()

asyncio.run(test_manual())
```

## Conclusion

Ces scripts de test garantissent que l'interface WebSocket iBus fonctionne correctement avant utilisation en production. Ils couvrent tous les aspects : connectivité, fonctionnalités, performance et intégration.

**Recommandation :** Exécutez `test_websocket_suite.py` avant chaque déploiement pour une validation complète.


