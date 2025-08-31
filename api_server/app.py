#!/usr/bin/env python3
"""
API Flask asynchrone pour commander l'orchestrateur de drone
"""

import asyncio
import json
import logging
from typing import Dict, Any, Optional
from flask import Flask, request, jsonify
from flask_cors import CORS
import sys
import os
from pathlib import Path

# Configuration du logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import des composants avec gestion d'erreur
try:
    from config import setup_imports, get_orchestrator
    
    # Configurer les imports
    setup_imports()
    
    # Importer l'orchestrateur
    DroneOrchestrator = get_orchestrator()
    logger.info("✅ Orchestrateur importé avec succès")
        
except ImportError as e:
    logger.warning(f"⚠️  Erreur d'import de l'orchestrateur: {e}")
    logger.info("💡 L'API fonctionnera en mode simulation")
    DroneOrchestrator = None

# Création de l'application Flask
app = Flask(__name__, static_folder='static', static_url_path='')
CORS(app)  # Permettre les requêtes CORS

# Variable globale pour l'orchestrateur
orchestrator: Optional[DroneOrchestrator] = None
orchestrator_task: Optional[asyncio.Task] = None

# Configuration par défaut
DEFAULT_CONFIG = {
    "target_position": [0.0, 0.0, 1.0],
    "target_yaw": 0.0,
    "mass": 1.0,
    "loop_rate_hz": 100.0,
    "enable_offset_estimation": True,
    "ibus_server_url": "http://localhost:5000"
}

# État global de l'API
api_state = {
    "status": "stopped",
    "armed": False,
    "target_position": DEFAULT_CONFIG["target_position"],
    "target_yaw": DEFAULT_CONFIG["target_yaw"],
    "loop_count": 0,
    "uptime": 0.0
}


def get_orchestrator() -> Optional[DroneOrchestrator]:
    """Récupère l'instance de l'orchestrateur"""
    return orchestrator


def update_api_state():
    """Met à jour l'état de l'API avec les informations de l'orchestrateur"""
    global api_state
    
    if orchestrator and orchestrator.running:
        api_state.update({
            "status": "running",
            "armed": orchestrator.armed,
            "target_position": orchestrator.target_position.tolist(),
            "target_yaw": orchestrator.target_yaw,
            "loop_count": orchestrator.loop_count,
            "uptime": orchestrator.start_time and (asyncio.get_event_loop().time() - orchestrator.start_time) or 0.0
        })
    else:
        api_state.update({
            "status": "stopped",
            "armed": False,
            "loop_count": 0,
            "uptime": 0.0
        })


@app.route('/api/health', methods=['GET'])
def health_check():
    """Vérification de l'état de santé de l'API"""
    return jsonify({
        "status": "healthy",
        "service": "drone-orchestrator-api",
        "version": "1.0.0"
    })


@app.route('/api/status', methods=['GET'])
def get_status():
    """Récupère l'état actuel de l'orchestrateur"""
    update_api_state()
    return jsonify(api_state)


@app.route('/api/start', methods=['POST'])
def start_orchestrator():
    """Démarre l'orchestrateur"""
    global orchestrator, orchestrator_task
    
    # Vérifier si l'orchestrateur est disponible
    if DroneOrchestrator is None:
        return jsonify({
            "success": False,
            "error": "Orchestrateur non disponible - mode simulation activé"
        }), 503
    
    try:
        # Vérifier si l'orchestrateur est déjà en cours d'exécution
        if orchestrator and orchestrator.running:
            return jsonify({
                "success": False,
                "error": "Orchestrateur déjà en cours d'exécution"
            }), 400
        
        # Récupérer la configuration depuis la requête
        config = request.get_json() or {}
        
        # Fusionner avec la configuration par défaut
        final_config = {**DEFAULT_CONFIG, **config}
        
        # Créer l'orchestrateur
        orchestrator = DroneOrchestrator(
            target_position=tuple(final_config["target_position"]),
            target_yaw=final_config["target_yaw"],
            mass=final_config["mass"],
            loop_rate_hz=final_config["loop_rate_hz"],
            enable_offset_estimation=final_config["enable_offset_estimation"],
            ibus_server_url=final_config["ibus_server_url"]
        )
        
        # Démarrer l'orchestrateur dans une tâche asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        async def start_orchestrator_async():
            try:
                success = await orchestrator.start()
                if success:
                    logger.info("Orchestrateur démarré avec succès")
                else:
                    logger.error("Échec du démarrage de l'orchestrateur")
            except Exception as e:
                logger.error(f"Erreur lors du démarrage: {e}")
        
        orchestrator_task = asyncio.create_task(start_orchestrator_async())
        
        # Mettre à jour l'état de l'API
        update_api_state()
        
        return jsonify({
            "success": True,
            "message": "Orchestrateur démarré",
            "config": final_config
        })
        
    except Exception as e:
        logger.error(f"Erreur lors du démarrage: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/stop', methods=['POST'])
def stop_orchestrator():
    """Arrête l'orchestrateur"""
    global orchestrator, orchestrator_task
    
    # Vérifier si l'orchestrateur est disponible
    if DroneOrchestrator is None:
        return jsonify({
            "success": False,
            "error": "Orchestrateur non disponible - mode simulation activé"
        }), 503
    
    try:
        if not orchestrator or not orchestrator.running:
            return jsonify({
                "success": False,
                "error": "Aucun orchestrateur en cours d'exécution"
            }), 400
        
        # Arrêter l'orchestrateur
        loop = asyncio.get_event_loop()
        
        async def stop_orchestrator_async():
            try:
                await orchestrator.stop()
                logger.info("Orchestrateur arrêté avec succès")
            except Exception as e:
                logger.error(f"Erreur lors de l'arrêt: {e}")
        
        # Créer une tâche pour arrêter l'orchestrateur
        stop_task = asyncio.create_task(stop_orchestrator_async())
        
        # Attendre que l'arrêt soit terminé
        loop.run_until_complete(stop_task)
        
        # Nettoyer
        orchestrator = None
        orchestrator_task = None
        
        # Mettre à jour l'état de l'API
        update_api_state()
        
        return jsonify({
            "success": True,
            "message": "Orchestrateur arrêté"
        })
        
    except Exception as e:
        logger.error(f"Erreur lors de l'arrêt: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/arm', methods=['POST'])
def arm_drone():
    """Arme le drone"""
    try:
        if not orchestrator:
            return jsonify({
                "success": False,
                "error": "Aucun orchestrateur en cours d'exécution"
            }), 400
        
        orchestrator.arm()
        
        # Mettre à jour l'état de l'API
        update_api_state()
        
        return jsonify({
            "success": True,
            "message": "Drone armé",
            "armed": orchestrator.armed
        })
        
    except Exception as e:
        logger.error(f"Erreur lors de l'armement: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/disarm', methods=['POST'])
def disarm_drone():
    """Désarme le drone"""
    try:
        if not orchestrator:
            return jsonify({
                "success": False,
                "error": "Aucun orchestrateur en cours d'exécution"
            }), 400
        
        orchestrator.disarm()
        
        # Mettre à jour l'état de l'API
        update_api_state()
        
        return jsonify({
            "success": True,
            "message": "Drone désarmé",
            "armed": orchestrator.armed
        })
        
    except Exception as e:
        logger.error(f"Erreur lors du désarmement: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/target', methods=['POST'])
def set_target():
    """Définit la position cible"""
    try:
        if not orchestrator:
            return jsonify({
                "success": False,
                "error": "Aucun orchestrateur en cours d'exécution"
            }), 400
        
        data = request.get_json()
        if not data:
            return jsonify({
                "success": False,
                "error": "Données JSON requises"
            }), 400
        
        # Position cible
        if 'position' in data:
            x, y, z = data['position']
            orchestrator.set_target_position(x, y, z)
        
        # Yaw cible
        if 'yaw' in data:
            orchestrator.set_target_yaw(data['yaw'])
        
        # Mettre à jour l'état de l'API
        update_api_state()
        
        return jsonify({
            "success": True,
            "message": "Cible mise à jour",
            "target_position": orchestrator.target_position.tolist(),
            "target_yaw": orchestrator.target_yaw
        })
        
    except Exception as e:
        logger.error(f"Erreur lors de la mise à jour de la cible: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/emergency_stop', methods=['POST'])
def emergency_stop():
    """Arrêt d'urgence"""
    try:
        if not orchestrator:
            return jsonify({
                "success": False,
                "error": "Aucun orchestrateur en cours d'exécution"
            }), 400
        
        # Arrêt d'urgence
        loop = asyncio.get_event_loop()
        
        async def emergency_stop_async():
            try:
                await orchestrator.emergency_stop()
                logger.info("Arrêt d'urgence exécuté")
            except Exception as e:
                logger.error(f"Erreur lors de l'arrêt d'urgence: {e}")
        
        # Créer une tâche pour l'arrêt d'urgence
        emergency_task = asyncio.create_task(emergency_stop_async())
        
        # Attendre que l'arrêt d'urgence soit terminé
        loop.run_until_complete(emergency_task)
        
        # Mettre à jour l'état de l'API
        update_api_state()
        
        return jsonify({
            "success": True,
            "message": "Arrêt d'urgence exécuté"
        })
        
    except Exception as e:
        logger.error(f"Erreur lors de l'arrêt d'urgence: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/config', methods=['GET'])
def get_config():
    """Récupère la configuration actuelle"""
    if orchestrator:
        config = {
            "target_position": orchestrator.target_position.tolist(),
            "target_yaw": orchestrator.target_yaw,
            "mass": orchestrator.mass,
            "loop_rate_hz": orchestrator.loop_rate_hz,
            "enable_offset_estimation": orchestrator.controller.enable_offset_estimation
        }
    else:
        config = DEFAULT_CONFIG
    
    return jsonify(config)


@app.route('/api/config', methods=['PUT'])
def update_config():
    """Met à jour la configuration"""
    try:
        if not orchestrator:
            return jsonify({
                "success": False,
                "error": "Aucun orchestrateur en cours d'exécution"
            }), 400
        
        data = request.get_json()
        if not data:
            return jsonify({
                "success": False,
                "error": "Données JSON requises"
            }), 400
        
        # Mettre à jour la configuration
        if 'mass' in data:
            orchestrator.mass = data['mass']
        
        if 'loop_rate_hz' in data:
            orchestrator.loop_rate_hz = data['loop_rate_hz']
            orchestrator.dt = 1.0 / data['loop_rate_hz']
        
        if 'enable_offset_estimation' in data:
            orchestrator.controller.enable_offset_estimation = data['enable_offset_estimation']
        
        return jsonify({
            "success": True,
            "message": "Configuration mise à jour",
            "config": get_config().json
        })
        
    except Exception as e:
        logger.error(f"Erreur lors de la mise à jour de la configuration: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/')
def index():
    """Page d'accueil - interface web"""
    return app.send_static_file('index.html')

@app.errorhandler(404)
def not_found(error):
    """Gestionnaire d'erreur 404"""
    return jsonify({
        "success": False,
        "error": "Endpoint non trouvé"
    }), 404


@app.errorhandler(500)
def internal_error(error):
    """Gestionnaire d'erreur 500"""
    return jsonify({
        "success": False,
        "error": "Erreur interne du serveur"
    }), 500


if __name__ == '__main__':
    # Configuration du serveur
    app.run(
        host='0.0.0.0',
        port=5001,
        debug=True,
        threaded=True
    )
