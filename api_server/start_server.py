#!/usr/bin/env python3
"""
Script de démarrage simple pour l'API Flask
"""

import os
import sys
import subprocess
import time

def check_dependencies():
    """Vérifie que les dépendances sont installées"""
    try:
        import fastapi
        import uvicorn
        print("✅ Dépendances FastAPI installées")
        return True
    except ImportError as e:
        print(f"❌ Dépendance manquante: {e}")
        print("💡 Installez les dépendances avec: pip install fastapi uvicorn")
        return False

def start_server():
    """Démarre le serveur FastAPI"""
    print("🚀 Démarrage de l'API FastAPI pour l'orchestrateur de drone")
    print("=" * 60)
    
    # Vérifier les dépendances
    if not check_dependencies():
        return False
    
    # Vérifier que le fichier async_app.py existe
    if not os.path.exists("async_app.py"):
        print("❌ Fichier async_app.py non trouvé")
        print("💡 Assurez-vous d'être dans le répertoire api_server")
        return False
    
    print("📋 Configuration du serveur:")
    print("   Host: 0.0.0.0")
    print("   Port: 5001")
    print("   Framework: FastAPI")
    print("   Mode: Asynchrone")
    print()
    
    try:
        # Démarrer le serveur
        print("🔄 Démarrage du serveur...")
        subprocess.run([sys.executable, "async_app.py"], check=True)
        
    except KeyboardInterrupt:
        print("\n⏹️  Arrêt demandé par l'utilisateur")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Erreur lors du démarrage: {e}")
        return False
    except Exception as e:
        print(f"❌ Erreur inattendue: {e}")
        return False
    
    return True

def main():
    """Fonction principale"""
    print("🚁 API Orchestrateur de Drone")
    print("=" * 60)
    
    success = start_server()
    
    if success:
        print("✅ Serveur arrêté proprement")
    else:
        print("❌ Erreur lors de l'exécution")
        sys.exit(1)

if __name__ == "__main__":
    main()

