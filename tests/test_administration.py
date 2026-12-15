"""Tests de l'espace administrateur : clients, recherche, statistiques (RG2, RG6, EC5)."""

from datetime import date
from decimal import Decimal

import pytest

from kampusbank.domaine.compte import CompteBancaire
from kampusbank.domaine.exceptions import (
    AccesRefuseError,
    AuthentificationError,
    CompteNonVideError,
    EmailDejaUtiliseError,
    TelephoneInvalideError,
    UtilisateurIntrouvableError,
)
from kampusbank.domaine.utilisateur import User
from kampusbank.persistance.depot_json import DepotJson
from kampusbank.service.administration import ServiceAdministration
from kampusbank.service.authentification import ServiceAuthentification
from kampusbank.service.comptes import ServiceComptes
from kampusbank.service.operations import ServiceOperations
from tests.conftest import MOT_DE_PASSE_ALICE, connecter_admin


class Banque:
    """Petite banque de test, préparée par la fixture ``banque``."""

    def __init__(
        self,
        alice: User,
        helene: User,
        courant_alice: CompteBancaire,
        livret_alice: CompteBancaire,
        courant_helene: CompteBancaire,
    ) -> None:
        self.alice = alice
        self.helene = helene
        self.courant_alice = courant_alice
        self.livret_alice = livret_alice
        self.courant_helene = courant_helene


@pytest.fixture
def banque(
    service_auth: ServiceAuthentification,
    service_comptes: ServiceComptes,
    service_operations: ServiceOperations,
    admin: User,
    alice_connectee: User,
) -> Banque:
    """Alice (courant 300 €, Livret A 100 €) et Hélène (courant vide).
    À la fin, c'est l'ADMINISTRATEUR qui est connecté."""
    courant_alice = service_comptes.ouvrir_compte("COURANT")
    livret_alice = service_comptes.ouvrir_compte("LIVRET_A")
    service_operations.deposer(courant_alice.id, "300")
    service_operations.deposer(livret_alice.id, "100")

    helene = service_auth.inscrire(
        nom="Lefèvre",
        prenom="Hélène",
        email="helene.lefevre@univ.fr",
        telephone="0611223344",
        adresse="Marseille",
        date_naissance=date(1995, 7, 14),
        mot_de_passe="Helene2026",
    )
    service_auth.connecter(helene.email, "Helene2026")
    courant_helene = service_comptes.ouvrir_compte("COURANT")

    connecter_admin(service_auth)
    return Banque(alice_connectee, helene, courant_alice, livret_alice, courant_helene)


# --- RG2 ------------------------------------------------------------------------------------


def test_rg2_un_client_n_a_pas_acces_a_l_administration(
    service_administration: ServiceAdministration, alice_connectee: User
) -> None:
    with pytest.raises(AccesRefuseError):
        service_administration.lister_clients()
    with pytest.raises(AccesRefuseError):
        service_administration.statistiques()


# --- Consultation ---------------------------------------------------------------------------


def test_lister_les_clients_sans_les_admins(
    service_administration: ServiceAdministration, banque: Banque
) -> None:
    noms = [client.prenom for client in service_administration.lister_clients()]
    assert noms == ["Alice", "Hélène"]


def test_consulter_un_client(service_administration: ServiceAdministration, banque: Banque) -> None:
    assert service_administration.consulter_client(banque.alice.id).email == banque.alice.email


def test_consulter_un_admin_comme_client(
    service_administration: ServiceAdministration, admin: User, banque: Banque
) -> None:
    with pytest.raises(UtilisateurIntrouvableError):
        service_administration.consulter_client(admin.id)


def test_consulter_un_client_inexistant(
    service_administration: ServiceAdministration, banque: Banque
) -> None:
    with pytest.raises(UtilisateurIntrouvableError):
        service_administration.consulter_client(999)


# --- Modification (mêmes contrôles que le profil : EC5) --------------------------------------


def modifier(service: ServiceAdministration, client: User, **modifications: str) -> User:
    """Modifie un client en gardant ses valeurs actuelles sauf celles données."""
    donnees = {
        "nom": client.nom,
        "prenom": client.prenom,
        "email": client.email,
        "telephone": client.telephone,
        "adresse": client.adresse,
    }
    donnees.update(modifications)
    return service.modifier_client(client.id, date_naissance=client.date_naissance, **donnees)


def test_modifier_un_client(
    service_administration: ServiceAdministration, depot: DepotJson, banque: Banque
) -> None:
    modifier(service_administration, banque.alice, adresse="Bordeaux")
    relu = depot.trouver_utilisateur(banque.alice.id)
    assert relu is not None
    assert relu.adresse == "Bordeaux"


def test_rg14_modifier_avec_l_email_d_un_autre(
    service_administration: ServiceAdministration, banque: Banque
) -> None:
    with pytest.raises(EmailDejaUtiliseError):
        modifier(service_administration, banque.alice, email=banque.helene.email)


def test_rg15_modification_invalide_ne_change_rien(
    service_administration: ServiceAdministration, depot: DepotJson, banque: Banque
) -> None:
    with pytest.raises(TelephoneInvalideError):
        modifier(service_administration, banque.alice, adresse="Bordeaux", telephone="12")
    relu = depot.trouver_utilisateur(banque.alice.id)
    assert relu is not None
    assert relu.adresse == banque.alice.adresse


# --- Suppression ------------------------------------------------------------------------------


def test_supprimer_un_client_aux_comptes_vides(
    service_administration: ServiceAdministration,
    service_auth: ServiceAuthentification,
    depot: DepotJson,
    banque: Banque,
) -> None:
    service_administration.supprimer_client(banque.helene.id)

    assert depot.trouver_utilisateur(banque.helene.id) is None
    assert depot.trouver_compte(banque.courant_helene.id) is None
    with pytest.raises(AuthentificationError):
        service_auth.connecter(banque.helene.email, "Helene2026")


def test_rg6_impossible_de_supprimer_un_client_aux_comptes_non_vides(
    service_administration: ServiceAdministration, depot: DepotJson, banque: Banque
) -> None:
    with pytest.raises(CompteNonVideError):
        service_administration.supprimer_client(banque.alice.id)
    # Rien n'a été supprimé
    assert depot.trouver_utilisateur(banque.alice.id) is not None
    assert len(depot.lister_comptes_du_client(banque.alice.id)) == 2


def test_impossible_de_supprimer_un_admin(
    service_administration: ServiceAdministration, admin: User, banque: Banque
) -> None:
    with pytest.raises(UtilisateurIntrouvableError):
        service_administration.supprimer_client(admin.id)


# --- Recherche combinée ----------------------------------------------------------------------


def prenoms(clients: list[User]) -> list[str]:
    """Prénoms des clients trouvés."""
    return [client.prenom for client in clients]


def test_recherche_sans_critere(
    service_administration: ServiceAdministration, banque: Banque
) -> None:
    assert prenoms(service_administration.rechercher_clients()) == ["Alice", "Hélène"]


@pytest.mark.parametrize(
    "saisie", ["lefèvre", "LEFEVRE", "hélène", "Helene", "lef", "Hélène Lefèvre"]
)
def test_recherche_par_nom_sans_majuscules_ni_accents(
    service_administration: ServiceAdministration, banque: Banque, saisie: str
) -> None:
    assert prenoms(service_administration.rechercher_clients(nom=saisie)) == ["Hélène"]


def test_recherche_par_email(service_administration: ServiceAdministration, banque: Banque) -> None:
    assert prenoms(service_administration.rechercher_clients(email="univ.fr")) == ["Hélène"]


def test_recherche_par_numero_de_compte(
    service_administration: ServiceAdministration, banque: Banque
) -> None:
    # Les 8 derniers caractères de l'IBAN, par exemple "4444-555" (avec un tiret)
    fin_iban = banque.livret_alice.iban[-8:]
    assert prenoms(service_administration.rechercher_clients(numero_compte=fin_iban)) == ["Alice"]


def test_recherche_combinee_tous_les_criteres_doivent_correspondre(
    service_administration: ServiceAdministration, banque: Banque
) -> None:
    # Nom d'Alice + email d'Hélène : personne ne correspond aux deux
    assert service_administration.rechercher_clients(nom="Martin", email="univ.fr") == []
    # Nom d'Alice + IBAN d'Alice : Alice
    trouves = service_administration.rechercher_clients(
        nom="martin", numero_compte=banque.courant_alice.iban
    )
    assert prenoms(trouves) == ["Alice"]


def test_recherche_sans_resultat(
    service_administration: ServiceAdministration, banque: Banque
) -> None:
    assert service_administration.rechercher_clients(nom="Zorro") == []


# --- Statistiques -------------------------------------------------------------------------------


def test_statistiques(
    service_administration: ServiceAdministration,
    service_operations: ServiceOperations,
    service_auth: ServiceAuthentification,
    banque: Banque,
) -> None:
    # Alice retire 50 € : le total des dépôts ne change pas, le total des soldes si
    service_auth.connecter(banque.alice.email, MOT_DE_PASSE_ALICE)
    service_operations.retirer(banque.courant_alice.id, "50")
    connecter_admin(service_auth)

    stats = service_administration.statistiques()

    assert stats.nombre_clients == 2
    assert stats.nombre_comptes == 3
    assert stats.total_operations_depot == Decimal("400.00")
    assert stats.total_soldes == Decimal("350.00")


def test_statistiques_banque_vide(
    service_administration: ServiceAdministration,
    service_auth: ServiceAuthentification,
    admin: User,
) -> None:
    connecter_admin(service_auth)
    stats = service_administration.statistiques()
    assert (stats.nombre_clients, stats.nombre_comptes) == (0, 0)
    assert stats.total_soldes == Decimal("0.00")
