"""
Configuration des outils de développement et de build
"""

# Configuration des outils de qualité du code
QUALITY_TOOLS = {
    'black': {
        'config_file': 'pyproject.toml',
        'target_version': 'py39',
        'line_length': 100
    },
    'flake8': {
        'config_file': '.flake8',
        'max_line_length': 100,
        'ignore': ['E203', 'W503']
    },
    'isort': {
        'config_file': 'pyproject.toml',
        'profile': 'black',
        'line_length': 100
    },
    'mypy': {
        'config_file': 'pyproject.toml',
        'strict': True,
        'ignore_missing_imports': True
    }
}

# Configuration des outils de test
TESTING_TOOLS = {
    'pytest': {
        'config_file': 'pyproject.toml',
        'testpaths': ['tests'],
        'addopts': ['--verbose', '--tb=short']
    },
    'coverage': {
        'config_file': '.coveragerc',
        'source': ['src'],
        'omit': ['*/tests/*', '*/venv/*']
    }
}

# Configuration des outils de build
BUILD_TOOLS = {
    'setuptools': {
        'config_file': 'setup.py',
        'use_scm_version': True
    },
    'wheel': {
        'universal': False
    }
}

# Configuration des outils de documentation
DOC_TOOLS = {
    'sphinx': {
        'config_file': 'docs/conf.py',
        'source_dir': 'docs',
        'build_dir': 'docs/_build'
    },
    'pdoc': {
        'config_file': 'pdoc.yaml',
        'output_dir': 'docs/api'
    }
}
