#!/usr/bin/env python3
"""
Module core du drone
"""

from src.core.drone_model import (
    DroneModel,
    DroneStateT265,
    Translation3D,
    LinearVelocity3D,
    LinearAcceleration3D,
    AngularVelocity3D,
    AngularAcceleration3D,
    QuaternionXYZW
)
from src.core.controllers_robust_offsets import DroneControllerRobust, PIDController

__all__ = [
    # Core classes
    'DroneModel',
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
