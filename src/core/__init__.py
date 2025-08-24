#!/usr/bin/env python3
"""
Module core du drone
"""

from .drone_model import (
    DroneModel,
    DroneStateT265,
    Translation3D,
    LinearVelocity3D,
    LinearAcceleration3D,
    AngularVelocity3D,
    AngularAcceleration3D,
    QuaternionXYZW
)
from .controllers_robust_offsets import DroneControllerRobust
from .controllers import DroneController, PIDController

__all__ = [
    # Core classes
    'DroneModel',
    'DroneController',
    'DroneControllerRobust',
    'PIDController',
    
    # New T265-style dataclasses
    'DroneStateT265',
    'Translation3D',
    'LinearVelocity3D',
    'LinearAcceleration3D',
    'AngularVelocity3D',
    'AngularAcceleration3D',
    'QuaternionXYZW',
]
