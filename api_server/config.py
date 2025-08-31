#!/usr/bin/env python3
"""
Configuration pour les imports de l'API
"""

import sys
from pathlib import Path

def setup_imports():
    """Configure les imports pour l'API"""
    # Obtenir le chemin du projet
    project_root = Path(__file__).parent.parent
    src_path = project_root / "src"
    
    # Vérifier que le répertoire src existe
    if not src_path.exists():
        raise ImportError(f"Répertoire src non trouvé: {src_path}")
    
    # Ajouter src au path seulement s'il n'y est pas déjà
    if str(src_path) not in sys.path:
        sys.path.insert(0, str(src_path))
    
    return src_path

def get_orchestrator():
    """Importe et retourne la classe DroneOrchestrator"""
    try:
        from core.orchestrator import DroneOrchestrator
        return DroneOrchestrator
    except ImportError as e:
        raise ImportError(f"Impossible d'importer DroneOrchestrator: {e}")
