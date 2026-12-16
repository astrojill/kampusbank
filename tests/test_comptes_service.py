"""Tests du service des comptes (RG2, RG4 à RG7, EC2)."""

import random
import re
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from kampusbank.domaine.compte import LivretA, StatutCompte
from kampusbank.domaine.exceptions import (
    AccesRefuseError,
    CompteBloqueError,
    CompteIntrouvableError,
    CompteNonVideError,
    KampusBankError,
    TypeCompteInconnuError,
)
from kampusbank.domaine.utilisateur import User
from kampusbank.persistance.depot_json import DepotJson
from kampusbank.service.authentification import ServiceAuthentification
from kampusbank.service.comptes import ServiceComptes
from kampusbank.service.session import Session
from tests.conftest import HorlogeFactice, connecter_admin

FORMAT_RG4 = re.compile(r"^FR76-KPBK-\d{4}-\d{4}-\d{4}-\d{4}-\d{3}$")


def crediter_directement(depot: DepotJson, id_compte: int, montant: str) -> None:
    """Met de l'argent sur un compte sans passer par le service des opérations."""
    compte = depot.trouver_compte(id_compte)
    assert compte is not None
    compte.crediter(Decimal(montant))
    depot.enregistrer_compte(compte)


# --- Ouverture ------------------------------------------------------------------------


def test_types_disponibles_pour_l_interface() -> None:
    codes = [type_compte.code for type_compte in ServiceComptes.types_disponibles()]
    assert {"COURANT", "LIVRET_A", "PEL"} <= set(codes)


def test_ouvrir_un_compte(
    service_comptes: ServiceComptes, horloge: HorlogeFactice, alice_connectee: User
) -> None:
    compte = service_comptes.ouvrir_compte("LIVRET_A")

    assert isinstance(compte, LivretA)  # EC2 : la bonne sous-classe
    assert compte.proprietaire_id == alice_connectee.id
    assert compte.solde == Decimal("0.00")
    assert compte.statut is StatutCompte.ACTIF
    assert compte.date_creation == horloge.maintenant


def test_rg2_ouvrir_un_compte_sans_etre_connecte(
    service_comptes: ServiceComptes, alice: User
) -> None:
    with pytest.raises(AccesRefuseError):
        service_comptes.ouvrir_compte("COURANT")


def test_ouvrir_un_type_inconnu(service_comptes: ServiceComptes, alice_connectee: User) -> None:
    with pytest.raises(TypeCompteInconnuError):
        service_comptes.ouvrir_compte("COMPTE_SUISSE")


def test_rg4_iban_genere_au_bon_format(
    service_comptes: ServiceComptes, alice_connectee: User
) -> None:
    assert FORMAT_RG4.match(service_comptes.ouvrir_compte("COURANT").iban)


def test_rg4_iban_unique_meme_si_le_hasard_se_repete(
    depot: DepotJson, session: Session, alice_connectee: User
) -> None:
    """Deux services avec la même graine tirent le même premier IBAN : le second
    service doit s'en apercevoir et en tirer un autre."""
    premier = ServiceComptes(depot, session, random.Random(7)).ouvrir_compte("COURANT")
    second = ServiceComptes(depot, session, random.Random(7)).ouvrir_compte("COURANT")
    assert premier.iban != second.iban


def test_rg5_plusieurs_comptes_pour_un_client(
    service_comptes: ServiceComptes, alice_connectee: User
) -> None:
    for code in ("COURANT", "LIVRET_A", "PEL", "COURANT"):
        service_comptes.ouvrir_compte(code)
    assert len(service_comptes.lister_mes_comptes()) == 4


def test_les_comptes_sont_enregistres(
    service_comptes: ServiceComptes, fichier_donnees: Path, alice_connectee: User
) -> None:
    compte = service_comptes.ouvrir_compte("PEL")

    relu = DepotJson(fichier_donnees).trouver_compte(compte.id)

    assert relu is not None
    assert relu.type == "PEL"
    assert relu.iban == compte.iban
    assert relu.date_creation == compte.date_creation


# --- Consultation ---------------------------------------------------------------------


def inscrire_et_connecter_bob(service_auth: ServiceAuthentification) -> User:
    """Inscrit Bob et le connecte (Alice est alors déconnectée)."""
    service_auth.inscrire(
        nom="Durand",
        prenom="Bob",
        email="bob@example.com",
        telephone="0798765432",
        adresse="Lyon",
        date_naissance=date(1998, 3, 2),
        mot_de_passe="Motdepasse1",
    )
    return service_auth.connecter("bob@example.com", "Motdepasse1")


def test_consulter_son_compte(service_comptes: ServiceComptes, alice_connectee: User) -> None:
    compte = service_comptes.ouvrir_compte("COURANT")
    detail = service_comptes.consulter_compte(compte.id)
    assert detail.iban == compte.iban


def test_un_client_ne_voit_pas_les_comptes_des_autres(
    service_comptes: ServiceComptes, service_auth: ServiceAuthentification, alice_connectee: User
) -> None:
    compte_alice = service_comptes.ouvrir_compte("COURANT")
    inscrire_et_connecter_bob(service_auth)

    assert service_comptes.lister_mes_comptes() == []
    with pytest.raises(CompteIntrouvableError):
        service_comptes.consulter_compte(compte_alice.id)


def test_consulter_un_compte_inexistant(
    service_comptes: ServiceComptes, alice_connectee: User
) -> None:
    with pytest.raises(CompteIntrouvableError):
        service_comptes.consulter_compte(999)


# --- RG6 : suppression ------------------------------------------------------------------


def test_rg6_supprimer_un_compte_vide(
    service_comptes: ServiceComptes, alice_connectee: User
) -> None:
    compte = service_comptes.ouvrir_compte("COURANT")
    service_comptes.supprimer_compte(compte.id)
    assert service_comptes.lister_mes_comptes() == []


def test_rg6_impossible_de_supprimer_un_compte_non_vide(
    service_comptes: ServiceComptes, depot: DepotJson, alice_connectee: User
) -> None:
    compte = service_comptes.ouvrir_compte("COURANT")
    crediter_directement(depot, compte.id, "25.00")

    with pytest.raises(CompteNonVideError):
        service_comptes.supprimer_compte(compte.id)
    assert len(service_comptes.lister_mes_comptes()) == 1


def test_impossible_de_supprimer_le_compte_d_un_autre(
    service_comptes: ServiceComptes, service_auth: ServiceAuthentification, alice_connectee: User
) -> None:
    compte_alice = service_comptes.ouvrir_compte("COURANT")
    inscrire_et_connecter_bob(service_auth)
    with pytest.raises(CompteIntrouvableError):
        service_comptes.supprimer_compte(compte_alice.id)


# --- Administration des comptes (RG2, RG7) ----------------------------------------------


def test_rg2_un_client_ne_peut_pas_bloquer_un_compte(
    service_comptes: ServiceComptes, alice_connectee: User
) -> None:
    compte = service_comptes.ouvrir_compte("COURANT")
    with pytest.raises(AccesRefuseError):
        service_comptes.bloquer_compte(compte.id)
    with pytest.raises(AccesRefuseError):
        service_comptes.lister_tous_les_comptes()


def test_admin_liste_tous_les_comptes(
    service_comptes: ServiceComptes,
    service_auth: ServiceAuthentification,
    admin: User,
    alice_connectee: User,
) -> None:
    service_comptes.ouvrir_compte("COURANT")
    service_comptes.ouvrir_compte("PEL")
    connecter_admin(service_auth)

    assert len(service_comptes.lister_tous_les_comptes()) == 2
    assert len(service_comptes.lister_comptes_du_client(alice_connectee.id)) == 2


def test_rg7_admin_bloque_un_compte(
    service_comptes: ServiceComptes,
    service_auth: ServiceAuthentification,
    depot: DepotJson,
    admin: User,
    alice_connectee: User,
) -> None:
    compte = service_comptes.ouvrir_compte("COURANT")
    connecter_admin(service_auth)

    service_comptes.bloquer_compte(compte.id)

    relu = depot.trouver_compte(compte.id)
    assert relu is not None
    assert relu.statut is StatutCompte.BLOQUE
    with pytest.raises(CompteBloqueError):
        relu.crediter(Decimal("10"))


def test_rg7_admin_debloque_un_compte(
    service_comptes: ServiceComptes,
    service_auth: ServiceAuthentification,
    depot: DepotJson,
    admin: User,
    alice_connectee: User,
) -> None:
    compte = service_comptes.ouvrir_compte("COURANT")
    connecter_admin(service_auth)
    service_comptes.bloquer_compte(compte.id)

    service_comptes.debloquer_compte(compte.id)

    relu = depot.trouver_compte(compte.id)
    assert relu is not None
    assert relu.statut is StatutCompte.ACTIF


def test_bloquer_un_compte_inexistant(
    service_comptes: ServiceComptes, service_auth: ServiceAuthentification, admin: User
) -> None:
    connecter_admin(service_auth)
    with pytest.raises(CompteIntrouvableError):
        service_comptes.bloquer_compte(999)


class HasardBloque(random.Random):
    """Faux générateur qui tire toujours 0 : il produit toujours le même IBAN."""

    def randint(self, a: int, b: int) -> int:
        return 0


def test_rg4_iban_impossible_a_generer(
    depot: DepotJson, session: Session, alice_connectee: User
) -> None:
    """Si tous les tirages donnent un IBAN déjà pris, le service s'arrête proprement."""
    service = ServiceComptes(depot, session, HasardBloque())
    service.ouvrir_compte("COURANT")  # prend l'IBAN FR76-KPBK-0000-...
    with pytest.raises(KampusBankError, match="IBAN unique"):
        service.ouvrir_compte("COURANT")
