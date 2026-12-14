"""Tests du module d'assemblage (injection de dépendances, EC6, EC7)."""

from dataclasses import replace
from pathlib import Path

import pytest

from kampusbank.assemblage import construire_application
from kampusbank.config.configuration import Configuration, charger_configuration
from kampusbank.domaine.exceptions import ConfigurationError

RACINE_PROJET = Path(__file__).resolve().parent.parent


@pytest.fixture
def configuration(tmp_path: Path) -> Configuration:
    """La vraie configuration du projet, mais avec un fichier de données temporaire."""
    vraie = charger_configuration(RACINE_PROJET / "kampusbank.toml")
    return replace(
        vraie,
        persistance=replace(vraie.persistance, fichier_donnees=tmp_path / "donnees.json"),
        securite=replace(vraie.securite, cout_bcrypt=4),
    )


def test_application_construite_avec_admin_initial(
    configuration: Configuration, tmp_path: Path
) -> None:
    application = construire_application(configuration)

    assert (tmp_path / "donnees.json").exists()
    admin = application.authentification.connecter(
        configuration.admin_initial.email, configuration.admin_initial.mot_de_passe
    )
    assert admin.admin is True


def test_tous_les_services_partagent_la_meme_session(configuration: Configuration) -> None:
    application = construire_application(configuration)
    application.authentification.connecter(
        configuration.admin_initial.email, configuration.admin_initial.mot_de_passe
    )
    # Le service de profil voit l'utilisateur connecté par le service d'authentification
    assert application.profil.consulter_profil().admin is True


def test_deux_lancements_ne_creent_qu_un_admin(configuration: Configuration) -> None:
    construire_application(configuration)
    construire_application(configuration)
    # Si l'admin avait été créé deux fois, la connexion fonctionnerait quand même :
    # on vérifie donc directement le fichier.
    contenu = configuration.persistance.fichier_donnees.read_text(encoding="utf-8")
    assert contenu.count(configuration.admin_initial.email) == 1


def test_type_de_persistance_inconnu(configuration: Configuration) -> None:
    mauvaise = replace(
        configuration, persistance=replace(configuration.persistance, type="mongodb")
    )
    with pytest.raises(ConfigurationError):
        construire_application(mauvaise)
