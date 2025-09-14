#!/usr/bin/env python3
"""
Script d'installation des hooks Git pour l'automatisation des tests avec pytest
"""

import os
import shutil
import stat
from pathlib import Path

def install_pre_commit_hook():
    """Installe le hook pre-commit"""
    print("🔧 Installation du hook pre-commit Git...")
    
    # Vérifier que nous sommes dans un dépôt Git
    if not Path(".git").exists():
        print("❌ Erreur: Ce script doit être exécuté dans un dépôt Git")
        return False
    
    # Chemin du hook
    hook_path = Path(".git/hooks/pre-commit")
    
    # Vérifier si le hook existe déjà
    if hook_path.exists():
        print("⚠️  Le hook pre-commit existe déjà")
        response = input("Voulez-vous le remplacer ? (y/N): ")
        if response.lower() != 'y':
            print("Installation annulée")
            return False
    
    # Le hook est déjà créé, on vérifie juste qu'il est exécutable
    if hook_path.exists():
        # Rendre exécutable
        hook_path.chmod(hook_path.stat().st_mode | stat.S_IEXEC)
        print("✅ Hook pre-commit configuré et rendu exécutable")
    else:
        print("❌ Le hook pre-commit n'existe pas. Exécutez d'abord la création du hook.")
        return False
    
    return True

def test_venv_py39():
    """Teste que le venv_py39 fonctionne"""
    print("\n🐍 Test du venv_py39...")
    
    project_root = Path(__file__).parent.parent
    venv_python = project_root / "venv_py39" / "Scripts" / "python.exe"
    
    if not venv_python.exists():
        # Essayer le chemin Unix/Linux
        venv_python = project_root / "venv_py39" / "bin" / "python"
    
    if not venv_python.exists():
        print("❌ Le venv_py39 n'existe pas")
        return False
    
    # Tester l'import de pytest
    try:
        import subprocess
        result = subprocess.run([str(venv_python), "-c", "import pytest; print('pytest version:', pytest.__version__)"], 
                              capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ venv_py39 fonctionne: {result.stdout.strip()}")
            return True
        else:
            print(f"❌ Erreur avec venv_py39: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ Erreur lors du test: {e}")
        return False

def test_hook():
    """Teste le hook installé"""
    print("\n🧪 Test du hook pre-commit...")
    
    hook_path = Path(".git/hooks/pre-commit")
    if not hook_path.exists():
        print("❌ Le hook n'existe pas")
        return False
    
    if not os.access(hook_path, os.X_OK):
        print("❌ Le hook n'est pas exécutable")
        return False
    
    print("✅ Le hook est installé et exécutable")
    return True

def show_usage():
    """Affiche les instructions d'utilisation"""
    print("\n📖 INSTRUCTIONS D'UTILISATION")
    print("=" * 50)
    print("Le hook pre-commit est maintenant configuré.")
    print("Il s'exécutera automatiquement avant chaque commit.")
    print("")
    print("🔄 Pour tester:")
    print("   git add .")
    print("   git commit -m \"test du hook\"")
    print("")
    print("🧪 Pour exécuter les tests manuellement:")
    print("   python scripts/run_tests_pytest.py")
    print("   python scripts/run_tests_pytest.py --markers unit")
    print("   python scripts/run_tests_pytest.py --markers integration")
    print("")
    print("🚫 Pour contourner temporairement (non recommandé):")
    print("   git commit --no-verify -m \"message\"")
    print("")
    print("🔧 Pour désinstaller:")
    print("   rm .git/hooks/pre-commit")
    print("")
    print("📝 Les tests exécutés incluent:")
    print("   - Tests unitaires (rapides) - automatiques au commit")
    print("   - Tests d'intégration - manuels")
    print("   - Tests lents - manuels")
    print("   - Tests nécessitant du matériel - manuels")

def main():
    """Fonction principale"""
    print("🚀 INSTALLATION DES HOOKS GIT POUR TESTS AUTOMATIQUES")
    print("=" * 60)
    
    # Tester le venv_py39
    if not test_venv_py39():
        print("\n❌ Problème avec venv_py39")
        return
    
    # Installer le hook
    if install_pre_commit_hook():
        # Tester l'installation
        if test_hook():
            show_usage()
            print("\n🎉 Installation terminée avec succès !")
        else:
            print("\n❌ Problème lors du test du hook")
    else:
        print("\n❌ Installation échouée")

if __name__ == "__main__":
    main()
