"""Module d'assemblage : fabrique tous les objets de l'application et les relie.

C'est notre "mini-conteneur" d'injection de dépendances, écrit à la main :
- chaque classe reçoit ses dépendances par son constructeur ;
- ce module est le SEUL endroit qui décide quelle implémentation utiliser
  (par exemple DepotJson plutôt qu'un autre Depot), d'après la configuration.

Pour ajouter une persistance MySQL, il suffirait d'ajouter un cas dans
``creer_depot`` : aucun service ne changerait (EC6).
"""

from dataclasses import dataclass
from datetime import datetime

from kampusbank.config.configuration import ConfigPersistance, Configuration
from kampusbank.domaine.exceptions import ConfigurationError
from kampusbank.persistance.depot import Depot
from kampusbank.persistance.depot_json import DepotJson
from kampusbank.service.administration import ServiceAdministration
from kampusbank.service.authentification import ServiceAuthentification
from kampusbank.service.comptes import ServiceComptes
from kampusbank.service.hachage import HacheurMotDePasse
from kampusbank.service.horloge import Horloge
from kampusbank.service.operations import ServiceOperations
from kampusbank.service.profil import ServiceProfil
from kampusbank.service.session import Session


@dataclass
class Application:
    """Regroupe les services prêts à l'emploi, utilisés par l'interface."""

    configuration: Configuration
    session: Session
    authentification: ServiceAuthentification
    profil: ServiceProfil
    comptes: ServiceComptes
    operations: ServiceOperations
    administration: ServiceAdministration


def creer_depot(config: ConfigPersistance) -> Depot:
    """Choisit l'implémentation du dépôt selon la configuration."""
    if config.type == "json":
        return DepotJson(config.fichier_donnees)
    raise ConfigurationError(f"Type de persistance inconnu : « {config.type} ».")


def construire_application(
    configuration: Configuration, horloge: Horloge = datetime.now
) -> Application:
    """Crée tous les objets de l'application et les relie entre eux.

    ``horloge`` est l'heure utilisée par les services : la vraie heure par
    défaut. Le script de données de démonstration en donne une autre pour
    étaler les opérations sur plusieurs mois.
    """
    depot = creer_depot(configuration.persistance)
    hacheur = HacheurMotDePasse(cout=configuration.securite.cout_bcrypt)
    session = Session()  # une seule session, partagée par tous les services

    authentification = ServiceAuthentification(
        depot, hacheur, session, configuration.securite, horloge
    )
    profil = ServiceProfil(depot, hacheur, session)
    comptes = ServiceComptes(depot, session, horloge=horloge)
    operations = ServiceOperations(depot, session, comptes, horloge)
    administration = ServiceAdministration(depot, session)

    authentification.initialiser_admin(configuration.admin_initial)

    return Application(
        configuration=configuration,
        session=session,
        authentification=authentification,
        profil=profil,
        comptes=comptes,
        operations=operations,
        administration=administration,
    )
