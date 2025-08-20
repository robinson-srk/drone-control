"""
Configuration pour le développement et la qualité du code
"""

# Configuration des outils de linting
LINTING_CONFIG = {
    'flake8': {
        'max_line_length': 100,
        'ignore': ['E203', 'W503'],
        'exclude': ['venv', '__pycache__', '.git', '.history']
    },
    'black': {
        'line_length': 100,
        'target_version': 'py39'
    },
    'isort': {
        'line_length': 100,
        'profile': 'black'
    }
}

# Configuration des tests
TESTING_CONFIG = {
    'pytest': {
        'testpaths': ['tests'],
        'python_files': ['test_*.py'],
        'python_classes': ['Test*'],
        'python_functions': ['test_*'],
        'addopts': [
            '--verbose',
            '--tb=short',
            '--strict-markers',
            '--disable-warnings'
        ]
    },
    'coverage': {
        'source': ['src'],
        'omit': ['*/tests/*', '*/venv/*', '*/__pycache__/*'],
        'branch': True,
        'report_types': ['term', 'html', 'xml']
    }
}

# Configuration des hooks pre-commit
PRE_COMMIT_CONFIG = {
    'repos': [
        {
            'repo': 'https://github.com/psf/black',
            'rev': '23.12.1',
            'hooks': [{'id': 'black', 'language_version': 'python3'}]
        },
        {
            'repo': 'https://github.com/pycqa/flake8',
            'rev': '7.0.0',
            'hooks': [{'id': 'flake8'}]
        },
        {
            'repo': 'https://github.com/pycqa/isort',
            'rev': '5.13.2',
            'hooks': [{'id': 'isort'}]
        }
    ]
}

# Configuration des environnements
ENVIRONMENT_CONFIG = {
    'development': {
        'logging_level': 'DEBUG',
        'enable_profiling': True,
        'enable_debug_mode': True
    },
    'testing': {
        'logging_level': 'INFO',
        'enable_profiling': False,
        'enable_debug_mode': False
    },
    'production': {
        'logging_level': 'WARNING',
        'enable_profiling': False,
        'enable_debug_mode': False
    }
}
