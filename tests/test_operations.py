"""Tests des opérations bancaires (RG2, RG7 à RG12, RG17)."""

from datetime import date
from decimal import Decimal

import pytest

from kampusbank.domaine.compte import CompteBancaire
from kampusbank.domaine.exceptions import (
    AccesRefuseError,
    CompteBloqueError,
    CompteIntrouvableError,
    DonneeInvalideError,
    IbanInvalideError,
    MontantInvalideError,
    OperationInvalideError,
    PlafondCompteDepasseError,
    SoldeInsuffisantError,
)
from kampusbank.domaine.transaction import TypeTransaction
from kampusbank.domaine.utilisateur import User
from kampusbank.persistance.depot_json import DepotJson
from kampusbank.service.authentification import ServiceAuthentification
from kampusbank.service.comptes import ServiceComptes
from kampusbank.service.operations import ServiceOperations
from tests.conftest import HorlogeFactice, connecter_admin

# --- Outils ------------------------------------------------------------------------------


def solde(depot: DepotJson, id_compte: int) -> Decimal:
    """Solde ENREGISTRÉ d'un compte (relu dans le dépôt)."""
    compte = depot.trouver_compte(id_compte)
    assert compte is not None
    return compte.solde


@pytest.fixture
def courant(service_comptes: ServiceComptes, alice_connectee: User) -> CompteBancaire:
    """Compte courant d'Alice (vide). Alice est connectée."""
    return service_comptes.ouvrir_compte("COURANT")


@pytest.fixture
def livret(service_comptes: ServiceComptes, alice_connectee: User) -> CompteBancaire:
    """Livret A d'Alice (vide). Alice est connectée."""
    return service_comptes.ouvrir_compte("LIVRET_A")


# --- RG8 : dépôt ---------------------------------------------------------------------------


def test_rg8_depot(
    service_operations: ServiceOperations,
    depot: DepotJson,
    horloge: HorlogeFactice,
    courant: CompteBancaire,
) -> None:
    transaction = service_operations.deposer(courant.id, "150.50", "Salaire")

    assert solde(depot, courant.id) == Decimal("150.50")
    assert transaction.type is TypeTransaction.DEPOT
    assert transaction.compte_destinataire_id == courant.id
    assert transaction.compte_source_id is None
    assert transaction.montant == Decimal("150.50")
    assert transaction.libelle == "Salaire"
    assert transaction.date == horloge.maintenant


def test_rg8_depot_minimum_1_euro(
    service_operations: ServiceOperations, courant: CompteBancaire
) -> None:
    service_operations.deposer(courant.id, "1.00")  # exactement 1 € : accepté
    with pytest.raises(OperationInvalideError):
        service_operations.deposer(courant.id, "0.99")


def test_rg8_depot_sur_compte_bloque(
    service_operations: ServiceOperations,
    service_comptes: ServiceComptes,
    service_auth: ServiceAuthentification,
    depot: DepotJson,
    admin: User,
    alice_connectee: User,
    courant: CompteBancaire,
) -> None:
    connecter_admin(service_auth)
    service_comptes.bloquer_compte(courant.id)
    service_auth.connecter(alice_connectee.email, "Secret123")

    with pytest.raises(CompteBloqueError):
        service_operations.deposer(courant.id, "50")
    assert solde(depot, courant.id) == Decimal("0.00")


@pytest.mark.parametrize("montant", ["abc", "-20", "12.345", "0"])
def test_rg17_montant_invalide(
    service_operations: ServiceOperations, courant: CompteBancaire, montant: str
) -> None:
    with pytest.raises(MontantInvalideError):
        service_operations.deposer(courant.id, montant)


# --- RG9 : retrait ---------------------------------------------------------------------------


def test_rg9_retrait(
    service_operations: ServiceOperations, depot: DepotJson, courant: CompteBancaire
) -> None:
    service_operations.deposer(courant.id, "500")
    transaction = service_operations.retirer(courant.id, "120.25")

    assert solde(depot, courant.id) == Decimal("379.75")
    assert transaction.type is TypeTransaction.RETRAIT
    assert transaction.compte_source_id == courant.id
    assert transaction.compte_destinataire_id is None


def test_rg9_retrait_plafonne_a_1000_euros(
    service_operations: ServiceOperations, depot: DepotJson, courant: CompteBancaire
) -> None:
    service_operations.deposer(courant.id, "5000")
    service_operations.retirer(courant.id, "1000.00")  # exactement le plafond : accepté
    with pytest.raises(OperationInvalideError):
        service_operations.retirer(courant.id, "1000.01")
    assert solde(depot, courant.id) == Decimal("4000.00")


def test_rg9_retrait_minimum_1_euro(
    service_operations: ServiceOperations, courant: CompteBancaire
) -> None:
    service_operations.deposer(courant.id, "50")
    with pytest.raises(OperationInvalideError):
        service_operations.retirer(courant.id, "0.50")


def test_rg9_le_solde_ne_devient_jamais_negatif(
    service_operations: ServiceOperations, depot: DepotJson, courant: CompteBancaire
) -> None:
    service_operations.deposer(courant.id, "100")
    with pytest.raises(SoldeInsuffisantError):
        service_operations.retirer(courant.id, "100.01")
    assert solde(depot, courant.id) == Decimal("100.00")


# --- RG10 et RG11 : virements -------------------------------------------------------------


def test_rg10_virement_entre_ses_comptes(
    service_operations: ServiceOperations,
    depot: DepotJson,
    courant: CompteBancaire,
    livret: CompteBancaire,
) -> None:
    service_operations.deposer(courant.id, "300")
    service_operations.virer_entre_mes_comptes(courant.id, livret.id, "120", "Épargne")

    assert solde(depot, courant.id) == Decimal("180.00")
    assert solde(depot, livret.id) == Decimal("120.00")


def inscrire_bob(service_auth: ServiceAuthentification) -> None:
    """Inscrit Bob (sans le connecter)."""
    service_auth.inscrire(
        nom="Durand",
        prenom="Bob",
        email="bob@example.com",
        telephone="0798765432",
        adresse="Lyon",
        date_naissance=date(1998, 3, 2),
        mot_de_passe="Motdepasse1",
    )


@pytest.fixture
def compte_bob(
    service_auth: ServiceAuthentification,
    service_comptes: ServiceComptes,
    courant: CompteBancaire,
    alice_connectee: User,
) -> CompteBancaire:
    """Compte courant de Bob. Après cette fixture, c'est de nouveau Alice qui est connectée."""
    inscrire_bob(service_auth)
    service_auth.connecter("bob@example.com", "Motdepasse1")
    compte = service_comptes.ouvrir_compte("COURANT")
    service_auth.connecter(alice_connectee.email, "Secret123")
    return compte


def test_rg10_virement_vers_un_autre_client_par_iban(
    service_operations: ServiceOperations,
    depot: DepotJson,
    courant: CompteBancaire,
    compte_bob: CompteBancaire,
) -> None:
    service_operations.deposer(courant.id, "200")
    # L'IBAN est saisi en minuscules et sans tirets : il est accepté (RG4)
    iban_saisi = compte_bob.iban.lower().replace("-", "")
    service_operations.virer_vers_iban(courant.id, iban_saisi, "75.50", "Remboursement")

    assert solde(depot, courant.id) == Decimal("124.50")
    assert solde(depot, compte_bob.id) == Decimal("75.50")


def test_rg10_virement_solde_insuffisant(
    service_operations: ServiceOperations,
    depot: DepotJson,
    courant: CompteBancaire,
    livret: CompteBancaire,
) -> None:
    service_operations.deposer(courant.id, "50")
    with pytest.raises(SoldeInsuffisantError):
        service_operations.virer_entre_mes_comptes(courant.id, livret.id, "50.01")
    assert solde(depot, courant.id) == Decimal("50.00")
    assert solde(depot, livret.id) == Decimal("0.00")


def test_rg10_virement_minimum_1_euro(
    service_operations: ServiceOperations, courant: CompteBancaire, livret: CompteBancaire
) -> None:
    service_operations.deposer(courant.id, "50")
    with pytest.raises(OperationInvalideError):
        service_operations.virer_entre_mes_comptes(courant.id, livret.id, "0.99")


def test_rg10_virement_vers_le_meme_compte(
    service_operations: ServiceOperations, courant: CompteBancaire
) -> None:
    service_operations.deposer(courant.id, "50")
    with pytest.raises(OperationInvalideError):
        service_operations.virer_entre_mes_comptes(courant.id, courant.id, "10")


def test_rg10_iban_inconnu(service_operations: ServiceOperations, courant: CompteBancaire) -> None:
    service_operations.deposer(courant.id, "50")
    with pytest.raises(CompteIntrouvableError):
        service_operations.virer_vers_iban(courant.id, "FR76-KPBK-0000-0000-0000-0000-000", "10")


def test_rg4_iban_mal_ecrit(service_operations: ServiceOperations, courant: CompteBancaire) -> None:
    service_operations.deposer(courant.id, "50")
    with pytest.raises(IbanInvalideError):
        service_operations.virer_vers_iban(courant.id, "FR76-1234", "10")


def test_rg11_un_virement_produit_deux_transactions(
    service_operations: ServiceOperations,
    depot: DepotJson,
    courant: CompteBancaire,
    livret: CompteBancaire,
) -> None:
    service_operations.deposer(courant.id, "100")
    emis, recu = service_operations.virer_entre_mes_comptes(courant.id, livret.id, "40")

    assert emis.type is TypeTransaction.VIREMENT_EMIS
    assert recu.type is TypeTransaction.VIREMENT_RECU
    for transaction in (emis, recu):
        assert transaction.compte_source_id == courant.id
        assert transaction.compte_destinataire_id == livret.id
        assert transaction.montant == Decimal("40.00")
    # Les deux sont bien enregistrées (avec le dépôt : 3 transactions)
    assert len(depot.lister_transactions()) == 3


def test_rg11_atomique_si_le_destinataire_est_bloque(
    service_operations: ServiceOperations,
    service_comptes: ServiceComptes,
    service_auth: ServiceAuthentification,
    depot: DepotJson,
    admin: User,
    alice_connectee: User,
    courant: CompteBancaire,
    livret: CompteBancaire,
) -> None:
    """Le débit réussirait, mais le crédit échoue : rien ne doit bouger."""
    service_operations.deposer(courant.id, "100")
    connecter_admin(service_auth)
    service_comptes.bloquer_compte(livret.id)
    service_auth.connecter(alice_connectee.email, "Secret123")

    with pytest.raises(CompteBloqueError):
        service_operations.virer_entre_mes_comptes(courant.id, livret.id, "40")

    assert solde(depot, courant.id) == Decimal("100.00")  # pas débité
    assert solde(depot, livret.id) == Decimal("0.00")
    assert len(depot.lister_transactions()) == 1  # seulement le dépôt


def test_rg11_atomique_si_le_plafond_du_livret_est_depasse(
    service_operations: ServiceOperations,
    depot: DepotJson,
    courant: CompteBancaire,
    livret: CompteBancaire,
) -> None:
    for _ in range(25):  # 25 000 € sur le compte courant
        service_operations.deposer(courant.id, "1000")

    with pytest.raises(PlafondCompteDepasseError):
        service_operations.virer_entre_mes_comptes(courant.id, livret.id, "23000")

    assert solde(depot, courant.id) == Decimal("25000.00")
    assert solde(depot, livret.id) == Decimal("0.00")


# --- RG2 : accès ------------------------------------------------------------------------------


def test_rg2_operation_sans_connexion(
    service_operations: ServiceOperations,
    service_auth: ServiceAuthentification,
    courant: CompteBancaire,
) -> None:
    service_auth.deconnecter()
    with pytest.raises(AccesRefuseError):
        service_operations.deposer(courant.id, "10")


def test_operation_sur_le_compte_d_un_autre(
    service_operations: ServiceOperations, compte_bob: CompteBancaire
) -> None:
    """Alice ne peut ni déposer, ni retirer, ni virer depuis le compte de Bob."""
    with pytest.raises(CompteIntrouvableError):
        service_operations.retirer(compte_bob.id, "10")


# --- RG12 : historique ------------------------------------------------------------------------


def test_rg12_chaque_operation_reussie_est_historisee(
    service_operations: ServiceOperations, courant: CompteBancaire, livret: CompteBancaire
) -> None:
    service_operations.deposer(courant.id, "500")
    service_operations.retirer(courant.id, "50")
    service_operations.virer_entre_mes_comptes(courant.id, livret.id, "100")

    types = [t.type for t in service_operations.historique()]
    # Du plus récent au plus ancien
    assert types == [
        TypeTransaction.VIREMENT_RECU,
        TypeTransaction.VIREMENT_EMIS,
        TypeTransaction.RETRAIT,
        TypeTransaction.DEPOT,
    ]


def test_rg12_une_operation_echouee_n_est_pas_historisee(
    service_operations: ServiceOperations, courant: CompteBancaire
) -> None:
    with pytest.raises(SoldeInsuffisantError):
        service_operations.retirer(courant.id, "10")
    assert service_operations.historique() == []


def test_historique_filtre_par_compte(
    service_operations: ServiceOperations, courant: CompteBancaire, livret: CompteBancaire
) -> None:
    service_operations.deposer(courant.id, "500")
    service_operations.virer_entre_mes_comptes(courant.id, livret.id, "100")

    historique_livret = service_operations.historique(id_compte=livret.id)

    assert [t.type for t in historique_livret] == [TypeTransaction.VIREMENT_RECU]
    assert historique_livret[0].montant_signe == Decimal("100.00")


def test_historique_filtre_par_type(
    service_operations: ServiceOperations, courant: CompteBancaire
) -> None:
    service_operations.deposer(courant.id, "500")
    service_operations.retirer(courant.id, "20")
    service_operations.deposer(courant.id, "30")

    depots = service_operations.historique(type_transaction=TypeTransaction.DEPOT)

    assert [t.montant for t in depots] == [Decimal("30.00"), Decimal("500.00")]


def test_historique_filtre_par_periode(
    service_operations: ServiceOperations, horloge: HorlogeFactice, courant: CompteBancaire
) -> None:
    service_operations.deposer(courant.id, "10")  # 10 décembre
    horloge.avancer(minutes=24 * 60)
    service_operations.deposer(courant.id, "20")  # 11 décembre
    horloge.avancer(minutes=24 * 60)
    service_operations.deposer(courant.id, "30")  # 12 décembre

    du_11 = service_operations.historique(debut=date(2026, 12, 11), fin=date(2026, 12, 11))
    a_partir_du_11 = service_operations.historique(debut=date(2026, 12, 11))
    jusqu_au_11 = service_operations.historique(fin=date(2026, 12, 11))

    assert [t.montant for t in du_11] == [Decimal("20.00")]
    assert len(a_partir_du_11) == 2
    assert len(jusqu_au_11) == 2


def test_historique_periode_a_l_envers(
    service_operations: ServiceOperations, courant: CompteBancaire
) -> None:
    with pytest.raises(DonneeInvalideError):
        service_operations.historique(debut=date(2026, 12, 31), fin=date(2026, 12, 1))


def test_historique_ne_montre_que_ses_comptes(
    service_operations: ServiceOperations,
    service_auth: ServiceAuthentification,
    courant: CompteBancaire,
    compte_bob: CompteBancaire,
) -> None:
    service_operations.deposer(courant.id, "200")
    service_operations.virer_vers_iban(courant.id, compte_bob.iban, "50")
    service_auth.connecter("bob@example.com", "Motdepasse1")

    historique_bob = service_operations.historique()

    # Bob voit seulement le virement reçu, pas le dépôt ni le virement émis d'Alice
    assert [t.type for t in historique_bob] == [TypeTransaction.VIREMENT_RECU]
