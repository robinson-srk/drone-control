#!/usr/bin/env python3
"""
Test rapide des composants principaux
"""

from src.core.drone_model import DroneModel, DroneParameters, DroneState
from src.core.controllers import DroneController, PIDController
import numpy as np

print('Test rapide des composants principaux...')

# Test DroneModel avec dataclasses
params = DroneParameters(mass=2.0, dt=0.02)
drone = DroneModel(params=params)
print(f'DroneModel initialise: masse={drone.mass}kg, dt={drone.dt}s')

# Test des proprietes
drone.position = [1.0, 2.0, 3.0]
print(f'Position definie: {drone.position}')

# Test DroneController
controller = DroneController(mass=2.0)
print('DroneController initialise')

# Test simulation rapide
state = drone.get_state()
thrust, torques = controller.compute_control(state, [0, 0, 1], dt=0.02)
drone.step(thrust, torques)
print(f'Simulation step reussie: position={drone.position}')

# Test etat percu avec bruit
perceived = drone.get_perceived_state()
print(f'Etat percu avec bruit disponible: {list(perceived.keys())}')

print('Tous les composants fonctionnent correctement!')
