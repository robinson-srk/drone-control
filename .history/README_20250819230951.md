# 🚁 Simulateur de Drone FPV - Contrôle PID en Cascade

Ce projet Python simule le contrôle d'un drone quadricoptère FPV avec un contrôleur PID en cascade. La simulation inclut un modèle physique réaliste et une visualisation 3D en temps réel.

## ✨ Fonctionnalités

- **Modèle physique réaliste** : Dynamique du quadricoptère avec matrices de rotation
- **Contrôleur PID en cascade** : Position → Vitesse → Accélération → Attitude → Taux de rotation
- **Visualisation 3D interactive** : Trajectoire en temps réel avec matplotlib
- **Simulation en temps réel** : Mise à jour continue de la position et de l'attitude
- **Gestion des erreurs robuste** : Fallback vers simulation rapide en cas de problème

## 🔧 Architecture

### Classes Principales

- **`QuadSim`** : Modèle physique du drone avec intégration numérique
- **`PID`** : Contrôleur PID classique avec anti-windup
- **`CascadedController`** : Contrôleur en cascade pour position et attitude
- **`DroneVisualizer`** : Visualisation 3D avec matplotlib

### Boucle de Contrôle

```
Position Target → PID Position → Velocity Command → PID Velocity → Acceleration Command
     ↓
Roll/Pitch Desired → PID Attitude → Rate Commands → Drone Dynamics → New State
```

## 📋 Prérequis

- Python 3.7 ou supérieur
- pip (gestionnaire de paquets Python)

## 🚀 Installation

1. Clonez ce dépôt :

```bash
git clone <votre-repo-url>
cd UKR
```

2. Installez les dépendances :

```bash
pip install -r requirements.txt
```

## 🎮 Utilisation

### Simulation Complète (Recommandée)

```bash
python plot_random_image.py
```

### Simulation Rapide (Tests)

```bash
# Modifiez le code pour appeler run_quick_sim() directement
```

## 📊 Paramètres de Simulation

- **Masse du drone** : 1.0 kg
- **Pas de temps** : 0.01 secondes
- **Durée** : 15 secondes
- **Cible** : [3.0, 2.0, 4.0] mètres
- **Gravité** : 9.81 m/s²

## 🎛️ Tuning des PID

### Contrôle de Position

- **Kp** : 1.0 (gain proportionnel)
- **Ki** : 0.0 (gain intégral)
- **Kd** : 0.3 (gain dérivé)

### Contrôle de Vitesse

- **Kp** : 5.0
- **Ki** : 0.0
- **Kd** : 0.5

### Contrôle d'Attitude

- **Roll/Pitch Kp** : 5.0
- **Roll/Pitch Kd** : 0.5
- **Yaw Kp** : 3.0
- **Yaw Kd** : 0.2

## 🎯 Personnalisation

### Changer la Cible

```python
target = np.array([x, y, z])  # Position cible en mètres
```

### Modifier les Gains PID

```python
self.pid_pos = [PID(kp, ki, kd, limit) for _ in range(3)]
```

### Ajuster la Dynamique

```python
tau = 0.05  # Temps de réponse des moteurs
```

## 📁 Structure du Projet

```
UKR/
├── plot_random_image.py    # Script principal de simulation
├── requirements.txt        # Dépendances Python
├── README.md              # Documentation
├── .gitignore            # Fichiers à ignorer par Git
└── venv/                 # Environnement virtuel
```

## 🔬 Dépendances

- **matplotlib** : Visualisation 3D et graphiques
- **numpy** : Calculs numériques et algèbre linéaire

## 🚨 Dépannage

### Problèmes de Performance

- Réduisez la fréquence de mise à jour de la visualisation
- Diminuez le pas de temps de simulation

### Erreurs de Visualisation

- Le script bascule automatiquement vers la simulation rapide
- Vérifiez que matplotlib est bien installé

### Interruption de la Simulation

- Utilisez `Ctrl+C` pour arrêter proprement
- La simulation se termine automatiquement après la durée définie

## 📚 Références

- **Contrôle PID en Cascade** : Architecture standard pour drones
- **Matrices de Rotation ZYX** : Convention aéronautique
- **Dynamique des Quadricoptères** : Modèle simplifié mais réaliste

## 📄 Licence

Ce projet est sous licence MIT.

## 🤝 Contribution

Les améliorations sont les bienvenues ! Quelques idées :

- Ajout de perturbations (vent, bruit)
- Interface utilisateur graphique
- Export des données de simulation
- Modèles de drones plus complexes
