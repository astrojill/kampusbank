# KampusBank

Application de gestion bancaire en Python pour la banque fictive KampusBank.

Auteur : Philippe Peng

## Installation (Windows 11, PowerShell)

Python 3.12 ou plus récent est requis.

```powershell
# 1. Se placer dans le dossier du projet
cd kampusbank

# 2. Créer l'environnement virtuel
py -m venv .venv

# 3. L'activer
.venv\Scripts\Activate.ps1

# 4. Installer le projet et les outils de développement
pip install -e ".[dev]"
```

Si PowerShell refuse d'exécuter `Activate.ps1`, lancer une fois :
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

## Tests et vérifications

```powershell
pytest          # tests automatisés
mypy            # vérification des types
ruff check .    # style PEP 8
```

## Configuration

Les paramètres sont dans `kampusbank.toml` : fichier de données, seuils de
blocage après échecs de connexion, administrateur initial.

## Lancement

Disponible à partir de l'étape d'interface graphique.
