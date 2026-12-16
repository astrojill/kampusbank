"""Tests de la hiérarchie de comptes (EC2, EC3, RG6, RG7, RG17)."""

from datetime import datetime
from decimal import Decimal

import pytest

from kampusbank.domaine.compte import (
    PEL,
    CompteBancaire,
    CompteCourant,
    LivretA,
    StatutCompte,
)
from kampusbank.domaine.exceptions import (
    CompteBloqueError,
    CompteNonVideError,
    MontantInvalideError,
    PlafondCompteDepasseError,
    SoldeInsuffisantError,
    TypeCompteInconnuError,
)

IBAN = "FR76-KPBK-1234-5678-9012-3456-789"
OUVERTURE = datetime(2026, 12, 10, 14, 0)


def nouveau_compte(classe: type[CompteBancaire] = CompteCourant) -> CompteBancaire:
    """Crée un compte neuf du type demandé."""
    return classe(id=1, proprietaire_id=1, iban=IBAN, date_creation=OUVERTURE)


# --- Ouverture ---------------------------------------------------------------------


def test_compte_neuf_solde_nul_et_actif() -> None:
    compte = nouveau_compte()
    assert compte.solde == Decimal("0.00")
    assert compte.statut is StatutCompte.ACTIF
    assert compte.date_creation == OUVERTURE


@pytest.mark.parametrize(
    ("classe", "code", "libelle"),
    [
        (CompteCourant, "COURANT", "Compte courant"),
        (LivretA, "LIVRET_A", "Livret A"),
        (PEL, "PEL", "PEL"),
    ],
)
def test_type_et_libelle(classe: type[CompteBancaire], code: str, libelle: str) -> None:
    compte = nouveau_compte(classe)
    assert compte.type == code
    assert compte.libelle == libelle


# --- EC2 : hiérarchie et registre des types ------------------------------------------


def test_ec2_compte_bancaire_est_abstraite() -> None:
    with pytest.raises(TypeError):
        CompteBancaire(id=1, proprietaire_id=1, iban=IBAN, date_creation=OUVERTURE)  # type: ignore[abstract]


def test_ec2_les_trois_types_sont_enregistres() -> None:
    codes = {classe.TYPE for classe in CompteBancaire.types_disponibles()}
    assert {"COURANT", "LIVRET_A", "PEL"} <= codes


def test_ec2_retrouver_la_classe_depuis_son_code() -> None:
    assert CompteBancaire.classe_du_type("LIVRET_A") is LivretA


def test_ec2_type_inconnu() -> None:
    with pytest.raises(TypeCompteInconnuError):
        CompteBancaire.classe_du_type("COMPTE_SUISSE")


def test_ec2_une_nouvelle_sous_classe_s_inscrit_toute_seule() -> None:
    """Ajouter un type de compte = écrire une sous-classe, rien d'autre."""

    class CompteJeune(CompteBancaire):
        TYPE = "JEUNE_TEST"
        LIBELLE = "Compte jeune"

        @property
        def plafond(self) -> Decimal | None:
            return Decimal("1600.00")

    try:
        assert CompteBancaire.classe_du_type("JEUNE_TEST") is CompteJeune
        assert CompteJeune in CompteBancaire.types_disponibles()
    finally:
        # Nettoyage : on retire ce type de test du registre pour ne pas
        # perturber les autres tests (EC9 : tests indépendants).
        del CompteBancaire._types_disponibles["JEUNE_TEST"]


# --- EC3 : encapsulation du solde ------------------------------------------------------


def test_ec3_solde_non_modifiable_directement() -> None:
    compte = nouveau_compte()
    with pytest.raises(AttributeError):
        compte.solde = Decimal("1000000")  # type: ignore[misc]


def test_ec3_crediter_puis_debiter() -> None:
    compte = nouveau_compte()
    compte.crediter(Decimal("100.50"))
    compte.debiter(Decimal("30.25"))
    assert compte.solde == Decimal("70.25")


def test_ec3_debiter_tout_le_solde() -> None:
    compte = nouveau_compte()
    compte.crediter(Decimal("50"))
    compte.debiter(Decimal("50"))
    assert compte.solde == Decimal("0.00")


def test_ec3_le_solde_ne_devient_jamais_negatif() -> None:
    compte = nouveau_compte()
    compte.crediter(Decimal("10.00"))
    with pytest.raises(SoldeInsuffisantError):
        compte.debiter(Decimal("10.01"))
    assert compte.solde == Decimal("10.00")  # inchangé


def test_ec3_compte_impossible_a_creer_avec_solde_negatif() -> None:
    with pytest.raises(SoldeInsuffisantError):
        CompteCourant(
            id=1, proprietaire_id=1, iban=IBAN, date_creation=OUVERTURE, solde=Decimal("-1")
        )


@pytest.mark.parametrize("montant", [Decimal("0"), Decimal("-5"), Decimal("1.001")])
def test_rg17_montant_invalide_refuse(montant: Decimal) -> None:
    compte = nouveau_compte()
    with pytest.raises(MontantInvalideError):
        compte.crediter(montant)
    with pytest.raises(MontantInvalideError):
        compte.debiter(montant)


# --- Plafonds propres à chaque type (polymorphisme) ------------------------------------


def test_compte_courant_sans_plafond() -> None:
    compte = nouveau_compte(CompteCourant)
    compte.crediter(Decimal("1000000.00"))
    assert compte.solde == Decimal("1000000.00")


@pytest.mark.parametrize(
    ("classe", "plafond"),
    [(LivretA, Decimal("22950.00")), (PEL, Decimal("61200.00"))],
)
def test_plafond_des_comptes_d_epargne(classe: type[CompteBancaire], plafond: Decimal) -> None:
    compte = nouveau_compte(classe)
    compte.crediter(plafond)  # atteindre le plafond : autorisé
    with pytest.raises(PlafondCompteDepasseError):
        compte.crediter(Decimal("0.01"))  # le dépasser : refusé
    assert compte.solde == plafond


# --- RG7 : compte bloqué -----------------------------------------------------------------


def test_rg7_compte_bloque_refuse_le_credit() -> None:
    compte = nouveau_compte()
    compte.bloquer()
    with pytest.raises(CompteBloqueError):
        compte.crediter(Decimal("10"))


def test_rg7_compte_bloque_refuse_le_debit() -> None:
    compte = nouveau_compte()
    compte.crediter(Decimal("10"))
    compte.bloquer()
    with pytest.raises(CompteBloqueError):
        compte.debiter(Decimal("5"))
    assert compte.solde == Decimal("10.00")


def test_rg7_compte_debloque_fonctionne_a_nouveau() -> None:
    compte = nouveau_compte()
    compte.bloquer()
    assert compte.est_bloque()
    compte.debloquer()
    assert not compte.est_bloque()
    compte.crediter(Decimal("10"))
    assert compte.solde == Decimal("10.00")


# --- RG6 : suppression ------------------------------------------------------------------


def test_rg6_compte_vide_supprimable() -> None:
    nouveau_compte().verifier_suppression_possible()  # ne lève rien


def test_rg6_compte_non_vide_non_supprimable() -> None:
    compte = nouveau_compte()
    compte.crediter(Decimal("0.01"))
    with pytest.raises(CompteNonVideError):
        compte.verifier_suppression_possible()


def test_message_avec_montants_en_francais() -> None:
    compte = nouveau_compte()
    compte.crediter(Decimal("1234.5"))
    with pytest.raises(SoldeInsuffisantError, match="1 234,50 € disponibles, 2 000,00 € demandés"):
        compte.debiter(Decimal("2000"))
