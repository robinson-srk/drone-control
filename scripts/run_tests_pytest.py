#!/usr/bin/env python3
"""
Script pour exécuter les tests avec pytest en utilisant le venv_py39
"""

import subprocess
import sys
import os
from pathlib import Path

def get_venv_python():
    """Retourne le chemin vers Python dans venv_py39"""
    project_root = Path(__file__).parent.parent
    venv_python = project_root / "venv_py39" / "Scripts" / "python.exe"
    
    if not venv_python.exists():
        # Essayer le chemin Unix/Linux
        venv_python = project_root / "venv_py39" / "bin" / "python"
    
    if not venv_python.exists():
        raise FileNotFoundError(f"Python du venv_py39 non trouvé: {venv_python}")
    
    return str(venv_python)

def run_tests(test_markers=None, verbose=True):
    """Exécute les tests avec pytest"""
    try:
        python_path = get_venv_python()
        print(f"[INFO] Utilisation de Python: {python_path}")
        
        # Commande de base
        cmd = [python_path, "-m", "pytest"]
        
        # Ajouter les marqueurs si spécifiés
        if test_markers:
            cmd.extend(["-m", test_markers])
        
        # Options
        if verbose:
            cmd.append("-v")
        
        cmd.extend([
            "--tb=short",
            "--disable-warnings",
            "-x",  # Arrêter au premier échec
            "tests/"
        ])
        
        print(f"[TEST] Commande: {' '.join(cmd)}")
        
        # Exécuter les tests
        result = subprocess.run(cmd, cwd=Path(__file__).parent.parent)
        return result.returncode == 0
        
    except Exception as e:
        print(f"[ERROR] Erreur lors de l'execution des tests: {e}")
        return False

def main():
    """Fonction principale"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Executer les tests avec pytest")
    parser.add_argument("--markers", "-m", help="Marqueurs pytest (ex: unit, integration)")
    parser.add_argument("--quiet", "-q", action="store_true", help="Mode silencieux")
    
    args = parser.parse_args()
    
    print("[TEST] EXECUTION DES TESTS AVEC PYTEST")
    print("=" * 50)
    
    success = run_tests(
        test_markers=args.markers,
        verbose=not args.quiet
    )
    
    if success:
        print("\n[OK] Tous les tests sont passes !")
        sys.exit(0)
    else:
        print("\n[FAIL] Certains tests ont echoue")
        sys.exit(1)

if __name__ == "__main__":
    main()
