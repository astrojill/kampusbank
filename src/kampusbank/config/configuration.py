"""Lecture du fichier de configuration kampusbank.toml (EC7).

Le fichier est lu avec ``tomllib`` (module standard de Python) puis transformé
en objets Python typés (dataclasses). Le reste de l'application ne manipule que
ces objets, jamais le fichier lui-même.
"""

import tomllib
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from kampusbank.domaine.exceptions import ConfigurationError

NOM_FICHIER_PAR_DEFAUT = "kampusbank.toml"


@dataclass(frozen=True)
class ConfigPersistance:
    """Paramètres de stockage des données."""

    type: str
    fichier_donnees: Path


@dataclass(frozen=True)
class ConfigSecurite:
    """Paramètres de sécurité (RG3 et hachage)."""

    max_echecs_connexion: int
    duree_blocage_minutes: int
    cout_bcrypt: int


@dataclass(frozen=True)
class ConfigAdminInitial:
    """Administrateur créé automatiquement au premier lancement."""

    nom: str
    prenom: str
    email: str
    telephone: str
    adresse: str
    date_naissance: date
    mot_de_passe: str


@dataclass(frozen=True)
class Configuration:
    """Configuration complète de l'application."""

    persistance: ConfigPersistance
    securite: ConfigSecurite
    admin_initial: ConfigAdminInitial


def charger_configuration(chemin: Path | str = NOM_FICHIER_PAR_DEFAUT) -> Configuration:
    """Lit le fichier TOML et renvoie la configuration.

    Le chemin du fichier de données est relatif au dossier du fichier de
    configuration : l'application fonctionne quel que soit le dossier depuis
    lequel on la lance.

    Lève ConfigurationError si le fichier est absent, mal écrit ou incomplet.
    """
    chemin = Path(chemin)
    try:
        with chemin.open("rb") as fichier:
            donnees = tomllib.load(fichier)
    except FileNotFoundError:
        raise ConfigurationError(f"Fichier de configuration introuvable : {chemin}") from None
    except tomllib.TOMLDecodeError as erreur:
        raise ConfigurationError(f"Fichier de configuration mal écrit : {erreur}") from None

    dossier = chemin.resolve().parent

    persistance = _lire_section(donnees, "persistance")
    securite = _lire_section(donnees, "securite")
    admin = _lire_section(donnees, "admin_initial")

    configuration = Configuration(
        persistance=ConfigPersistance(
            type=_lire_texte(persistance, "type"),
            fichier_donnees=dossier / _lire_texte(persistance, "fichier_donnees"),
        ),
        securite=ConfigSecurite(
            max_echecs_connexion=_lire_entier(securite, "max_echecs_connexion"),
            duree_blocage_minutes=_lire_entier(securite, "duree_blocage_minutes"),
            cout_bcrypt=_lire_entier(securite, "cout_bcrypt"),
        ),
        admin_initial=ConfigAdminInitial(
            nom=_lire_texte(admin, "nom"),
            prenom=_lire_texte(admin, "prenom"),
            email=_lire_texte(admin, "email"),
            telephone=_lire_texte(admin, "telephone"),
            adresse=_lire_texte(admin, "adresse"),
            date_naissance=_lire_date(admin, "date_naissance"),
            mot_de_passe=_lire_texte(admin, "mot_de_passe"),
        ),
    )
    _verifier_securite(configuration.securite)
    return configuration


def _lire_section(donnees: dict[str, Any], nom: str) -> dict[str, Any]:
    """Renvoie la section [nom] du fichier, ou lève ConfigurationError."""
    section = donnees.get(nom)
    if not isinstance(section, dict):
        raise ConfigurationError(f"Section [{nom}] absente du fichier de configuration.")
    return section


def _lire_cle(section: dict[str, Any], cle: str) -> Any:
    """Renvoie la valeur d'une clé, ou lève ConfigurationError si elle manque."""
    if cle not in section:
        raise ConfigurationError(f"Paramètre « {cle} » absent du fichier de configuration.")
    return section[cle]


def _lire_texte(section: dict[str, Any], cle: str) -> str:
    """Lit un paramètre de type texte."""
    valeur = _lire_cle(section, cle)
    if not isinstance(valeur, str):
        raise ConfigurationError(f"Le paramètre « {cle} » doit être un texte.")
    return valeur


def _lire_entier(section: dict[str, Any], cle: str) -> int:
    """Lit un paramètre de type nombre entier."""
    valeur = _lire_cle(section, cle)
    # bool est un sous-type de int : on refuse true/false là où on attend un nombre
    if not isinstance(valeur, int) or isinstance(valeur, bool):
        raise ConfigurationError(f"Le paramètre « {cle} » doit être un nombre entier.")
    return valeur


def _lire_date(section: dict[str, Any], cle: str) -> date:
    """Lit un paramètre de type date (écrit AAAA-MM-JJ dans le fichier TOML)."""
    valeur = _lire_cle(section, cle)
    if not isinstance(valeur, date):
        raise ConfigurationError(f"Le paramètre « {cle} » doit être une date AAAA-MM-JJ.")
    return valeur


def _verifier_securite(securite: ConfigSecurite) -> None:
    """Vérifie que les valeurs de sécurité sont raisonnables."""
    if securite.max_echecs_connexion < 1:
        raise ConfigurationError("max_echecs_connexion doit valoir au moins 1.")
    if securite.duree_blocage_minutes < 1:
        raise ConfigurationError("duree_blocage_minutes doit valoir au moins 1.")
    # Limites imposées par la bibliothèque bcrypt
    if not 4 <= securite.cout_bcrypt <= 31:
        raise ConfigurationError("cout_bcrypt doit être compris entre 4 et 31.")
