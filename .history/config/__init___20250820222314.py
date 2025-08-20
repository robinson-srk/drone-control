"""
Configuration centralisée du système de drone
"""

from .settings import *
from .development import *
from .tools import *

__all__ = [
    # Settings
    'SIMULATION_CONFIG',
    'CONTROLLER_CONFIG', 
    'INTERFACE_CONFIG',
    'ORCHESTRATOR_CONFIG',
    'TEST_CONFIG',
    'SENSOR_CONFIG',
    'COMMAND_CONFIG',
    
    # Development
    'LINTING_CONFIG',
    'TESTING_CONFIG',
    'PRE_COMMIT_CONFIG',
    'ENVIRONMENT_CONFIG',
    
    # Tools
    'QUALITY_TOOLS',
    'TESTING_TOOLS',
    'BUILD_TOOLS',
    'DOC_TOOLS'
]
