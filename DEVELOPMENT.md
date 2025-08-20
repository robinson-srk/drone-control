# 🛠️ Guide de Développement

Ce guide explique comment contribuer au projet et utiliser les outils de développement.

## 🏗️ Architecture du Projet

### Structure des Répertoires

```
ukr-drone-system/
├── 📁 src/                    # Code source principal
│   ├── 🧠 core/              # Cœur métier
│   │   ├── drone_model.py    # Modèle physique du drone
│   │   └── controllers.py    # Contrôleurs PID
│   ├── 🔌 interfaces/        # Interfaces abstraites
│   │   ├── drone_interface.py     # Interface drone
│   │   ├── sensor_interface.py    # Interface capteurs
│   │   └── betaflight_interface.py # Implémentation Betaflight
│   ├── 🎯 orchestrator/      # Orchestrateur principal
│   │   └── orchestrator.py   # Coordination système
│   └── 🛠️ utils/             # Utilitaires
├── 📁 tests/                 # Tests automatisés
├── 📁 examples/              # Exemples d'utilisation
├── 📁 config/                # Configuration centralisée
├── 📁 scripts/               # Scripts utilitaires
└── 📁 legacy/                # Code Arduino legacy
```

### Principes Architecturaux

1. **Architecture Hexagonale** : Séparation claire entre domaine métier et infrastructure
2. **Inversion de dépendance** : Le domaine métier ne dépend pas de l'infrastructure
3. **Interfaces abstraites** : Permet de changer d'implémentation facilement
4. **Configuration centralisée** : Tous les paramètres dans `config/`

## 🔧 Configuration de l'Environnement

### Installation
```bash
# Cloner le projet
git clone <url-du-depot>
cd ukr-drone-system

# Créer l'environnement virtuel
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate     # Windows

# Installer les dépendances
pip install -r requirements.txt

# Installer les hooks pre-commit
pre-commit install
```

### Outils de Développement

#### 1. Linting et Formatage
```bash
# Exécuter tous les outils de qualité
python scripts/lint.py

# Ou individuellement
black src tests examples
flake8 src tests examples
isort src tests examples
mypy src
```

#### 2. Tests
```bash
# Tous les tests
python scripts/run_tests.py

# Tests spécifiques
python -m pytest tests/test_drone_model.py -v
python -m pytest tests/test_controllers.py -v
python -m pytest tests/test_integration.py -v

# Avec couverture
python -m pytest --cov=src --cov-report=html
```

#### 3. Nettoyage
```bash
# Nettoyer les fichiers temporaires
python scripts/clean.py
```

## 📝 Standards de Code

### Style et Formatage
- **Black** : Formatage automatique (ligne 100 caractères)
- **isort** : Tri automatique des imports
- **Flake8** : Vérification du style PEP 8

### Type Hints
Utilisez des annotations de type complètes :

```python
from typing import Optional, List, Dict, Any
from numpy.typing import NDArray
import numpy as np

def process_data(
    data: NDArray[np.float64], 
    config: Dict[str, Any]
) -> Optional[List[float]]:
    """Traite les données avec la configuration fournie."""
    pass
```

### Documentation
Utilisez des docstrings complètes :

```python
def calculate_thrust(
    mass: float, 
    acceleration: NDArray[np.float64]
) -> float:
    """
    Calcule la poussée nécessaire pour une accélération donnée.
    
    Args:
        mass: Masse du drone en kg
        acceleration: Accélération désirée [m/s²]
        
    Returns:
        float: Poussée en Newton
        
    Raises:
        ValueError: Si la masse est négative
    """
    if mass <= 0:
        raise ValueError("La masse doit être positive")
    
    return mass * np.linalg.norm(acceleration)
```

## 🧪 Tests

### Structure des Tests
```
tests/
├── test_drone_model.py      # Tests unitaires modèle
├── test_controllers.py      # Tests unitaires contrôleurs
├── test_integration.py      # Tests d'intégration
├── test_directional_movement.py  # Tests de mouvement
└── test_waypoint_stability.py    # Tests de stabilité
```

### Écriture des Tests

#### Tests Unitaires
```python
import pytest
import numpy as np
from src.core.drone_model import DroneModel

class TestDroneModel:
    def test_initialization(self):
        """Test l'initialisation du modèle."""
        drone = DroneModel(mass=1.0, dt=0.01)
        assert drone.mass == 1.0
        assert drone.dt == 0.01
        np.testing.assert_array_equal(drone.position, [0, 0, 0])
    
    def test_hover_stability(self):
        """Test la stabilité en vol stationnaire."""
        drone = DroneModel()
        initial_position = drone.position.copy()
        
        # Appliquer la poussée de compensation
        hover_thrust = drone.mass * drone.g
        for _ in range(100):
            drone.step(hover_thrust, np.zeros(3))
        
        # Vérifier la stabilité
        position_drift = np.linalg.norm(drone.position - initial_position)
        assert position_drift < 0.01, "Dérive trop importante en vol stationnaire"
```

#### Tests d'Intégration
```python
def test_waypoint_mission():
    """Test une mission complète de waypoints."""
    orchestrator = DroneOrchestrator(
        drone_interface=MockDroneInterface(),
        simulation_mode=True
    )
    
    orchestrator.start()
    orchestrator.arm_drone()
    
    waypoints = [[1, 0, 1], [1, 1, 1], [0, 1, 1], [0, 0, 1]]
    
    for waypoint in waypoints:
        orchestrator.set_target(waypoint)
        # Simuler quelques étapes de contrôle
        for _ in range(100):
            orchestrator.control_loop()
        
        # Vérifier que le drone a atteint le waypoint
        current_pos = orchestrator.drone_model.position
        error = np.linalg.norm(current_pos - waypoint)
        assert error < 0.1, f"Waypoint non atteint: erreur={error:.3f}m"
```

### Marqueurs de Tests
```python
import pytest

@pytest.mark.unit
def test_unit_function():
    """Test unitaire rapide."""
    pass

@pytest.mark.integration
def test_integration_scenario():
    """Test d'intégration plus lent."""
    pass

@pytest.mark.hardware
def test_hardware_interface():
    """Test nécessitant du hardware."""
    pass
```

Exécuter par marqueur :
```bash
python -m pytest -m "unit"          # Tests rapides
python -m pytest -m "integration"   # Tests d'intégration
python -m pytest -m "hardware"      # Tests hardware
```

## 🔄 Workflow de Contribution

### 1. Créer une Branche
```bash
git checkout -b feature/nouvelle-fonctionnalite
```

### 2. Développer
- Écrire le code
- Ajouter les tests
- Mettre à jour la documentation

### 3. Vérifier la Qualité
```bash
# Linting et formatage
python scripts/lint.py

# Tests
python scripts/run_tests.py

# Vérification manuelle
python examples/drone_simulator.py
```

### 4. Commit
```bash
# Les hooks pre-commit s'exécutent automatiquement
git add .
git commit -m "feat: ajouter nouvelle fonctionnalité"
```

### 5. Push et Pull Request
```bash
git push origin feature/nouvelle-fonctionnalite
# Créer la PR sur GitHub/GitLab
```

## 📊 Configuration

### Fichiers de Configuration
- `config/settings.py` : Paramètres métier
- `config/development.py` : Configuration développement
- `config/tools.py` : Configuration des outils
- `config/.flake8` : Configuration Flake8
- `config/pyproject.toml` : Configuration Black, isort, pytest

### Variables d'Environnement
```bash
# Mode de développement
export DRONE_DEBUG=true
export DRONE_LOG_LEVEL=DEBUG

# Configuration hardware
export DRONE_SERIAL_PORT=/dev/ttyUSB0
export DRONE_BAUD_RATE=115200
```

## 🚀 Déploiement

### Mode Production
```python
from config import ENVIRONMENT_CONFIG

# Configuration pour la production
config = ENVIRONMENT_CONFIG['production']
logging_level = config['logging_level']  # WARNING
debug_mode = config['enable_debug_mode']  # False
```

### Docker (Optionnel)
```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY src/ src/
COPY config/ config/

CMD ["python", "-m", "src.orchestrator"]
```

## 🐛 Débogage

### Logging
```python
import logging
from config import ENVIRONMENT_CONFIG

# Configuration du logging
logging.basicConfig(
    level=getattr(logging, ENVIRONMENT_CONFIG['development']['logging_level']),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)
logger.debug("Message de débogage")
logger.info("Information")
logger.warning("Avertissement")
logger.error("Erreur")
```

### Profiling
```python
import cProfile
import pstats

def profile_function():
    """Fonction à profiler."""
    # Code à analyser
    pass

if __name__ == "__main__":
    cProfile.run('profile_function()', 'profile_stats')
    stats = pstats.Stats('profile_stats')
    stats.sort_stats('cumulative').print_stats(10)
```

## 📚 Ressources

### Documentation
- [Architecture Hexagonale](https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html)
- [Clean Code Python](https://github.com/zedr/clean-code-python)
- [Python Type Hints](https://docs.python.org/3/library/typing.html)

### Outils
- [Black](https://black.readthedocs.io/)
- [Flake8](https://flake8.pycqa.org/)
- [pytest](https://docs.pytest.org/)
- [MyPy](https://mypy.readthedocs.io/)

---

**Happy Coding! 🚀**
