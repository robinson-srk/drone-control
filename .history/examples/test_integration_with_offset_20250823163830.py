#!/usr/bin/env python3
"""
Test d'intégration avec offset des angles
Vérifie l'impact de l'offset sur les performances du système complet
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

import numpy as np
from src.core.drone_model import DroneModel
from src.controllers.drone_controller import DroneController
from src.core.waypoint_manager import WaypointManager

def test_integration_with_offset():
    """Test d'intégration avec offset des angles"""
    print("🧪 TEST D'INTÉGRATION AVEC OFFSET DES ANGLES")
    print("=" * 60)
    
    # Créer le système complet
    drone = DroneModel()
    controller = DroneController(drone)
    waypoint_manager = WaypointManager()
    
    # Définir une mission simple
    waypoints = [
        [0, 0, 1],    # Position initiale
        [1, 0, 1],    # 1m vers l'avant
        [1, 1, 1],    # 1m vers la droite
        [0, 1, 1],    # 1m vers l'arrière
        [0, 0, 1]     # Retour à la position initiale
    ]
    
    waypoint_manager.set_waypoints(waypoints)
    
    print("📊 Test sans offset:")
    print("-" * 30)
    
    # Test sans offset
    drone.set_state(position=[0, 0, 1], velocity=[0, 0, 0], angles=[0, 0, 0])
    controller.reset()
    
    # Simuler quelques étapes
    errors_no_offset = []
    for step in range(100):
        current_pos = drone.position
        target_pos = waypoint_manager.get_current_waypoint()
        
        # Calculer la commande
        command = controller.compute_command(target_pos, current_pos)
        
        # Appliquer la commande
        drone.apply_command(command)
        
        # Calculer l'erreur
        error = np.linalg.norm(target_pos - current_pos)
        errors_no_offset.append(error)
        
        # Passer au waypoint suivant si nécessaire
        if error < 0.1:  # 10cm de tolérance
            waypoint_manager.next_waypoint()
            if waypoint_manager.is_mission_complete():
                break
    
    avg_error_no_offset = np.mean(errors_no_offset)
    max_error_no_offset = np.max(errors_no_offset)
    print(f"   Erreur moyenne: {avg_error_no_offset:.3f} m")
    print(f"   Erreur maximale: {max_error_no_offset:.3f} m")
    
    print(f"\n📊 Test avec offset de 10°:")
    print("-" * 30)
    
    # Test avec offset de 10 degrés
    offset_rad = np.radians(10.0)
    drone.set_angle_offset(roll_offset=offset_rad, pitch_offset=offset_rad, yaw_offset=offset_rad)
    
    # Réinitialiser pour le test avec offset
    drone.set_state(position=[0, 0, 1], velocity=[0, 0, 0], angles=[0, 0, 0])
    controller.reset()
    waypoint_manager.reset()
    
    # Simuler avec offset
    errors_with_offset = []
    for step in range(100):
        current_pos = drone.position
        target_pos = waypoint_manager.get_current_waypoint()
        
        # Calculer la commande
        command = controller.compute_command(target_pos, current_pos)
        
        # Appliquer la commande
        drone.apply_command(command)
        
        # Calculer l'erreur
        error = np.linalg.norm(target_pos - current_pos)
        errors_with_offset.append(error)
        
        # Passer au waypoint suivant si nécessaire
        if error < 0.1:  # 10cm de tolérance
            waypoint_manager.next_waypoint()
            if waypoint_manager.is_mission_complete():
                break
    
    avg_error_with_offset = np.mean(errors_with_offset)
    max_error_with_offset = np.max(errors_with_offset)
    print(f"   Erreur moyenne: {avg_error_with_offset:.3f} m")
    print(f"   Erreur maximale: {max_error_with_offset:.3f} m")
    
    print(f"\n🔍 Comparaison des performances:")
    print("-" * 30)
    error_diff_avg = avg_error_with_offset - avg_error_no_offset
    error_diff_max = max_error_with_offset - max_error_no_offset
    
    print(f"   Différence d'erreur moyenne: {error_diff_avg:+.3f} m")
    print(f"   Différence d'erreur maximale: {error_diff_max:+.3f} m")
    
    if error_diff_avg > 0:
        print(f"   ⚠️  L'offset dégrade les performances moyennes")
    else:
        print(f"   ✅ L'offset améliore les performances moyennes")
    
    if error_diff_max > 0:
        print(f"   ⚠️  L'offset augmente l'erreur maximale")
    else:
        print(f"   ✅ L'offset réduit l'erreur maximale")
    
    # Vérifier que l'offset est bien appliqué
    perceived_state = drone.get_perceived_state()
    print(f"\n📊 Vérification de l'offset:")
    print(f"   Offset configuré: {np.degrees(drone.get_angle_offset())}°")
    print(f"   Offset dans l'état perçu: {np.degrees(perceived_state['angle_offset'])}°")
    
    return True

if __name__ == "__main__":
    test_integration_with_offset()
