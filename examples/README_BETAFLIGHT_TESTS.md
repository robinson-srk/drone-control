# 🚁 Tests de l'Interface Betaflight

Ce dossier contient tous les scripts nécessaires pour tester votre interface Betaflight avec un Flight Controller réel.

## 📋 Scripts Disponibles

### 1. 🧪 `test_betaflight_interface.py` - Suite de tests complète

**Description**: Suite complète de tests automatisés qui simule un FC et teste tous les aspects de l'interface.

**Fonctionnalités**:

- ✅ Tests de mise à jour des channels en temps réel
- ✅ Tests de communication continue (simulation de vol)
- ✅ Tests de gestion d'erreurs
- ✅ Génération de rapports JSON détaillés
- ✅ Simulation complète d'un Flight Controller

**Utilisation**:

```bash
python examples/test_betaflight_interface.py
```

**Résultats**:

- Tests automatisés avec rapport détaillé
- Sauvegarde dans `reports/betaflight_test_report.json`
- Validation complète de l'interface

---

### 2. 🚀 `quick_betaflight_test.py` - Test interactif rapide

**Description**: Testeur interactif permettant de contrôler manuellement les channels et voir les mises à jour en temps réel.

**Fonctionnalités**:

- 🎮 Mode interactif avec commandes manuelles
- 🤖 Mode automatisé avec simulation de vol
- 📊 Affichage en temps réel des valeurs SBUS
- 🔄 Mise à jour instantanée des channels

**Utilisation**:

```bash
python examples/quick_betaflight_test.py
```

**Commandes disponibles**:

```
roll <valeur>     - Roll en radians (ex: roll 0.3)
pitch <valeur>    - Pitch en radians (ex: pitch -0.2)
yaw <valeur>      - Yaw en rad/s (ex: yaw 0.5)
throttle <valeur> - Throttle 0.0-1.0 (ex: throttle 0.7)
arm <0/1>         - Armement (ex: arm 1)
show              - Afficher valeurs actuelles
status            - Statut de l'interface
quit              - Quitter
```

---

### 3. 🎯 `demo_betaflight.py` - Démonstration simple

**Description**: Script de démonstration qui montre le fonctionnement de l'interface sans connexion réelle.

**Fonctionnalités**:

- 📊 Affichage des valeurs par défaut
- 🔄 Démonstration de conversion commandes → SBUS
- 📡 Statut complet de l'interface
- ⚠️ Mode simulation (pas de connexion réelle)

**Utilisation**:

```bash
python examples/demo_betaflight.py
```

---

## 🔌 Test avec un Flight Controller Réel

### Prérequis

1. **Flight Controller** connecté via USB
2. **Betaflight Configurator** installé et ouvert
3. **Cable USB** de qualité (éviter les cables de charge uniquement)

### Étapes de Test

#### Étape 1: Vérification de la Connexion

1. Connectez votre FC via USB
2. Ouvrez Betaflight Configurator
3. Vérifiez que le FC est détecté
4. Notez le port COM utilisé (ex: COM3, COM4, etc.)

#### Étape 2: Test Rapide

```bash
# Lancer le testeur interactif
python examples/quick_betaflight_test.py

# Entrer le port COM de votre FC
🔌 Port série (défaut: COM3): COM4

# Choisir le mode interactif
🎯 MODES DE TEST:
1. Mode interactif (commandes manuelles)
2. Test automatisé (simulation de vol)
3. Quitter

🎮 Votre choix (1-3): 1
```

#### Étape 3: Test des Channels

Dans le mode interactif, testez chaque channel :

```
🎮 Commande > roll 0.3
🎮 Commande > pitch -0.2
🎮 Commande > throttle 0.5
🎮 Commande > arm 1
🎮 Commande > show
```

#### Étape 4: Vérification dans Betaflight Configurator

1. Dans Betaflight Configurator, allez dans l'onglet "Receiver"
2. Vous devriez voir les channels se mettre à jour en temps réel
3. Vérifiez que les valeurs correspondent à vos commandes

---

## 📊 Interprétation des Valeurs SBUS

### Plages de Valeurs

- **SBUS_MIN**: 172 (valeur minimale)
- **SBUS_NEUTRAL**: 992 (valeur neutre)
- **SBUS_MAX**: 1811 (valeur maximale)

### Conversion des Commandes

```
Roll/Pitch: ±π/4 rad (±45°) → 172 à 1811
Throttle: 0.0 à 1.0 → 172 à 1811
Yaw: ±π/2 rad/s (±90°/s) → 172 à 1811
Arm: False/True → 172 / 1811
```

### Exemples de Valeurs

```
Roll neutre (0°): 992
Roll +45°: 1811
Roll -45°: 172
Throttle 0%: 172
Throttle 50%: 991
Throttle 100%: 1811
```

---

## 🚨 Dépannage

### Problème: "Pas de connexion active"

**Cause**: L'interface n'est pas connectée au FC
**Solution**:

1. Vérifiez le port COM
2. Assurez-vous que le FC est détecté
3. Redémarrez Betaflight Configurator

### Problème: "Impossible d'ouvrir le port"

**Cause**: Port déjà utilisé ou permissions insuffisantes
**Solution**:

1. Fermez Betaflight Configurator
2. Vérifiez qu'aucun autre programme n'utilise le port
3. Relancez en tant qu'administrateur si nécessaire

### Problème: Valeurs SBUS incorrectes

**Cause**: Mapping des channels incorrect
**Solution**:

1. Vérifiez la configuration des channels dans Betaflight
2. Ajustez le mapping dans `betaflight_interface.py`
3. Testez avec des valeurs simples d'abord

---

## 📁 Structure des Fichiers

```
examples/
├── test_betaflight_interface.py    # Suite de tests complète
├── quick_betaflight_test.py        # Test interactif rapide
├── demo_betaflight.py              # Démonstration simple
└── README_BETAFLIGHT_TESTS.md     # Ce fichier
```

---

## 🎯 Workflow de Test Recommandé

1. **Démarrage**: `demo_betaflight.py` pour comprendre l'interface
2. **Test rapide**: `quick_betaflight_test.py` pour tester manuellement
3. **Validation complète**: `test_betaflight_interface.py` pour tests automatisés
4. **Production**: Utilisation directe de l'interface dans votre code

---

## 🔧 Personnalisation

### Modifier la Fréquence SBUS

```python
interface.set_sbus_frequency(100.0)  # 100 Hz au lieu de 66 Hz
```

### Modifier le Mapping des Channels

```python
# Dans betaflight_interface.py
self.channel_mapping = {
    'roll': 0,      # Canal 1
    'pitch': 1,     # Canal 2
    'throttle': 2,  # Canal 3
    'yaw': 3,       # Canal 4
    'arm': 4        # Canal 5
}
```

### Ajouter de Nouveaux Channels

```python
# Ajouter dans channel_mapping
'aux1': 5,  # Canal 6
'aux2': 6,  # Canal 7

# Modifier _convert_commands_to_sbus()
if 'aux1' in commands:
    # Logique de conversion
```

---

## 📞 Support

Si vous rencontrez des problèmes :

1. Vérifiez les logs de l'interface
2. Testez avec des valeurs simples d'abord
3. Vérifiez la configuration de votre FC
4. Consultez la documentation Betaflight

---

**🎉 Bon test ! Votre interface Betaflight est prête pour la production !**
