# 🚁 API Flask pour l'Orchestrateur de Drone

API REST asynchrone pour commander l'orchestrateur de drone avec toutes les fonctionnalités demandées : **start**, **stop**, **set target**, **arm**.

## 🚀 Installation et démarrage

### 1. Installation des dépendances

```bash
cd api_server
pip install -r requirements.txt
```

### 2. Démarrage du serveur

```bash
python app.py
```

Le serveur démarre sur `http://localhost:5001`

## 📋 Endpoints disponibles

### 🏥 Santé de l'API

- **GET** `/api/health` - Vérification de l'état de santé

### 🎮 Contrôle de l'orchestrateur

- **POST** `/api/start` - Démarrer l'orchestrateur
- **POST** `/api/stop` - Arrêter l'orchestrateur
- **GET** `/api/status` - État actuel de l'orchestrateur

### 🚁 Contrôle du drone

- **POST** `/api/arm` - Armer le drone
- **POST** `/api/disarm` - Désarmer le drone

### 🎯 Gestion des cibles

- **POST** `/api/target` - Définir la position/orientation cible

### ⚙️ Configuration

- **GET** `/api/config` - Récupérer la configuration
- **PUT** `/api/config` - Mettre à jour la configuration

### 🚨 Contrôles d'urgence

- **POST** `/api/emergency_stop` - Arrêt d'urgence

## 🔧 Utilisation des endpoints

### Démarrer l'orchestrateur

```bash
curl -X POST http://localhost:5001/api/start \
  -H "Content-Type: application/json" \
  -d '{
    "target_position": [0.0, 0.0, 1.0],
    "target_yaw": 0.0,
    "mass": 1.0,
    "loop_rate_hz": 100.0,
    "enable_offset_estimation": true,
    "ibus_server_url": "http://localhost:5000"
  }'
```

### Armer le drone

```bash
curl -X POST http://localhost:5001/api/arm
```

### Définir une cible

```bash
curl -X POST http://localhost:5001/api/target \
  -H "Content-Type: application/json" \
  -d '{
    "position": [1.0, 0.0, 2.0],
    "yaw": 1.57
  }'
```

### Arrêter l'orchestrateur

```bash
curl -X POST http://localhost:5001/api/stop
```

## 📊 Structure des réponses

### Réponse de succès

```json
{
  "success": true,
  "message": "Opération réussie",
  "data": { ... }
}
```

### Réponse d'erreur

```json
{
  "success": false,
  "error": "Description de l'erreur"
}
```

## 🧪 Tests

### Exécuter tous les tests

```bash
python test_api.py
```

### Tests individuels

```bash
# Test de santé
curl http://localhost:5001/api/health

# Test de statut
curl http://localhost:5001/api/status

# Test de démarrage
curl -X POST http://localhost:5001/api/start
```

## 🔒 Sécurité

L'API inclut un schéma de sécurité basé sur des clés API :

- Header : `X-API-Key: votre_clé_api`
- À implémenter selon vos besoins

## 📖 Documentation OpenAPI

La documentation complète est disponible dans `openapi.yaml` et peut être visualisée avec :

- Swagger UI
- Redoc
- Postman (import du fichier YAML)

## 🚨 Gestion des erreurs

L'API gère les erreurs suivantes :

- **400** : Requête invalide (orchestrateur déjà démarré, données manquantes)
- **404** : Endpoint non trouvé
- **500** : Erreur interne du serveur

## 🔄 État de l'orchestrateur

L'API maintient un état global avec :

- **status** : `stopped` ou `running`
- **armed** : `true` ou `false`
- **target_position** : `[x, y, z]` en mètres
- **target_yaw** : orientation en radians
- **loop_count** : nombre de boucles exécutées
- **uptime** : temps de fonctionnement en secondes

## 🌐 CORS

L'API est configurée pour accepter les requêtes CORS depuis n'importe quelle origine, facilitant l'intégration avec des applications web.

## 📝 Logs

L'API génère des logs détaillés pour :

- Démarrage/arrêt de l'orchestrateur
- Armement/désarmement du drone
- Changements de cible
- Erreurs et exceptions

## 🚀 Déploiement

### Variables d'environnement

```bash
export FLASK_ENV=production
export FLASK_DEBUG=0
export ORCHESTRATOR_HOST=0.0.0.0
export ORCHESTRATOR_PORT=5001
```

### Production

```bash
gunicorn -w 4 -b 0.0.0.0:5001 app:app
```

## 🔗 Intégration

L'API peut être intégrée avec :

- Applications web (React, Vue.js, Angular)
- Applications mobiles
- Scripts Python
- Outils de test (Postman, Insomnia)
- Automatisation (Jenkins, GitHub Actions)

## 📞 Support

Pour toute question ou problème :

- Vérifiez les logs du serveur
- Consultez la documentation OpenAPI
- Testez avec le script `test_api.py`
- Vérifiez que l'orchestrateur est accessible

