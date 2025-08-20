#!/usr/bin/env python3
"""
Script pour nettoyer le projet
Supprime les fichiers temporaires et générés
"""

import shutil
import os
from pathlib import Path


def clean_directory(directory, description):
    """Nettoie un répertoire"""
    if directory.exists():
        print(f"🧹 Nettoyage de {description}...")
        try:
            shutil.rmtree(directory)
            print(f"✅ {description} supprimé")
        except Exception as e:
            print(f"❌ Erreur lors de la suppression de {description}: {e}")
    else:
        print(f"ℹ️  {description} n'existe pas, ignoré")


def clean_file(file_path, description):
    """Nettoie un fichier"""
    if file_path.exists():
        print(f"🧹 Suppression de {description}...")
        try:
            file_path.unlink()
            print(f"✅ {description} supprimé")
        except Exception as e:
            print(f"❌ Erreur lors de la suppression de {description}: {e}")
    else:
        print(f"ℹ️  {description} n'existe pas, ignoré")


def main():
    """Fonction principale"""
    print("🧹 NETTOYAGE DU PROJET")
    print("=" * 50)
    
    # Vérifier que nous sommes dans le bon répertoire
    if not Path("src").exists():
        print("❌ Ce script doit être exécuté depuis la racine du projet")
        return
    
    # Répertoires à nettoyer
    directories_to_clean = [
        (Path("__pycache__"), "Cache Python racine"),
        (Path("src/__pycache__"), "Cache Python src"),
        (Path("tests/__pycache__"), "Cache Python tests"),
        (Path("venv/__pycache__"), "Cache Python venv"),
        (Path("build"), "Répertoire de build"),
        (Path("dist"), "Répertoire de distribution"),
        (Path("*.egg-info"), "Informations d'egg"),
        (Path("coverage_html"), "Rapport de couverture HTML"),
        (Path("results"), "Résultats de simulation"),
    ]
    
    # Fichiers à nettoyer
    files_to_clean = [
        (Path("*.pyc"), "Fichiers Python compilés"),
        (Path("*.pyo"), "Fichiers Python optimisés"),
        (Path("*.pyd"), "Fichiers Python dynamiques"),
        (Path("*.so"), "Bibliothèques partagées"),
        (Path("*.dll"), "Bibliothèques Windows"),
        (Path("*.exe"), "Exécutables Windows"),
        (Path("*.log"), "Fichiers de log"),
        (Path("*.tmp"), "Fichiers temporaires"),
        (Path("*.bak"), "Fichiers de sauvegarde"),
        (Path("coverage.xml"), "Rapport de couverture XML"),
        (Path("tatus"), "Fichier temporaire"),
    ]
    
    # Nettoyer les répertoires
    for directory, description in directories_to_clean:
        if "*" in str(directory):
            # Pattern glob
            for path in Path(".").glob(str(directory)):
                clean_directory(path, description)
        else:
            clean_directory(directory, description)
    
    # Nettoyer les fichiers
    for file_pattern, description in files_to_clean:
        if "*" in str(file_pattern):
            # Pattern glob
            for path in Path(".").glob(str(file_pattern)):
                clean_file(path, description)
        else:
            clean_file(file_pattern, description)
    
    # Nettoyer les caches Python dans tous les sous-répertoires
    print("\n🔍 Recherche de caches Python dans les sous-répertoires...")
    for pycache_dir in Path(".").rglob("__pycache__"):
        clean_directory(pycache_dir, f"Cache Python: {pycache_dir}")
    
    # Nettoyer les fichiers .pyc dans tous les sous-répertoires
    print("\n🔍 Recherche de fichiers .pyc dans les sous-répertoires...")
    for pyc_file in Path(".").rglob("*.pyc"):
        clean_file(pyc_file, f"Fichier compilé: {pyc_file}")
    
    print("\n" + "=" * 50)
    print("🎉 Nettoyage terminé !")
    print("✅ Le projet est maintenant propre")


if __name__ == "__main__":
    main()
