# Tests des Contrôleurs avec État Perçu

Ce document décrit les tests des contrôleurs de drone qui prennent en compte l'état perçu par les capteurs (avec bruit et latence).

## 🚀 Exécution des Tests

### Prérequis

- Python 3.8+
- Environnement virtuel activé avec les dépendances installées

### Méthodes d'exécution

#### 1. Script principal (recommandé)

```bash
# Depuis le répertoire racine du projet
venv\Scripts\python.exe run_tests_with_perceived_state.py
```

#### 2. Tests directs

```bash
# Depuis le répertoire racine du projet
venv\Scripts\python.exe tests/test_controllers_with_perceived_state.py
```

#### 3. Tests individuels

```bash
# Depuis le répertoire racine du projet
venv\Scripts\python.exe -c "
from tests.test_controllers_with_perceived_state import test_hover_control_with_latency
test_hover_control_with_latency()
"
```

## 🧪 Tests Disponibles

### 1. Test de Vol Stationnaire Basique

- **Fonction**: `test_hover_control()`
- **Objectif**: Vérifier la stabilité et la précision du contrôle en vol stationnaire
- **Critères**:
  - Stabilité (std < 0.1m sur les 100 dernières mesures)
  - Erreur finale < 0.2m
  - Pas de divergence
  - Angles raisonnables (< 0.2 rad)

### 2. Test avec Bruit des Capteurs

- **Fonction**: `test_hover_control_with_noise()`
- **Objectif**: Vérifier la robustesse face au bruit des capteurs
- **Configuration**: `enable_sensor_noise=True`
- **Critères**:
  - Stabilité (std < 2.0m)
  - Erreur finale < 20.0m

### 3. Test avec Latence des Capteurs

- **Fonction**: `test_hover_control_with_latency()`
- **Objectif**: Vérifier la robustesse face à la latence des capteurs
- **Configuration**: `enable_sensor_latency=True`
- **Latence**: 20ms (configurable dans `drone_model.py`)
- **Critères**:
  - Stabilité (std < 1.0m)
  - Erreur finale < 10.0m

### 4. Test avec Offsets d'Angles

- **Fonction**: `test_hover_control_with_angle_offsets()`
- **Objectif**: Vérifier l'estimation et la compensation automatique des offsets d'angles
- **Configuration**:
  - `enable_sensor_noise=True`
  - `enable_offset_estimation=True`
- **Offsets appliqués**: 5° pour roll et pitch (dans le modèle de drone)
- **Processus**: Le contrôleur robuste découvre automatiquement ces offsets
- **Critères**:
  - Stabilité (std < 2.0m)
  - Erreur finale < 2.0m
  - **Estimation des offsets précise** (erreur < 2°)

## 🔧 Configuration des Tests

### Paramètres du Drone

- **Masse**: 1.0 kg
- **Pas de temps**: 0.01s (100 Hz)
- **Position initiale**: [0, 0, 0.5] m (50cm du sol)
- **Cible**: [0, 0, 1.0] m (1m de hauteur)
- **Durée de simulation**: 10 secondes (1000 pas)

### Paramètres des Capteurs

- **Bruit position**: 1 cm (écart-type)
- **Bruit vitesse**: 5 cm/s (écart-type)
- **Bruit accélération**: 0.1 m/s² (écart-type)
- **Bruit angulaire**: 0.01 rad ≈ 0.57° (écart-type)
- **Latence**: 20 ms
- **Offsets d'angles**: Configurables (roll, pitch, yaw) en radians

### Paramètres du Contrôleur

- **Type**: `DroneControllerRobust` avec estimation d'offset
- **Gains position**: PI (P=0.8, I=0.04)
- **Gains vitesse**: PID (P=1.2, I=0.08, D=0.2)
- **Gains attitude**: P (P=7.0 pour roll/pitch, P=4.0 pour yaw)

## 📊 Interprétation des Résultats

### Métriques Clés

1. **Position finale**: Position atteinte par le drone
2. **Erreur finale**: Distance entre la position finale et la cible
3. **Erreur maximale**: Plus grande erreur observée pendant la simulation
4. **Stabilité**: Écart-type des 100 dernières erreurs (mesure de la convergence)
5. **Angles maximums**: Plus grand angle d'Euler observé

### Critères de Réussite

- **Stabilité**: L'erreur doit converger (pas de divergence)
- **Précision**: Erreur finale acceptable selon le type de test
- **Robustesse**: Performance maintenue malgré les perturbations

## 🐛 Dépannage

### Erreur "No module named 'numpy'"

```bash
# Activer l'environnement virtuel
venv\Scripts\activate.bat

# Ou utiliser directement le Python du venv
venv\Scripts\python.exe run_tests_with_perceived_state.py
```

### Erreur d'import des modules

```bash
# Vérifier que vous êtes dans le répertoire racine du projet
cd /c/Users/robin/Documents/PERSO/UKR

# Vérifier la structure des fichiers
ls -la src/core/
```

### Tests qui échouent

1. Vérifier les paramètres du contrôleur dans `controllers_robust_offsets.py`
2. Ajuster les critères de réussite si nécessaire
3. Vérifier la configuration du modèle de drone dans `drone_model.py`

## 📈 Améliorations Possibles

1. **Tests de robustesse**: Ajouter des tests avec des perturbations plus importantes
2. **Tests de performance**: Mesurer le temps de convergence et la consommation d'énergie
3. **Tests de stabilité**: Vérifier la stabilité sur des durées plus longues
4. **Tests de scénarios**: Ajouter des tests avec des trajectoires plus complexes
5. **Tests de défaillance**: Simuler des défaillances de capteurs

## 🔧 Nouvelles Fonctionnalités du Modèle de Drone

### Gestion des Offsets d'Angles

Le modèle de drone a été étendu pour simuler des offsets systématiques des capteurs d'orientation :

```python
# Définir des offsets d'angles (en radians)
drone.set_angle_offsets(roll_offset=0.1, pitch_offset=0.2, yaw_offset=0.0)

# Récupérer les offsets actuels
offsets = drone.get_angle_offsets()
```

### État Perçu avec Offsets

La méthode `get_perceived_state()` applique maintenant :

1. **Offsets d'angles** en premier (systématiques)
2. **Bruit des capteurs** ensuite (aléatoire)
3. **Latence des capteurs** si activée

Cela permet de tester la robustesse des contrôleurs face à des erreurs systématiques des capteurs.

## 🔗 Fichiers Associés

- **Tests**: `tests/test_controllers_with_perceived_state.py`
- **Script d'exécution**: `run_tests_with_perceived_state.py`
- **Modèle de drone**: `src/core/drone_model.py`
- **Contrôleur robuste**: `src/core/controllers_robust_offsets.py`
- **Documentation**: `TESTS_README.md`
