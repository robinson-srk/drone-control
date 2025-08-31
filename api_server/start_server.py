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
        import flask
        import flask_cors
        print("✅ Dépendances Flask installées")
        return True
    except ImportError as e:
        print(f"❌ Dépendance manquante: {e}")
        print("💡 Installez les dépendances avec: pip install -r requirements.txt")
        return False

def start_server():
    """Démarre le serveur Flask"""
    print("🚀 Démarrage de l'API Flask pour l'orchestrateur de drone")
    print("=" * 60)
    
    # Vérifier les dépendances
    if not check_dependencies():
        return False
    
    # Vérifier que le fichier app.py existe
    if not os.path.exists("app.py"):
        print("❌ Fichier app.py non trouvé")
        print("💡 Assurez-vous d'être dans le répertoire api_server")
        return False
    
    print("📋 Configuration du serveur:")
    print("   Host: 0.0.0.0")
    print("   Port: 5001")
    print("   Debug: True")
    print("   CORS: Activé")
    print()
    
    try:
        # Démarrer le serveur
        print("🔄 Démarrage du serveur...")
        subprocess.run([sys.executable, "app.py"], check=True)
        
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

