#!/usr/bin/env python3
"""
Script pour exécuter les tests du système de drone
"""

import subprocess
import sys
import os
from pathlib import Path

# Ajouter le répertoire config au path
config_dir = Path(__file__).parent.parent / "config"
sys.path.insert(0, str(config_dir))

try:
    from config import TESTING_CONFIG, TESTING_TOOLS
except ImportError:
    print("❌ Impossible d'importer la configuration")
    sys.exit(1)


def run_command(command, description):
    """Exécute une commande et affiche le résultat"""
    print(f"\n🧪 {description}...")
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ {description} réussi")
            if result.stdout.strip():
                print(result.stdout)
        else:
            print(f"❌ {description} échoué")
            if result.stderr.strip():
                print(result.stderr)
        return result.returncode == 0
    except Exception as e:
        print(f"❌ Erreur lors de {description}: {e}")
        return False


def main():
    """Fonction principale"""
    print("🧪 EXÉCUTION DES TESTS DU SYSTÈME DE DRONE")
    print("=" * 50)
    
    # Vérifier que nous sommes dans le bon répertoire
    if not Path("src").exists():
        print("❌ Ce script doit être exécuté depuis la racine du projet")
        sys.exit(1)
    
    success = True
    
    # 1. Tests unitaires
    pytest_config = TESTING_TOOLS['pytest']['config_file']
    if Path(pytest_config).exists():
        success &= run_command(
            f"pytest --config {pytest_config}",
            "Tests unitaires avec pytest"
        )
    else:
        success &= run_command(
            "pytest",
            "Tests unitaires avec pytest (config par défaut)"
        )
    
    # 2. Tests avec couverture
    coverage_config = TESTING_TOOLS['coverage']['config_file']
    if Path(coverage_config).exists():
        success &= run_command(
            f"pytest --cov=src --cov-report=term-missing --cov-report=html --cov-report=xml",
            "Tests avec couverture de code"
        )
    else:
        success &= run_command(
            "pytest --cov=src --cov-report=term-missing --cov-report=html --cov-report=xml",
            "Tests avec couverture de code (config par défaut)"
        )
    
    # Résumé
    print("\n" + "=" * 50)
    if success:
        print("🎉 Tous les tests ont été exécutés avec succès !")
        print("✅ Le système de drone fonctionne correctement")
        print("📊 Rapport de couverture généré dans coverage_html/")
    else:
        print("⚠️  Certains tests ont échoué")
        print("🔧 Vérifiez les erreurs ci-dessus et corrigez-les")
        sys.exit(1)


if __name__ == "__main__":
    main()
