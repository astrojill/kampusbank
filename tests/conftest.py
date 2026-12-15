"""Fixtures pytest partagées par tous les fichiers de tests.

Une fixture est une fonction qui prépare un objet pour les tests. pytest
l'appelle automatiquement quand un test la demande en paramètre. Chaque test
reçoit des objets neufs : les tests restent indépendants les uns des autres, et
le dépôt écrit dans un dossier temporaire (``tmp_path``), jamais dans le vrai
fichier de données (EC9).
"""

import random
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

from kampusbank.config.configuration import ConfigAdminInitial, ConfigSecurite
from kampusbank.domaine.utilisateur import User
from kampusbank.persistance.depot_json import DepotJson
from kampusbank.service.administration import ServiceAdministration
from kampusbank.service.authentification import ServiceAuthentification
from kampusbank.service.comptes import ServiceComptes
from kampusbank.service.hachage import HacheurMotDePasse
from kampusbank.service.operations import ServiceOperations
from kampusbank.service.profil import ServiceProfil
from kampusbank.service.session import Session

MOT_DE_PASSE_ALICE = "Secret123"

CONFIG_ADMIN = ConfigAdminInitial(
    nom="Admin",
    prenom="Kampus",
    email="admin@kampusbank.fr",
    telephone="0100000000",
    adresse="1 rue de la Banque",
    date_naissance=date(1980, 1, 1),
    mot_de_passe="Admin1234",
)


class HorlogeFactice:
    """Fausse horloge pour les tests : on choisit l'heure et on la fait avancer."""

    def __init__(self, depart: datetime) -> None:
        self.maintenant = depart

    def __call__(self) -> datetime:
        return self.maintenant

    def avancer(self, minutes: int) -> None:
        """Fait avancer le temps de quelques minutes."""
        self.maintenant += timedelta(minutes=minutes)


# --- Objets de base ------------------------------------------------------------


@pytest.fixture
def hacheur() -> HacheurMotDePasse:
    """Hacheur bcrypt avec un coût minimal (4) pour que les tests soient rapides."""
    return HacheurMotDePasse(cout=4)


@pytest.fixture
def client() -> User:
    """Un client valide, prêt à l'emploi (non enregistré)."""
    return User(
        id=1,
        nom="Martin",
        prenom="Alice",
        email="alice.martin@example.com",
        telephone="0612345678",
        adresse="10 rue des Lilas, 75011 Paris",
        date_naissance=date(2000, 5, 17),
        mot_de_passe_hash="$2b$04$hachage-factice-pour-les-tests",
    )


@pytest.fixture
def fichier_donnees(tmp_path: Path) -> Path:
    """Chemin d'un fichier de données dans un dossier temporaire propre au test."""
    return tmp_path / "donnees" / "kampusbank.json"


@pytest.fixture
def depot(fichier_donnees: Path) -> DepotJson:
    """Dépôt JSON vide, dans un dossier temporaire."""
    return DepotJson(fichier_donnees)


@pytest.fixture
def session() -> Session:
    """Session vide (personne n'est connecté)."""
    return Session()


@pytest.fixture
def config_securite() -> ConfigSecurite:
    """Paramètres de sécurité du cahier des charges : 5 échecs, 15 minutes."""
    return ConfigSecurite(max_echecs_connexion=5, duree_blocage_minutes=15, cout_bcrypt=4)


@pytest.fixture
def horloge() -> HorlogeFactice:
    """Fausse horloge réglée sur le 10 décembre 2026 à 14 h."""
    return HorlogeFactice(datetime(2026, 12, 10, 14, 0))


# --- Services --------------------------------------------------------------------


@pytest.fixture
def service_auth(
    depot: DepotJson,
    hacheur: HacheurMotDePasse,
    session: Session,
    config_securite: ConfigSecurite,
    horloge: HorlogeFactice,
) -> ServiceAuthentification:
    """Service d'authentification relié au dépôt temporaire et à la fausse horloge."""
    return ServiceAuthentification(depot, hacheur, session, config_securite, horloge)


@pytest.fixture
def service_profil(depot: DepotJson, hacheur: HacheurMotDePasse, session: Session) -> ServiceProfil:
    """Service de profil relié au dépôt temporaire."""
    return ServiceProfil(depot, hacheur, session)


@pytest.fixture
def alice(service_auth: ServiceAuthentification) -> User:
    """Alice, cliente inscrite (mot de passe : Secret123), non connectée."""
    return service_auth.inscrire(
        nom="Martin",
        prenom="Alice",
        email="alice.martin@example.com",
        telephone="0612345678",
        adresse="10 rue des Lilas, 75011 Paris",
        date_naissance=date(2000, 5, 17),
        mot_de_passe=MOT_DE_PASSE_ALICE,
    )


@pytest.fixture
def alice_connectee(service_auth: ServiceAuthentification, alice: User) -> User:
    """Alice, inscrite et connectée."""
    return service_auth.connecter(alice.email, MOT_DE_PASSE_ALICE)


@pytest.fixture
def service_comptes(depot: DepotJson, session: Session, horloge: HorlogeFactice) -> ServiceComptes:
    """Service des comptes, avec un générateur aléatoire prévisible (graine 0)."""
    return ServiceComptes(depot, session, random.Random(0), horloge)


@pytest.fixture
def service_operations(
    depot: DepotJson,
    session: Session,
    service_comptes: ServiceComptes,
    horloge: HorlogeFactice,
) -> ServiceOperations:
    """Service des opérations relié au dépôt temporaire et à la fausse horloge."""
    return ServiceOperations(depot, session, service_comptes, horloge)


@pytest.fixture
def service_administration(depot: DepotJson, session: Session) -> ServiceAdministration:
    """Service d'administration relié au dépôt temporaire."""
    return ServiceAdministration(depot, session)


@pytest.fixture
def admin(service_auth: ServiceAuthentification, depot: DepotJson) -> User:
    """L'administrateur initial, créé dans le dépôt (non connecté)."""
    service_auth.initialiser_admin(CONFIG_ADMIN)
    utilisateur = depot.trouver_utilisateur_par_email(CONFIG_ADMIN.email)
    assert utilisateur is not None
    return utilisateur


def connecter_admin(service: ServiceAuthentification) -> User:
    """Connecte l'administrateur (il doit avoir été créé avec la fixture ``admin``)."""
    return service.connecter(CONFIG_ADMIN.email, CONFIG_ADMIN.mot_de_passe)
