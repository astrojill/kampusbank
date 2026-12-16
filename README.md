# KampusBank

Application de gestion bancaire en Python pour la banque fictive KampusBank :
les clients gèrent leurs comptes et leurs opérations, les administrateurs
supervisent l'ensemble. Interface graphique Tkinter, données en JSON.

Auteur : Philippe Peng

## Fonctionnalités

**Espace client** : inscription, connexion, tableau de bord, modification du
profil et du mot de passe, ouverture de comptes (compte courant, Livret A, PEL),
détail et suppression d'un compte, dépôt, retrait, virement entre ses comptes
ou vers un autre client par IBAN, historique filtrable par compte, type et période.

**Espace administrateur** : statistiques, liste et recherche combinée des clients
(nom, email, numéro de compte), fiche client modifiable, suppression d'un client,
liste de tous les comptes, blocage et déblocage, historique d'un compte et
annulation de sa dernière opération.

## Prérequis

- Python 3.12 ou plus récent (Tkinter est inclus dans l'installateur Windows de python.org)
- Git

## Installation (Windows 11, PowerShell)

```powershell
# 1. Se placer dans le dossier du projet (celui qui contient pyproject.toml)
cd kampusbank

# 2. Créer et activer l'environnement virtuel
py -m venv .venv
.venv\Scripts\Activate.ps1

# 3. Installer le projet et les outils de développement
pip install -e ".[dev]"
```

Si PowerShell refuse d'exécuter `Activate.ps1`, lancer une fois :
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

## Lancement

```powershell
python -m kampusbank
```

Au premier lancement, le fichier `donnees/kampusbank.json` est créé avec
l'administrateur décrit dans `kampusbank.toml`.

### Données de démonstration

```powershell
python -m kampusbank.demo               # si aucune donnée n'existe encore
python -m kampusbank.demo --remplacer   # efface les données existantes et recommence
```

Le script crée, en passant par les services (donc en respectant toutes les
règles) : 5 clients, 10 comptes, 74 transactions réparties sur trois mois,
une annulation et un compte bloqué.

| Rôle | Email | Mot de passe |
|---|---|---|
| Administrateur | admin@kampusbank.fr | Admin1234 |
| Clients | alice.martin@example.com, bob.durand@example.com, chloe.bernard@example.com, david.petit@example.com, emma.leroy@example.com | Demo2026 |

## Tests et vérifications

```powershell
pytest                  # tests automatisés (320 tests)
pytest --cov            # les mêmes, avec la couverture de code (99 %)
mypy                    # vérification des types (mode strict)
ruff check .            # PEP 8, imports, docstrings
ruff format --check .   # mise en forme
```

La couverture est mesurée sur tout le code sauf les fenêtres Tkinter
(`ihm/vues/`, `ihm/controleurs/`, `ihm/fenetre.py`, `__main__.py`), qui ne
peuvent pas être testées sans écran et ont été vérifiées à la main.

Les tests n'utilisent jamais le vrai fichier de données : chacun travaille dans
un dossier temporaire (`tmp_path`). Chaque règle de gestion RG1 à RG17 a au
moins un test, dont le nom commence par `test_rgN_`.

## Configuration : `kampusbank.toml`

| Section | Paramètre | Rôle |
|---|---|---|
| `[persistance]` | `type` | Type de stockage (`json`) |
| | `fichier_donnees` | Fichier de données, relatif au fichier de configuration |
| `[securite]` | `max_echecs_connexion` | RG3 : échecs avant blocage (5) |
| | `duree_blocage_minutes` | RG3 : durée du blocage (15) |
| | `cout_bcrypt` | Coût du hachage des mots de passe |
| `[admin_initial]` | `nom`, `prenom`, `email`... | Administrateur créé au premier lancement |

Un autre fichier peut être utilisé : `python -m kampusbank chemin\vers\fichier.toml`.

## Architecture

```
src/kampusbank/
├── domaine/       Modèle métier : User, CompteBancaire et sous-classes, Transaction,
│                  exceptions, validation. N'importe ni tkinter ni json.
├── service/       Opérations et règles de gestion : authentification, profil,
│                  comptes, opérations, administration, session.
├── persistance/   Depot (classe abstraite) et DepotJson.
├── ihm/           Interface Tkinter en MVC : vues/ (affichage), controleurs/
│                  (appel des services), presentation.py (objets -> texte).
├── config/        Lecture de kampusbank.toml.
├── assemblage.py  Injection des dépendances : crée et relie tous les objets.
├── demo.py        Données de démonstration.
└── __main__.py    Point d'entrée (python -m kampusbank).
```

Sens des dépendances : `ihm` → `service` → `persistance` → `domaine`.
L'interface n'appelle que les services ; les vues ne connaissent que du texte.

## Où trouver les règles de gestion

| Règles | Fichier principal |
|---|---|
| RG1 (hachage), RG3 (blocage) | `service/authentification.py`, `service/hachage.py`, `domaine/utilisateur.py` |
| RG2 (accès) | `service/session.py` (`exiger_connexion`, `exiger_admin`) |
| RG4 (IBAN) | `domaine/iban.py`, `service/comptes.py` |
| RG5, RG6, RG7 (comptes) | `domaine/compte.py`, `service/comptes.py` |
| RG8 à RG12 (opérations) | `service/operations.py`, `domaine/compte.py` |
| RG13 (annulation) | `service/operations.py` (`annuler_derniere_operation`) |
| RG14 à RG17 (validation) | `domaine/validation.py` |

## Documentation (`docs/`)

| Fichier | Contenu |
|---|---|
| `diagramme_classes_complet.png` | Diagramme de classes UML de toute l'application |
| `diagramme_classes.puml` | Sa source PlantUML (aperçu dans VS Code avec l'extension « PlantUML ») |
| `uml_modele_metier.png` | Diagramme de classes du modèle métier (domaine) |
| `uml_services_persistance_ihm.png` | Diagramme des services, de la persistance et de l'interface |
| `hierarchie_exceptions.png` | Arbre des exceptions métier |

Le dossier de conception (EC1 à EC10) est fourni à part, en PDF ou Word.

## Choix de conception à connaître

- **Plafonds de solde** : Livret A 22 950 €, PEL 61 200 €, aucun pour le compte
  courant. Ce n'est pas demandé par le cahier des charges : c'est la partie
  abstraite de `CompteBancaire` que chaque sous-classe définit.
- **Statistiques** : « somme totale des dépôts » est affichée de deux façons,
  le total des opérations de dépôt et le total des soldes.
- **Suppression d'un client** : possible seulement si tous ses comptes sont à
  0,00 € (prolongement de la RG6). Son historique est conservé.
- **Annulation (RG13)** : refusée si la dernière opération est déjà une
  annulation, ou si un compte concerné est bloqué (RG7).
- **Montants** : toujours en `Decimal`, enregistrés en texte dans le JSON.
