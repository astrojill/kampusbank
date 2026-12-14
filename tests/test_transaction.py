"""Tests de la classe Transaction (immuabilité, cohérence, RG17)."""

from dataclasses import FrozenInstanceError
from datetime import datetime
from decimal import Decimal

import pytest

from kampusbank.domaine.exceptions import MontantInvalideError, OperationInvalideError
from kampusbank.domaine.transaction import Transaction, TypeTransaction

MAINTENANT = datetime(2026, 12, 10, 14, 0)


def transaction(
    type_transaction: TypeTransaction,
    source: int | None,
    destinataire: int | None,
    montant: str = "50.00",
) -> Transaction:
    """Fabrique une transaction de test."""
    return Transaction(
        id=1,
        compte_source_id=source,
        compte_destinataire_id=destinataire,
        type=type_transaction,
        montant=Decimal(montant),
        date=MAINTENANT,
    )


def test_transaction_immuable() -> None:
    depot = transaction(TypeTransaction.DEPOT, None, 1)
    with pytest.raises(FrozenInstanceError):
        depot.montant = Decimal("1000000")  # type: ignore[misc]


def test_libelle_facultatif() -> None:
    assert transaction(TypeTransaction.DEPOT, None, 1).libelle == ""


@pytest.mark.parametrize("montant", ["0", "-10", "10.001"])
def test_rg17_montant_invalide(montant: str) -> None:
    with pytest.raises(MontantInvalideError):
        transaction(TypeTransaction.DEPOT, None, 1, montant)


@pytest.mark.parametrize(
    ("type_transaction", "source", "destinataire"),
    [
        (TypeTransaction.DEPOT, 1, None),  # un dépôt n'a pas de source
        (TypeTransaction.RETRAIT, None, 1),  # un retrait n'a pas de destinataire
        (TypeTransaction.VIREMENT_EMIS, 1, None),  # un virement a deux comptes
        (TypeTransaction.VIREMENT_RECU, 1, 1),  # ... différents
        (TypeTransaction.ANNULATION, 1, 2),  # une annulation : un seul compte
        (TypeTransaction.ANNULATION, None, None),
    ],
)
def test_transaction_incoherente_refusee(
    type_transaction: TypeTransaction, source: int | None, destinataire: int | None
) -> None:
    with pytest.raises(OperationInvalideError):
        transaction(type_transaction, source, destinataire)


@pytest.mark.parametrize(
    ("type_transaction", "source", "destinataire", "compte_concerne", "montant_signe"),
    [
        (TypeTransaction.DEPOT, None, 1, 1, Decimal("50.00")),
        (TypeTransaction.RETRAIT, 1, None, 1, Decimal("-50.00")),
        (TypeTransaction.VIREMENT_EMIS, 1, 2, 1, Decimal("-50.00")),
        (TypeTransaction.VIREMENT_RECU, 1, 2, 2, Decimal("50.00")),
        (TypeTransaction.ANNULATION, None, 3, 3, Decimal("50.00")),
        (TypeTransaction.ANNULATION, 3, None, 3, Decimal("-50.00")),
    ],
)
def test_compte_concerne_et_sens(
    type_transaction: TypeTransaction,
    source: int | None,
    destinataire: int | None,
    compte_concerne: int,
    montant_signe: Decimal,
) -> None:
    t = transaction(type_transaction, source, destinataire)
    assert t.compte_concerne_id == compte_concerne
    assert t.montant_signe == montant_signe


def test_libelle_du_type_pour_l_affichage() -> None:
    assert transaction(TypeTransaction.VIREMENT_EMIS, 1, 2).libelle_type == "Virement émis"
