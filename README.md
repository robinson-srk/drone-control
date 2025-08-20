# 🚁 Système de Drone FPV avec Architecture Hexagonale

Un système avancé de simulation et contrôle de drone FPV avec architecture hexagonale, intégration Betaflight et contrôleurs PID en cascade.

## ✨ Fonctionnalités

### 🏗️ Architecture Hexagonale
- **Séparation claire** entre domaine métier et infrastructure
- **Interfaces abstraites** pour drones et capteurs  
- **Extensibilité** pour différents protocoles (SBUS, MAVLink, etc.)
- **Testabilité** avec injection de dépendances

### 🚀 Intégration Betaflight
- **Communication SBUS** basée sur code Arduino legacy
- **Fréquence 66Hz** compatible avec les FC standard
- **Conversion automatique** commandes SI → valeurs SBUS
- **Gestion sécurisée** de l'armement/désarmement

### 🧠 Simulation Avancée
- **Modèle physique réaliste** avec latence de commande (10ms)
- **État perçu vs réel** avec bruit gaussien et latence de mesure
- **Contrôleurs PID en cascade** optimisés pour stabilité
- **Missions de waypoints** autonomes

### 🔬 Tests Complets
- **Tests unitaires** pour chaque composant
- **Tests d'intégration** système complet
- **Validation hardware** avec interface Betaflight
- **Couverture de code** avec pytest-cov

## 📦 Installation

### Prérequis
- Python 3.9 ou plus récent
- Git
- Port série disponible (pour Betaflight)

### Installation rapide
```bash
# Cloner le dépôt
git clone <url-du-depot>
cd ukr-drone-system

# Créer et activer l'environnement virtuel
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate     # Windows

# Installer les dépendances
pip install -r requirements.txt

# Installer les dépendances de développement (optionnel)
pip install -r requirements.txt[dev]
```

## 🚀 Utilisation

### Simulation de base
```bash
python examples/drone_simulator.py
```

### Validation complète du système
```bash
python examples/validate_drone_system.py
```

### Orchestrateur avec Betaflight
```python
from src.orchestrator import DroneOrchestrator
from src.interfaces.betaflight_interface import BetaflightInterface

# Mode réel avec Betaflight
orchestrator = DroneOrchestrator(
    drone_interface=BetaflightInterface("/dev/ttyUSB0"),
    simulation_mode=False,
    control_frequency=66.0
)

orchestrator.start()
orchestrator.arm_drone()
orchestrator.set_target([2.0, 1.0, 1.5])
orchestrator.run_continuous(duration=60.0)
```

### Tests
```bash
# Tous les tests
python scripts/run_tests.py

# Tests spécifiques
python -m pytest tests/test_drone_model.py -v
python -m pytest tests/test_integration.py -v

# Avec couverture
python -m pytest --cov=src --cov-report=html
```

## 🏗️ Architecture

### Structure du projet
```
ukr-drone-system/
├── 📁 src/                    # Code source principal
│   ├── 🧠 core/              # Cœur métier (modèle, contrôleurs)
│   ├── 🔌 interfaces/        # Interfaces abstraites et implémentations
│   ├── 🎯 orchestrator/      # Orchestrateur principal
│   └── 🛠️ utils/             # Utilitaires et helpers
├── 📁 tests/                 # Tests unitaires et d'intégration
├── 📁 examples/              # Exemples d'utilisation
├── 📁 docs/                  # Documentation
├── 📁 config/                # Fichiers de configuration
├── 📁 scripts/               # Scripts utilitaires
└── 📁 legacy/                # Code Arduino legacy
```

### Architecture Hexagonale

```
┌─────────────────────────────────────────────────────────────┐
│                    DOMAINE MÉTIER                           │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────┐ │
│  │ DroneOrchestrator│  │  DroneModel     │  │DroneController│ │
│  │   (Cœur métier) │  │  (Simulation)   │  │   (PID)     │ │
│  └─────────────────┘  └─────────────────┘  └─────────────┘ │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    PORTS & ADAPTATEURS                      │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────┐ │
│  │DroneInterface   │  │SensorInterface  │  │Betaflight   │ │
│  │   (Abstrait)    │  │   (Abstrait)    │  │Interface    │ │
│  └─────────────────┘  └─────────────────┘  └─────────────┘ │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    INFRASTRUCTURE                           │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────┐ │
│  │   Communication │  │   Capteurs      │  │   Arduino   │ │
│  │     Série       │  │   GPS/IMU      │  │   Legacy    │ │
│  └─────────────────┘  └─────────────────┘  └─────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

## 🎮 Exemples d'utilisation

### Mission de waypoints avec orchestrateur
```python
from src.orchestrator import DroneOrchestrator
from src.interfaces.betaflight_interface import BetaflightInterface
import numpy as np

# Créer l'orchestrateur
orchestrator = DroneOrchestrator(
    drone_interface=BetaflightInterface("/dev/ttyUSB0"),
    simulation_mode=True,  # ou False pour le mode réel
    control_frequency=100.0
)

# Démarrer et armer
orchestrator.start()
orchestrator.arm_drone()

# Mission de waypoints
waypoints = [
    [0, 0, 1],    # Décollage
    [2, 0, 1],    # Avancer
    [2, 2, 1],    # Tourner à droite
    [0, 2, 1],    # Retour
    [0, 0, 1]     # Atterrissage
]

for waypoint in waypoints:
    orchestrator.set_target(waypoint)
    time.sleep(10)  # 10s par waypoint

orchestrator.disarm_drone()
orchestrator.stop()
```

### Interface Betaflight directe
```python
from src.interfaces.betaflight_interface import BetaflightInterface

# Connexion à la FC
interface = BetaflightInterface("/dev/ttyUSB0", sbus_frequency=66.0)
interface.connect()

# Envoyer des commandes
commands = {
    'roll': 0.1,      # [rad]
    'pitch': -0.2,    # [rad] 
    'yaw': 0.5,       # [rad/s]
    'throttle': 0.7,  # [0.0 à 1.0]
    'arm': True
}

interface.send_commands(commands)
```

## 📊 Configuration

### Configuration centralisée
Tous les paramètres sont centralisés dans `config/`:

```python
# config/settings.py
CONTROLLER_CONFIG = {
    'position_kp': 0.6,
    'position_ki': 0.03,
    'position_kd': 1.0,
    # ...
}

INTERFACE_CONFIG = {
    'default_sbus_frequency': 66.0,
    'sbus_min': 172,
    'sbus_max': 1811,
    # ...
}
```

## 🧪 Tests et Validation

### Scripts utilitaires
```bash
# Nettoyage du projet
python scripts/clean.py

# Linting et formatage
python scripts/lint.py

# Exécution des tests
python scripts/run_tests.py
```

### Tests par catégorie
```bash
# Tests unitaires
python -m pytest tests/test_drone_model.py
python -m pytest tests/test_controllers.py

# Tests d'intégration
python -m pytest tests/test_integration.py

# Tests avec marqueurs
python -m pytest -m "unit"
python -m pytest -m "integration"
python -m pytest -m "hardware"
```

## 📈 Performances

### Métriques typiques
- **Précision de position** : ±5cm en vol stationnaire
- **Temps de stabilisation** : <3 secondes
- **Fréquence de contrôle** : 50-100Hz
- **Latence de commande** : 10ms (configurable)
- **Bruit de mesure** : 1cm position, 0.1° angles

### Réalisme de la simulation
- **Latence de commande** : Délai RX → moteurs (10ms)
- **Bruit gaussien** : Position, vitesse, angles, taux de rotation
- **Latence de mesure** : Délai capteurs → contrôleur (10ms)
- **État perçu vs réel** : Simulation réaliste des conditions réelles

## 🛠️ Développement

### Outils de qualité
- **Black** : Formatage automatique
- **Flake8** : Linting
- **isort** : Tri des imports
- **MyPy** : Vérification de types
- **pre-commit** : Hooks Git automatiques

### Standards
- **Architecture hexagonale** : Séparation domaine/infrastructure
- **Type hints** : Annotations complètes
- **Docstrings** : Documentation inline
- **Tests** : Couverture >90%

## 🤝 Contribution

1. Fork le projet
2. Créer une branche feature (`git checkout -b feature/nouvelle-fonctionnalite`)
3. Respecter les standards de code (`python scripts/lint.py`)
4. Ajouter des tests (`python scripts/run_tests.py`)
5. Commit et push (`git commit -am 'feat: nouvelle fonctionnalité'`)
6. Créer une Pull Request

## 📄 Licence

Ce projet est sous licence MIT. Voir le fichier `LICENSE` pour plus de détails.

## 🙏 Remerciements

- Communauté Python scientifique
- Bibliothèques NumPy, Matplotlib, PySerial
- Code Arduino legacy pour SBUS
- Architecture hexagonale et clean code

---

**🚀 Prêt pour l'intégration Raspberry Pi + Betaflight !**