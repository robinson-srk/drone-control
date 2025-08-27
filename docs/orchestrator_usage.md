# Guide d'utilisation de l'Orchestrateur de Drone

## Vue d'ensemble

L'`DroneOrchestrator` est un système de contrôle asynchrone qui coordonne tous les composants nécessaires au contrôle d'un drone :

- **Caméra T265** : Fournit la position et l'orientation en temps réel
- **Contrôleur robuste** : Calcule les commandes de contrôle avec estimation d'offset
- **Mapper iBus** : Convertit les commandes en format iBus
- **Client iBus** : Envoie les commandes au serveur de contrôle

## Fonctionnalités principales

### 🎯 Contrôle de position

- Position cible 3D (x, y, z) configurable
- Yaw cible configurable
- Boucle de contrôle à haute fréquence (100Hz par défaut)

### 🔓 Système d'armement

- Mode armé/désarmé pour la sécurité
- Commandes neutres en mode désarmé
- Contrôle actif en mode armé

### 🚀 Performance asynchrone

- Gestion non-bloquante des composants
- Support des context managers
- Gestion d'erreurs robuste

## Utilisation de base

### Initialisation

```python
from src.core.orchestrator import DroneOrchestrator

# Création avec paramètres par défaut
orchestrator = DroneOrchestrator(
    target_position=(0.0, 0.0, 1.0),  # 1m au-dessus de (0,0,0)
    target_yaw=0.0,                     # Yaw à 0°
    mass=1.0,                           # Masse de 1kg
    loop_rate_hz=100.0,                 # Boucle à 100Hz
    enable_offset_estimation=True       # Estimation d'offset activée
)
```

### Démarrage et arrêt

```python
# Démarrage manuel
await orchestrator.start()

# ... utilisation ...

# Arrêt manuel
await orchestrator.stop()

# Ou utilisation avec context manager (recommandé)
async with DroneOrchestrator() as orchestrator:
    # ... utilisation automatique ...
```

### Contrôle de vol

```python
# Armer le drone
orchestrator.arm()

# Vérifier l'état d'armement
if orchestrator.is_armed():
    print("Drone prêt au vol")

# Désarmer le drone
orchestrator.disarm()
```

### Changement de cibles

```python
# Nouvelle position cible
orchestrator.set_target_position(1.0, 0.0, 2.0)  # 1m avant, 2m de hauteur

# Nouveau yaw cible
orchestrator.set_target_yaw(np.pi/2)  # 90°
```

## Exemples d'utilisation

### Contrôle simple

```python
async def simple_control():
    async with DroneOrchestrator() as orchestrator:
        # Démarrer
        await orchestrator.start()

        # Armer et voler
        orchestrator.arm()
        await asyncio.sleep(10.0)  # Voler pendant 10 secondes

        # Désarmer
        orchestrator.disarm()

# Exécution
asyncio.run(simple_control())
```

### Séquence de positions

```python
async def position_sequence():
    async with DroneOrchestrator() as orchestrator:
        await orchestrator.start()
        orchestrator.arm()

        # Séquence de positions
        positions = [
            (0.0, 0.0, 1.0),    # Centre
            (1.0, 0.0, 1.0),    # Avant
            (0.0, 1.0, 1.0),    # Droite
            (0.0, 0.0, 1.0),    # Retour au centre
        ]

        for pos in positions:
            orchestrator.set_target_position(*pos)
            await asyncio.sleep(5.0)  # 5 secondes par position

        orchestrator.disarm()

asyncio.run(position_sequence())
```

### Contrôle en temps réel

```python
async def real_time_control():
    async with DroneOrchestrator() as orchestrator:
        await orchestrator.start()
        orchestrator.arm()

        try:
            while True:
                # Logique de contrôle personnalisée
                current_time = time.time()

                # Mouvement circulaire
                radius = 1.0
                x = radius * np.cos(current_time)
                y = radius * np.sin(current_time)
                z = 1.0 + 0.5 * np.sin(current_time * 2)

                orchestrator.set_target_position(x, y, z)
                await asyncio.sleep(0.1)  # 10Hz

        except KeyboardInterrupt:
            orchestrator.disarm()

asyncio.run(real_time_control())
```

## Tests et simulation

### Mode simulation

Pour tester sans matériel, utilisez les composants simulés :

```python
from examples.orchestrator_demo import SimulatedT265, SimulatedIBusClient

# Créer l'orchestrateur
orchestrator = DroneOrchestrator(loop_rate_hz=10.0)

# Remplacer par les composants simulés
orchestrator.t265 = SimulatedT265()
orchestrator.ibus_client = SimulatedIBusClient()

# Utilisation normale
async with orchestrator:
    orchestrator.arm()
    await asyncio.sleep(5.0)
    orchestrator.disarm()
```

### Tests automatisés

```bash
# Exécuter tous les tests
pytest tests/test_orchestrator.py -v

# Test spécifique
pytest tests/test_orchestrator.py::TestDroneOrchestrator::test_arm_disarm -v
```

## Configuration avancée

### Paramètres du contrôleur

```python
# Contrôleur personnalisé
from src.core.controllers_robust_offsets import DroneControllerRobust

controller = DroneControllerRobust(
    mass=1.5,                    # Masse différente
    enable_offset_estimation=False  # Désactiver l'estimation d'offset
)

# Utiliser dans l'orchestrateur
orchestrator.controller = controller
```

### Fréquence de boucle

```python
# Boucle à haute fréquence pour la précision
orchestrator = DroneOrchestrator(loop_rate_hz=200.0)

# Boucle à basse fréquence pour les tests
orchestrator = DroneOrchestrator(loop_rate_hz=10.0)
```

### Gestion des erreurs

```python
try:
    async with DroneOrchestrator() as orchestrator:
        await orchestrator.start()
        orchestrator.arm()

        # ... contrôle normal ...

except Exception as e:
    print(f"Erreur de contrôle: {e}")
    # L'orchestrateur s'arrête automatiquement
```

## Dépannage

### Problèmes courants

1. **"Session non initialisée"**

   - Assurez-vous d'appeler `start()` avant utilisation
   - Utilisez le context manager `async with`

2. **"Event loop is closed"**

   - Utilisez `asyncio.run()` pour la fonction principale
   - Évitez de fermer manuellement l'event loop

3. **Boucle trop lente**

   - Réduisez la fréquence de boucle
   - Vérifiez les performances des composants

4. **Composants non accessibles**
   - Vérifiez la connexion au serveur iBus
   - Vérifiez la caméra T265
   - Utilisez le mode simulation pour les tests

### Logs et débogage

```python
# Activer les logs détaillés
import logging
logging.basicConfig(level=logging.DEBUG)

# Vérifier l'état des composants
print(f"T265 actif: {orchestrator.t265 is not None}")
print(f"iBus connecté: {await orchestrator.ibus_client.is_server_healthy()}")
print(f"Contrôleur: {orchestrator.controller is not None}")
```

## Performance et optimisation

### Fréquence de boucle

- **10-50 Hz** : Tests et développement
- **100 Hz** : Contrôle standard
- **200+ Hz** : Contrôle haute précision

### Gestion de la mémoire

```python
# Nettoyage explicite si nécessaire
await orchestrator.stop()
del orchestrator

# Ou utilisation du context manager (automatique)
async with DroneOrchestrator() as orchestrator:
    # ... utilisation ...
```

### Monitoring des performances

```python
# Statistiques de performance
if orchestrator.start_time:
    total_time = time.time() - orchestrator.start_time
    frequency = orchestrator.loop_count / total_time
    print(f"Fréquence moyenne: {frequency:.1f} Hz")
    print(f"Boucles exécutées: {orchestrator.loop_count}")
```

## Sécurité

### Bonnes pratiques

1. **Toujours désarmer avant de toucher le drone**
2. **Vérifier l'espace de vol avant l'armement**
3. **Avoir un plan d'arrêt d'urgence**
4. **Tester en simulation avant le vol réel**

### Arrêt d'urgence

```python
# Arrêt d'urgence immédiat
await orchestrator.emergency_stop()

# Ou désarmement manuel
orchestrator.disarm()
await orchestrator.stop()
```

## Support et développement

### Structure du code

```
src/core/orchestrator.py          # Orchestrateur principal
src/core/t265/t265_interface.py  # Interface T265 asynchrone
src/core/controllers_robust_offsets.py  # Contrôleur de drone
src/utils/ibus_mapper.py         # Mapper iBus
src/utils/ibus_client.py         # Client iBus asynchrone
```

### Extensions

L'orchestrateur est conçu pour être extensible :

- Ajout de nouveaux capteurs
- Intégration de nouveaux contrôleurs
- Support de protocoles de communication alternatifs
- Interface utilisateur personnalisée

### Contribution

Pour contribuer au développement :

1. Créez des tests pour les nouvelles fonctionnalités
2. Utilisez le mode simulation pour le développement
3. Respectez les conventions de code existantes
4. Documentez les nouvelles fonctionnalités
