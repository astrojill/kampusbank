"""Tests de l'annulation de la dernière opération et de l'historique administrateur (RG13)."""

from decimal import Decimal

import pytest

from kampusbank.domaine.compte import CompteBancaire
from kampusbank.domaine.exceptions import (
    AccesRefuseError,
    AnnulationImpossibleError,
    CompteBloqueError,
    CompteIntrouvableError,
    SoldeInsuffisantError,
)
from kampusbank.domaine.transaction import TypeTransaction
from kampusbank.domaine.utilisateur import User
from kampusbank.persistance.depot_json import DepotJson
from kampusbank.service.authentification import ServiceAuthentification
from kampusbank.service.comptes import ServiceComptes
from kampusbank.service.operations import ServiceOperations
from tests.conftest import MOT_DE_PASSE_ALICE, connecter_admin


def solde(depot: DepotJson, id_compte: int) -> Decimal:
    """Solde ENREGISTRÉ d'un compte."""
    compte = depot.trouver_compte(id_compte)
    assert compte is not None
    return compte.solde


@pytest.fixture
def comptes_alice(
    service_comptes: ServiceComptes,
    service_operations: ServiceOperations,
    alice_connectee: User,
    admin: User,
) -> tuple[CompteBancaire, CompteBancaire]:
    """Compte courant (500 €) et Livret A (vide) d'Alice. Alice reste connectée."""
    courant = service_comptes.ouvrir_compte("COURANT")
    livret = service_comptes.ouvrir_compte("LIVRET_A")
    service_operations.deposer(courant.id, "500")
    return courant, livret


# --- Annulation de chaque type d'opération -------------------------------------------


def test_rg13_annuler_un_depot(
    service_operations: ServiceOperations,
    service_auth: ServiceAuthentification,
    depot: DepotJson,
    comptes_alice: tuple[CompteBancaire, CompteBancaire],
) -> None:
    courant, _ = comptes_alice
    service_operations.deposer(courant.id, "80", "Erreur de saisie")
    connecter_admin(service_auth)

    annulations = service_operations.annuler_derniere_operation(courant.id)

    assert solde(depot, courant.id) == Decimal("500.00")
    assert len(annulations) == 1
    assert annulations[0].type is TypeTransaction.ANNULATION
    assert annulations[0].montant_signe == Decimal("-80.00")  # l'argent repart


def test_rg13_annuler_un_retrait(
    service_operations: ServiceOperations,
    service_auth: ServiceAuthentification,
    depot: DepotJson,
    comptes_alice: tuple[CompteBancaire, CompteBancaire],
) -> None:
    courant, _ = comptes_alice
    service_operations.retirer(courant.id, "200")
    connecter_admin(service_auth)

    annulations = service_operations.annuler_derniere_operation(courant.id)

    assert solde(depot, courant.id) == Decimal("500.00")
    assert annulations[0].montant_signe == Decimal("200.00")  # l'argent revient


@pytest.mark.parametrize("depuis", ["source", "destinataire"])
def test_rg13_annuler_un_virement_restaure_les_deux_soldes(
    service_operations: ServiceOperations,
    service_auth: ServiceAuthentification,
    depot: DepotJson,
    comptes_alice: tuple[CompteBancaire, CompteBancaire],
    depuis: str,
) -> None:
    """On peut annuler un virement depuis le compte source ou le destinataire."""
    courant, livret = comptes_alice
    service_operations.virer_entre_mes_comptes(courant.id, livret.id, "150")
    connecter_admin(service_auth)

    compte_choisi = courant if depuis == "source" else livret
    annulations = service_operations.annuler_derniere_operation(compte_choisi.id)

    assert solde(depot, courant.id) == Decimal("500.00")
    assert solde(depot, livret.id) == Decimal("0.00")
    # Une annulation dans l'historique de CHAQUE compte
    assert {t.compte_concerne_id for t in annulations} == {courant.id, livret.id}


def test_rg13_l_annulation_est_historisee(
    service_operations: ServiceOperations,
    service_auth: ServiceAuthentification,
    comptes_alice: tuple[CompteBancaire, CompteBancaire],
) -> None:
    courant, _ = comptes_alice
    connecter_admin(service_auth)
    service_operations.annuler_derniere_operation(courant.id)  # annule le dépôt de 500 €

    historique = service_operations.historique_d_un_compte(courant.id)

    assert [t.type for t in historique] == [TypeTransaction.ANNULATION, TypeTransaction.DEPOT]
    assert "n°" in historique[0].libelle  # le libellé indique l'opération annulée


def test_rg13_le_client_voit_l_annulation_dans_son_historique(
    service_operations: ServiceOperations,
    service_auth: ServiceAuthentification,
    alice_connectee: User,
    comptes_alice: tuple[CompteBancaire, CompteBancaire],
) -> None:
    courant, _ = comptes_alice
    connecter_admin(service_auth)
    service_operations.annuler_derniere_operation(courant.id)
    service_auth.connecter(alice_connectee.email, MOT_DE_PASSE_ALICE)

    assert service_operations.historique()[0].type is TypeTransaction.ANNULATION


# --- Cas refusés ------------------------------------------------------------------------


def test_rg13_pas_d_annulation_en_cascade(
    service_operations: ServiceOperations,
    service_auth: ServiceAuthentification,
    comptes_alice: tuple[CompteBancaire, CompteBancaire],
) -> None:
    courant, _ = comptes_alice
    connecter_admin(service_auth)
    service_operations.annuler_derniere_operation(courant.id)
    with pytest.raises(AnnulationImpossibleError):
        service_operations.annuler_derniere_operation(courant.id)


def test_rg13_rien_a_annuler(
    service_operations: ServiceOperations,
    service_auth: ServiceAuthentification,
    comptes_alice: tuple[CompteBancaire, CompteBancaire],
) -> None:
    _, livret = comptes_alice  # aucune opération sur le livret
    connecter_admin(service_auth)
    with pytest.raises(AnnulationImpossibleError):
        service_operations.annuler_derniere_operation(livret.id)


def test_rg13_compte_inexistant(
    service_operations: ServiceOperations, service_auth: ServiceAuthentification, admin: User
) -> None:
    connecter_admin(service_auth)
    with pytest.raises(CompteIntrouvableError):
        service_operations.annuler_derniere_operation(999)


def test_rg2_un_client_ne_peut_pas_annuler(
    service_operations: ServiceOperations,
    comptes_alice: tuple[CompteBancaire, CompteBancaire],
) -> None:
    courant, _ = comptes_alice
    with pytest.raises(AccesRefuseError):
        service_operations.annuler_derniere_operation(courant.id)
    with pytest.raises(AccesRefuseError):
        service_operations.historique_d_un_compte(courant.id)


def test_rg7_pas_d_annulation_sur_un_compte_bloque(
    service_operations: ServiceOperations,
    service_comptes: ServiceComptes,
    service_auth: ServiceAuthentification,
    depot: DepotJson,
    comptes_alice: tuple[CompteBancaire, CompteBancaire],
) -> None:
    courant, _ = comptes_alice
    connecter_admin(service_auth)
    service_comptes.bloquer_compte(courant.id)

    with pytest.raises(CompteBloqueError):
        service_operations.annuler_derniere_operation(courant.id)
    assert solde(depot, courant.id) == Decimal("500.00")


def test_rg13_annulation_atomique(
    service_operations: ServiceOperations,
    service_auth: ServiceAuthentification,
    depot: DepotJson,
    alice_connectee: User,
    comptes_alice: tuple[CompteBancaire, CompteBancaire],
) -> None:
    """Le livret a reçu 150 € puis les a dépensés : impossible de les lui reprendre.
    L'annulation du virement échoue, et le compte courant n'est pas recrédité."""
    courant, livret = comptes_alice
    service_operations.virer_entre_mes_comptes(courant.id, livret.id, "150")
    service_operations.retirer(livret.id, "150")
    connecter_admin(service_auth)

    with pytest.raises(SoldeInsuffisantError):
        service_operations.annuler_derniere_operation(courant.id)

    assert solde(depot, courant.id) == Decimal("350.00")
    assert solde(depot, livret.id) == Decimal("0.00")


def test_rg13_annulations_successives_d_operations_differentes(
    service_operations: ServiceOperations,
    service_auth: ServiceAuthentification,
    depot: DepotJson,
    alice_connectee: User,
    comptes_alice: tuple[CompteBancaire, CompteBancaire],
) -> None:
    """Après une annulation, une NOUVELLE opération peut à son tour être annulée."""
    courant, _ = comptes_alice
    connecter_admin(service_auth)
    service_operations.annuler_derniere_operation(courant.id)  # annule le dépôt de 500 €

    service_auth.connecter(alice_connectee.email, MOT_DE_PASSE_ALICE)
    service_operations.deposer(courant.id, "40")
    connecter_admin(service_auth)
    service_operations.annuler_derniere_operation(courant.id)  # annule le dépôt de 40 €

    assert solde(depot, courant.id) == Decimal("0.00")
