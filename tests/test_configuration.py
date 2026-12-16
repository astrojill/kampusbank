"""Tests de la lecture de la configuration (EC7).

Chaque test écrit son propre fichier TOML dans un dossier temporaire
(``tmp_path``, fourni par pytest) : on n'utilise jamais le vrai fichier (EC9).
"""

from datetime import date
from pathlib import Path

import pytest

from kampusbank.config.configuration import charger_configuration
from kampusbank.domaine.exceptions import ConfigurationError

CONTENU_VALIDE = """
[persistance]
type = "json"
fichier_donnees = "donnees/test.json"

[securite]
max_echecs_connexion = 5
duree_blocage_minutes = 15
cout_bcrypt = 4

[admin_initial]
nom = "Admin"
prenom = "Kampus"
email = "admin@kampusbank.fr"
telephone = "0100000000"
adresse = "1 rue de la Banque"
date_naissance = 1980-01-01
mot_de_passe = "Admin1234"
"""


def ecrire_config(dossier: Path, contenu: str) -> Path:
    """Écrit un fichier kampusbank.toml dans le dossier et renvoie son chemin."""
    chemin = dossier / "kampusbank.toml"
    chemin.write_text(contenu, encoding="utf-8")
    return chemin


def test_lecture_configuration_valide(tmp_path: Path) -> None:
    config = charger_configuration(ecrire_config(tmp_path, CONTENU_VALIDE))
    assert config.persistance.type == "json"
    assert config.securite.max_echecs_connexion == 5
    assert config.securite.duree_blocage_minutes == 15
    assert config.admin_initial.email == "admin@kampusbank.fr"
    assert config.admin_initial.date_naissance == date(1980, 1, 1)


def test_chemin_des_donnees_relatif_au_fichier_de_config(tmp_path: Path) -> None:
    config = charger_configuration(ecrire_config(tmp_path, CONTENU_VALIDE))
    assert config.persistance.fichier_donnees == tmp_path.resolve() / "donnees" / "test.json"


def test_fichier_absent(tmp_path: Path) -> None:
    with pytest.raises(ConfigurationError, match="introuvable"):
        charger_configuration(tmp_path / "absent.toml")


def test_fichier_mal_ecrit(tmp_path: Path) -> None:
    with pytest.raises(ConfigurationError, match="mal écrit"):
        charger_configuration(ecrire_config(tmp_path, "[persistance\ntype = "))


def test_section_absente(tmp_path: Path) -> None:
    contenu = CONTENU_VALIDE.replace("[securite]", "[autre]")
    with pytest.raises(ConfigurationError, match="securite"):
        charger_configuration(ecrire_config(tmp_path, contenu))


def test_parametre_absent(tmp_path: Path) -> None:
    contenu = CONTENU_VALIDE.replace("max_echecs_connexion = 5", "")
    with pytest.raises(ConfigurationError, match="max_echecs_connexion"):
        charger_configuration(ecrire_config(tmp_path, contenu))


def test_parametre_du_mauvais_type(tmp_path: Path) -> None:
    contenu = CONTENU_VALIDE.replace("max_echecs_connexion = 5", 'max_echecs_connexion = "cinq"')
    with pytest.raises(ConfigurationError, match="nombre entier"):
        charger_configuration(ecrire_config(tmp_path, contenu))


def test_cout_bcrypt_hors_limites(tmp_path: Path) -> None:
    contenu = CONTENU_VALIDE.replace("cout_bcrypt = 4", "cout_bcrypt = 2")
    with pytest.raises(ConfigurationError, match="cout_bcrypt"):
        charger_configuration(ecrire_config(tmp_path, contenu))


def test_le_vrai_fichier_du_projet_est_valide() -> None:
    """Le fichier kampusbank.toml livré avec le projet doit se lire sans erreur."""
    racine = Path(__file__).resolve().parent.parent
    config = charger_configuration(racine / "kampusbank.toml")
    assert config.persistance.type == "json"


@pytest.mark.parametrize(
    ("ancien", "nouveau", "message"),
    [
        ('type = "json"', "type = 3", "texte"),
        ("date_naissance = 1980-01-01", 'date_naissance = "hier"', "date"),
        ("max_echecs_connexion = 5", "max_echecs_connexion = 0", "max_echecs_connexion"),
        ("duree_blocage_minutes = 15", "duree_blocage_minutes = 0", "duree_blocage_minutes"),
    ],
)
def test_valeurs_refusees(tmp_path: Path, ancien: str, nouveau: str, message: str) -> None:
    contenu = CONTENU_VALIDE.replace(ancien, nouveau)
    with pytest.raises(ConfigurationError, match=message):
        charger_configuration(ecrire_config(tmp_path, contenu))
