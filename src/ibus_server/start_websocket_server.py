"""
Script de démarrage pour le serveur WebSocket iBus.
"""

import asyncio
import sys
import os

# Ajouter le répertoire src au path pour les imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from src.ibus_server.websocket_server import main

if __name__ == "__main__":
    print("🚁 Serveur WebSocket iBus")
    print("=" * 50)
    print("📡 Démarrage du serveur...")
    print()
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Arrêt du serveur")
    except Exception as e:
        print(f"❌ Erreur: {e}")
        sys.exit(1)
