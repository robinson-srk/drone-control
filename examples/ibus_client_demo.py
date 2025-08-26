#!/usr/bin/env python3
"""
Démonstration du client iBus pour contrôler un drone via l'API REST.
"""

import time
from src.utils.ibus_client import IBusClient, IBusChannelValues, IBusServerStatus


def demo_basic_control(client: IBusClient):
    """Démonstration du contrôle de base."""
    print("🔄 Test de contrôle de base...")
    
    # Commande de vol stationnaire
    hover_cmd = IBusChannelValues(
        throttle=0.5,  # 50% throttle
        roll=0.0,      # Centre
        pitch=0.0,     # Centre
        yaw=0.0        # Centre
    )
    
    try:
        response = client.send_control_command(hover_cmd)
        print(f"✅ Commande de vol stationnaire envoyée: {response}")
    except Exception as e:
        print(f"❌ Erreur lors de l'envoi de la commande: {e}")


def demo_channel_control(client: IBusClient):
    """Démonstration du contrôle des canaux individuels."""
    print("\n🔄 Test de contrôle des canaux...")
    
    # Contrôle du throttle
    try:
        response = client.set_channel_value(0, 0.7)  # 70% throttle
        print(f"✅ Throttle à 70%: {response}")
        
        # Contrôle du roll
        response = client.set_channel_value(1, 0.3)  # 30% roll positif
        print(f"✅ Roll à 30%: {response}")
        
    except Exception as e:
        print(f"❌ Erreur lors du contrôle des canaux: {e}")


def demo_safety_features(client: IBusClient):
    """Démonstration des fonctionnalités de sécurité."""
    print("\n🔄 Test des fonctionnalités de sécurité...")
    
    try:
        # Arrêt d'urgence
        response = client.emergency_stop()
        print(f"✅ Arrêt d'urgence: {response}")
        
        # Vérification du statut
        status = client.get_server_status()
        print(f"✅ Statut du serveur: {status}")
        
    except Exception as e:
        print(f"❌ Erreur lors des tests de sécurité: {e}")


def demo_utility_functions():
    """Démonstration des fonctions utilitaires."""
    print("\n🔄 Test des fonctions utilitaires...")
    
    # Test de normalisation
    from src.utils.ibus_client import normalize_stick_to_ibus, normalize_throttle_to_ibus
    
    # Normalisation d'un stick
    stick_value = 0.8
    ibus_value = normalize_stick_to_ibus(stick_value)
    print(f"✅ Stick {stick_value} -> iBus {ibus_value}")
    
    # Normalisation du throttle
    throttle_value = 0.6
    ibus_value = normalize_throttle_to_ibus(throttle_value)
    print(f"✅ Throttle {throttle_value} -> iBus {ibus_value}")


def main():
    """Fonction principale de démonstration."""
    print("🚁 Démonstration du client iBus")
    print("=" * 50)
    
    # Configuration du client
    base_url = "http://localhost:8000"  # Ajustez selon votre configuration
    client = IBusClient(base_url)
    
    try:
        # Test de connexion
        print("🔌 Test de connexion au serveur...")
        status = client.get_server_status()
        print(f"✅ Serveur connecté: {status}")
        
        # Exécution des démonstrations
        demo_basic_control(client)
        demo_channel_control(client)
        demo_safety_features(client)
        demo_utility_functions()
        
        print("\n🎉 Démonstration terminée avec succès !")
        
    except Exception as e:
        print(f"❌ Erreur lors de la démonstration: {e}")
        print("💡 Assurez-vous que le serveur iBus est en cours d'exécution")


if __name__ == "__main__":
    main()
