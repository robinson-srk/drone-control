#!/usr/bin/env python3
"""
API asyncio pour commander l'orchestrateur de drone
Utilise FastAPI pour une intégration native avec l'orchestrateur asynchrone
"""

import asyncio
import json
import logging
import time
from typing import Dict, Any, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel
import sys
import os
from pathlib import Path

# Configuration du logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Résolution robuste des chemins (fonctionne comme script ou module)
CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Import des composants (laisser les erreurs remonter pour faire échouer le démarrage)
# Toujours cibler explicitement le module local de l'API pour éviter le conflit
# avec le package racine `config/`
from api_server.config import setup_imports, get_orchestrator

# Configurer les imports (ajoute `src/` au sys.path)
setup_imports()

# Importer l'orchestrateur
DroneOrchestrator = get_orchestrator()
logger.info("✅ Orchestrateur importé avec succès")

# Création de l'application FastAPI
app = FastAPI(title="Drone Orchestrator API", version="1.0.0")

# Configuration CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration des fichiers statiques
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

# Monter les fichiers statiques (chemin absolu, robuste au CWD)
STATIC_DIR = CURRENT_DIR / "static"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

@app.get("/")
async def read_index():
    """Sert la page d'accueil"""
    index_path = STATIC_DIR / "index.html"
    return FileResponse(str(index_path))

# Modèles Pydantic pour les requêtes
class StartRequest(BaseModel):
    target_position: list = [0.0, 0.0, 1.0]
    target_yaw: float = 0.0
    mass: float = 1.0
    loop_rate_hz: float = 100.0
    enable_offset_estimation: bool = True
    ibus_server_url: str = "http://localhost:5000"
    ibus_client_type: str = "websocket"  # WebSocket par défaut

class PositionRequest(BaseModel):
    x: float
    y: float
    z: float

class IBusClientTypeRequest(BaseModel):
    ibus_client_type: str  # "rest" ou "websocket"

class YawRequest(BaseModel):
    yaw: float

# Variable globale pour l'orchestrateur
orchestrator: Optional[DroneOrchestrator] = None

# Configuration par défaut
DEFAULT_CONFIG = {
    "target_position": [0.0, 0.0, 1.0],
    "target_yaw": 0.0,
    "mass": 1.0,
    "loop_rate_hz": 100.0,
    "enable_offset_estimation": True,
    "ibus_server_url": "http://localhost:5000",
    "ibus_client_type": "websocket"  # WebSocket par défaut
}

# État global de l'API
api_state = {
    "status": "stopped",
    "armed": False,
    "target_position": DEFAULT_CONFIG["target_position"],
    "target_yaw": DEFAULT_CONFIG["target_yaw"],
    "loop_count": 0,
    "uptime": 0.0,
    "ibus_client_type": DEFAULT_CONFIG["ibus_client_type"],
    "ibus_server_url": DEFAULT_CONFIG["ibus_server_url"],
    "ibus_connected": False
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
            "uptime": orchestrator.start_time and (time.time() - orchestrator.start_time) or 0.0,
            "ibus_client_type": orchestrator.ibus_client_type,
            "ibus_server_url": "http://localhost:5000" if orchestrator.ibus_client_type == "rest" else "http://localhost:5010",
            "ibus_connected": orchestrator.ibus_client.is_connected if orchestrator.ibus_client else False
        })
    else:
        api_state.update({
            "status": "stopped",
            "armed": False,
            "loop_count": 0,
            "uptime": 0.0,
            "ibus_client_type": DEFAULT_CONFIG.get("ibus_client_type", "websocket"),
            "ibus_server_url": DEFAULT_CONFIG.get("ibus_server_url", "http://localhost:5000"),
            "ibus_connected": False
        })

@app.get("/api/ibus_client_types")
async def get_ibus_client_types():
    """Récupère la liste des types de clients iBus disponibles"""
    return {
        "success": True,
        "available_types": [
            {
                "type": "rest",
                "name": "REST Client",
                "description": "Client HTTP REST (port 5000)",
                "features": ["Simple", "HTTP", "Polling"]
            },
            {
                "type": "websocket",
                "name": "WebSocket Client", 
                "description": "Client WebSocket Socket.IO (port 5010)",
                "features": ["Temps réel", "Socket.IO", "Reconnexion automatique"]
            }
        ],
        "default_type": "websocket"
    }

@app.get("/api/health")
async def health_check():
    """Vérification de l'état de santé de l'API"""
    return {
        "status": "healthy",
        "service": "drone-orchestrator-api",
        "version": "1.0.0"
    }

@app.get("/api/status")
async def get_status():
    """Récupère l'état actuel de l'orchestrateur"""
    update_api_state()
    return api_state

@app.post("/api/start")
async def start_orchestrator(request: StartRequest):
    """Démarre l'orchestrateur"""
    global orchestrator
    
    # Vérifier si l'orchestrateur est disponible
    if DroneOrchestrator is None:
        raise HTTPException(
            status_code=503,
            detail="Orchestrateur non disponible - mode simulation activé"
        )
    
    try:
        # Vérifier si l'orchestrateur est déjà en cours d'exécution
        if orchestrator and orchestrator.running:
            raise HTTPException(
                status_code=400,
                detail="Orchestrateur déjà en cours d'exécution"
            )
        
        # Créer l'orchestrateur avec le type de client iBus spécifié
        orchestrator = DroneOrchestrator(
            target_position=tuple(request.target_position),
            target_yaw=request.target_yaw,
            mass=request.mass,
            loop_rate_hz=request.loop_rate_hz,
            enable_offset_estimation=request.enable_offset_estimation,
            ibus_client_type=request.ibus_client_type
        )
        
        # Démarrer l'orchestrateur (maintenant directement asynchrone !)
        success = await orchestrator.start()
        if success:
            logger.info("Orchestrateur démarré avec succès")
        else:
            raise HTTPException(
                status_code=500,
                detail="Échec du démarrage de l'orchestrateur"
            )
        
        # Mettre à jour l'état de l'API
        update_api_state()
        
        return {
            "success": True,
            "message": "Orchestrateur démarré",
            "config": request.dict()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors du démarrage: {e}")
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

@app.post("/api/stop")
async def stop_orchestrator():
    """Arrête l'orchestrateur"""
    global orchestrator
    
    # Vérifier si l'orchestrateur est disponible
    if DroneOrchestrator is None:
        raise HTTPException(
            status_code=503,
            detail="Orchestrateur non disponible - mode simulation activé"
        )
    
    try:
        if not orchestrator or not orchestrator.running:
            raise HTTPException(
                status_code=400,
                detail="Aucun orchestrateur en cours d'exécution"
            )
        
        # Arrêter l'orchestrateur (maintenant directement asynchrone !)
        await orchestrator.stop()
        logger.info("Orchestrateur arrêté avec succès")
        
        # Nettoyer
        orchestrator = None
        
        # Mettre à jour l'état de l'API
        update_api_state()
        
        return {
            "success": True,
            "message": "Orchestrateur arrêté"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de l'arrêt: {e}")
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

@app.post("/api/arm")
async def arm_drone():
    """Arme le drone"""
    if not orchestrator:
        raise HTTPException(
            status_code=400,
            detail="Aucun orchestrateur en cours d'exécution"
        )
    
    await orchestrator.arm()
    
    # Mettre à jour l'état de l'API
    update_api_state()
    
    return {
        "success": True,
        "message": "Drone armé"
    }
        

@app.post("/api/disarm")
async def disarm_drone():
    """Désarme le drone"""
    try:
        if not orchestrator:
            raise HTTPException(
                status_code=400,
                detail="Aucun orchestrateur en cours d'exécution"
            )
        
        await orchestrator.disarm()
        
        # Mettre à jour l'état de l'API
        update_api_state()
        
        return {
            "success": True,
            "message": "Drone désarmé"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors du désarmement: {e}")
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

@app.post("/api/set_position")
async def set_target_position(request: PositionRequest):
    """Change la position cible"""
    try:
        if not orchestrator:
            raise HTTPException(
                status_code=400,
                detail="Aucun orchestrateur en cours d'exécution"
            )
        
        orchestrator.set_target_position(request.x, request.y, request.z)
        
        # Mettre à jour l'état de l'API
        update_api_state()
        
        return {
            "success": True,
            "message": f"Position cible mise à jour: ({request.x}, {request.y}, {request.z})"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors du changement de position: {e}")
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

@app.post("/api/set_ibus_client_type")
async def set_ibus_client_type(request: IBusClientTypeRequest):
    """Change le type de client iBus (rest ou websocket)"""
    try:
        if not orchestrator:
            raise HTTPException(
                status_code=400,
                detail="Aucun orchestrateur en cours d'exécution"
            )
        
        # Valider le type de client
        if request.ibus_client_type not in ["rest", "websocket"]:
            raise HTTPException(
                status_code=400,
                detail="Type de client iBus invalide. Utilisez 'rest' ou 'websocket'"
            )
        
        # Changer le type de client iBus
        orchestrator.set_ibus_client_type(request.ibus_client_type)
        
        # Mettre à jour l'état de l'API
        update_api_state()
        
        return {
            "success": True,
            "message": f"Type de client iBus changé vers: {request.ibus_client_type}",
            "ibus_client_type": request.ibus_client_type
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors du changement de type de client iBus: {e}")
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

@app.post("/api/set_yaw")
async def set_target_yaw(request: YawRequest):
    """Change le yaw cible"""
    try:
        if not orchestrator:
            raise HTTPException(
                status_code=400,
                detail="Aucun orchestrateur en cours d'exécution"
            )
        
        orchestrator.set_target_yaw(request.yaw)
        
        # Mettre à jour l'état de l'API
        update_api_state()
        
        return {
            "success": True,
            "message": f"Yaw cible mis à jour: {request.yaw} rad"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors du changement de yaw: {e}")
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

@app.get("/api/logs")
async def get_logs(last_n: Optional[int] = None):
    """Récupère les logs de l'orchestrateur"""
    try:
        if not orchestrator:
            # Retourner des logs vides si pas d'orchestrateur
            return {
                "success": True,
                "logs": [],
                "count": 0,
                "message": "Aucun orchestrateur en cours d'exécution"
            }
        
        logs = orchestrator.get_logs(last_n)
        return {
            "success": True,
            "logs": logs,
            "count": len(logs)
        }
        
    except Exception as e:
        logger.error(f"Erreur lors de la récupération des logs: {e}")
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

@app.post("/api/calibrate")
async def calibrate_t265():
    """Lance la calibration du T265"""
    try:
        if not orchestrator:
            raise HTTPException(
                status_code=400,
                detail="Aucun orchestrateur en cours d'exécution"
            )
        
        # Appeler la méthode calibrate de l'orchestrateur
        result = await orchestrator.calibrate()
        
        if result["success"]:
            return result
        else:
            raise HTTPException(
                status_code=500,
                detail=result["message"]
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la calibration: {e}")
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

@app.get("/api/stream/state")
async def stream_drone_state():
    """Stream SSE de l'état du drone en temps réel"""
    async def generate_state_stream():
        """Générateur de stream SSE pour l'état du drone"""
        try:
            while True:
                if not orchestrator:
                    # Envoyer un message d'erreur si pas d'orchestrateur
                    error_data = {
                        "success": False,
                        "message": "Aucun orchestrateur en cours d'exécution",
                        "data": None,
                        "timestamp": time.time()
                    }
                    yield f"data: {json.dumps(error_data)}\n\n"
                    await asyncio.sleep(1.0)
                    continue
                
                # Récupérer l'état du drone
                state_data = await orchestrator._get_state()
                
                # Ajouter un timestamp pour le stream
                if state_data["success"] and state_data["data"]:
                    state_data["data"]["stream_timestamp"] = time.time()
                
                # Envoyer les données au format SSE
                yield f"data: {json.dumps(state_data)}\n\n"
                
                # Attendre avant la prochaine mise à jour (10Hz = 100ms)
                await asyncio.sleep(0.1)
                
        except asyncio.CancelledError:
            # Client déconnecté, arrêter le stream
            logger.info("Client SSE déconnecté")
            raise
        except Exception as e:
            logger.error(f"Erreur dans le stream SSE: {e}")
            error_data = {
                "success": False,
                "message": f"Erreur du stream: {str(e)}",
                "data": None,
                "timestamp": time.time()
            }
            yield f"data: {json.dumps(error_data)}\n\n"
    
    return StreamingResponse(
        generate_state_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Cache-Control"
        }
    )

@app.get("/api/ibus_client_info")
async def get_ibus_client_info():
    """Récupère les informations du client iBus actuel"""
    try:
        if not orchestrator:
            raise HTTPException(
                status_code=400,
                detail="Aucun orchestrateur en cours d'exécution"
            )
        
        # Récupérer les informations du client iBus
        client_info = {
            "client_type": orchestrator.ibus_client.config.client_type,
            "server_url": orchestrator.ibus_client.config.server_url,
            "is_connected": orchestrator.ibus_client.is_connected,
            "connection_time": orchestrator.ibus_client.connection_time,
            "last_command_time": orchestrator.ibus_client.last_command_time,
            "total_commands_sent": orchestrator.ibus_client.total_commands_sent
        }
        
        return {
            "success": True,
            "ibus_client_info": client_info
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la récupération des infos client iBus: {e}")
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

@app.get("/api/controller_info")
async def get_controller_info():
    """Récupère les informations du contrôleur"""
    try:
        if not orchestrator:
            raise HTTPException(
                status_code=400,
                detail="Aucun orchestrateur en cours d'exécution"
            )
        
        info = orchestrator.controller.get_controller_info()
        return {
            "success": True,
            "controller_info": info
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la récupération des infos contrôleur: {e}")
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

if __name__ == "__main__":
    import uvicorn
    print("🚁 API Orchestrateur de Drone (FastAPI)")
    print("=" * 60)
    print("📋 Configuration du serveur:")
    print("   Host: 0.0.0.0")
    print("   Port: 5001")
    print("   Framework: FastAPI")
    print("   Mode: Asynchrone")
    print("   Client iBus par défaut: WebSocket (port 5010)")
    print()
    
    uvicorn.run(
        "async_app:app",
        host="0.0.0.0",
        port=5001,
        reload=True,
        log_level="info"
    )
