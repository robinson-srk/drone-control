#!/usr/bin/env python3
"""
Script de linting manuel pour le projet drone FPV
Utilise flake8, black et isort pour vérifier et formater le code
"""

import subprocess
import sys
import os
from pathlib import Path


def run_command(command, description):
    """Exécute une commande et affiche le résultat"""
    print(f"🔍 {description}...")
    print(f"   Commande: {' '.join(command)}")
    
    try:
        result = subprocess.run(command, capture_output=True, text=True, check=False)
        
        if result.returncode == 0:
            print(f"✅ {description} - Succès")
            if result.stdout.strip():
                print(f"   Sortie: {result.stdout.strip()}")
        else:
            print(f"❌ {description} - Erreurs trouvées")
            if result.stdout.strip():
                print(f"   Sortie: {result.stdout.strip()}")
            if result.stderr.strip():
                print(f"   Erreur: {result.stderr.strip()}")
        
        return result.returncode == 0
    except FileNotFoundError:
        print(f"❌ {description} - Outil non trouvé")
        return False
    except Exception as e:
        print(f"❌ {description} - Erreur: {e}")
        return False


def main():
    """Fonction principale"""
    print("=" * 60)
    print("🧹 LINTING DU PROJET DRONE FPV")
    print("=" * 60)
    
    # Vérifier qu'on est dans le bon répertoire
    if not Path("src/drone_model.py").exists():
        print("❌ Erreur: Ce script doit être exécuté depuis la racine du projet")
        sys.exit(1)
    
    # Chemins à analyser
    paths = ["src/", "tests/", "drone_simulator.py", "validate_drone_system.py"]
    
    # Vérifier que les outils sont installés
    venv_python = Path("venv/Scripts/python.exe")
    if not venv_python.exists():
        venv_python = Path("venv/bin/python")
    
    if not venv_python.exists():
        print("❌ Erreur: Environnement virtuel non trouvé")
        sys.exit(1)
    
    success_count = 0
    total_checks = 0
    
    # 1. Vérification avec flake8
    total_checks += 1
    if run_command([str(venv_python), "-m", "flake8"] + paths, "Vérification du style avec flake8"):
        success_count += 1
    
    print()
    
    # 2. Vérification du formatage avec black (mode check)
    total_checks += 1
    if run_command([str(venv_python), "-m", "black", "--check", "--diff"] + paths, "Vérification du formatage avec black"):
        success_count += 1
    
    print()
    
    # 3. Vérification du tri des imports avec isort (mode check)
    total_checks += 1
    if run_command([str(venv_python), "-m", "isort", "--check-only", "--diff"] + paths, "Vérification du tri des imports avec isort"):
        success_count += 1
    
    print()
    print("=" * 60)
    print("📊 RÉSULTATS DU LINTING")
    print("=" * 60)
    print(f"✅ Vérifications réussies: {success_count}/{total_checks}")
    print(f"❌ Vérifications échouées: {total_checks - success_count}/{total_checks}")
    
    if success_count == total_checks:
        print("🎉 Tous les checks de linting sont passés !")
        return 0
    else:
        print("⚠️ Certaines vérifications ont échoué")
        print("\n💡 Pour corriger automatiquement les erreurs de formatage:")
        print(f"   {venv_python} -m black {' '.join(paths)}")
        print(f"   {venv_python} -m isort {' '.join(paths)}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
