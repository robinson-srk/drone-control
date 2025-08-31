#!/usr/bin/env python3
"""
API Flask asynchrone pour commander l'orchestrateur de drone
"""

import asyncio
import json
import logging
import threading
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
orchestrator_loop: Optional[asyncio.AbstractEventLoop] = None
orchestrator_thread: Optional[threading.Thread] = None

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


def start_orchestrator_loop():
    """Démarre la boucle asyncio dans un thread séparé"""
    global orchestrator_loop
    
    def run_loop():
        global orchestrator_loop
        orchestrator_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(orchestrator_loop)
        orchestrator_loop.run_forever()
    
    orchestrator_thread = threading.Thread(target=run_loop, daemon=True)
    orchestrator_thread.start()
    
    # Attendre que la boucle soit prête
    import time
    time.sleep(0.1)


def stop_orchestrator_loop():
    """Arrête la boucle asyncio"""
    global orchestrator_loop, orchestrator_thread
    
    if orchestrator_loop and orchestrator_loop.is_running():
        orchestrator_loop.call_soon_threadsafe(orchestrator_loop.stop)
        if orchestrator_thread:
            orchestrator_thread.join(timeout=2)
    
    orchestrator_loop = None
    orchestrator_thread = None


def run_async_in_loop(coro):
    """Exécute une coroutine dans la boucle asyncio"""
    global orchestrator_loop
    
    if not orchestrator_loop:
        start_orchestrator_loop()
    
    future = asyncio.run_coroutine_threadsafe(coro, orchestrator_loop)
    return future.result(timeout=10)  # Timeout de 10 secondes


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
        
        # Démarrer l'orchestrateur dans la boucle asyncio séparée
        try:
            success = run_async_in_loop(orchestrator.start())
            if success:
                logger.info("Orchestrateur démarré avec succès")
            else:
                logger.error("Échec du démarrage de l'orchestrateur")
                return jsonify({
                    "success": False,
                    "error": "Échec du démarrage de l'orchestrateur"
                }), 500
        except Exception as e:
            logger.error(f"Erreur lors du démarrage: {e}")
            return jsonify({
                "success": False,
                "error": str(e)
            }), 500
        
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
        try:
            run_async_in_loop(orchestrator.stop())
            logger.info("Orchestrateur arrêté avec succès")
        except Exception as e:
            logger.error(f"Erreur lors de l'arrêt: {e}")
            return jsonify({
                "success": False,
                "error": str(e)
            }), 500
        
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
        try:
            run_async_in_loop(orchestrator.emergency_stop())
            logger.info("Arrêt d'urgence exécuté")
        except Exception as e:
            logger.error(f"Erreur lors de l'arrêt d'urgence: {e}")
            return jsonify({
                "success": False,
                "error": str(e)
            }), 500
        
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
