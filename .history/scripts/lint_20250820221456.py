#!/usr/bin/env python3
"""
Script de linting et formatage du code
Utilise la configuration centralisée
"""

import subprocess
import sys
import os
from pathlib import Path

# Ajouter le répertoire config au path
config_dir = Path(__file__).parent.parent / "config"
sys.path.insert(0, str(config_dir))

try:
    from config import LINTING_CONFIG, QUALITY_TOOLS
except ImportError:
    print("❌ Impossible d'importer la configuration")
    sys.exit(1)


def run_command(command, description):
    """Exécute une commande et affiche le résultat"""
    print(f"\n🔧 {description}...")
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
    print("🧹 LINTING ET FORMATAGE DU CODE")
    print("=" * 50)
    
    # Vérifier que nous sommes dans le bon répertoire
    if not Path("src").exists():
        print("❌ Ce script doit être exécuté depuis la racine du projet")
        sys.exit(1)
    
    success = True
    
    # 1. Black (formatage)
    black_config = QUALITY_TOOLS['black']['config_file']
    if Path(black_config).exists():
        success &= run_command(
            f"black --config {black_config} src tests examples",
            "Formatage avec Black"
        )
    else:
        success &= run_command(
            "black src tests examples",
            "Formatage avec Black (config par défaut)"
        )
    
    # 2. isort (tri des imports)
    isort_config = QUALITY_TOOLS['isort']['config_file']
    if Path(isort_config).exists():
        success &= run_command(
            f"isort --settings {isort_config} src tests examples",
            "Tri des imports avec isort"
        )
    else:
        success &= run_command(
            "isort src tests examples",
            "Tri des imports avec isort (config par défaut)"
        )
    
    # 3. Flake8 (linting)
    flake8_config = QUALITY_TOOLS['flake8']['config_file']
    if Path(flake8_config).exists():
        success &= run_command(
            f"flake8 --config {flake8_config} src tests examples",
            "Vérification avec Flake8"
        )
    else:
        success &= run_command(
            "flake8 src tests examples",
            "Vérification avec Flake8 (config par défaut)"
        )
    
    # 4. MyPy (vérification de types)
    mypy_config = QUALITY_TOOLS['mypy']['config_file']
    if Path(mypy_config).exists():
        success &= run_command(
            f"mypy --config-file {mypy_config} src",
            "Vérification de types avec MyPy"
        )
    else:
        success &= run_command(
            "mypy src",
            "Vérification de types avec MyPy (config par défaut)"
        )
    
    # Résumé
    print("\n" + "=" * 50)
    if success:
        print("🎉 Tous les outils de qualité ont été exécutés avec succès !")
        print("✅ Le code est maintenant propre et bien formaté")
    else:
        print("⚠️  Certains outils ont échoué")
        print("🔧 Vérifiez les erreurs ci-dessus et corrigez-les")
        sys.exit(1)


if __name__ == "__main__":
    main()
