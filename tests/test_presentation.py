"""Tests de la présentation et de la conversion des saisies (couche IHM, sans fenêtre)."""

from datetime import date, datetime
from decimal import Decimal

import pytest

from kampusbank.domaine.compte import CompteBancaire, CompteCourant, LivretA
from kampusbank.domaine.exceptions import DonneeInvalideError
from kampusbank.domaine.transaction import Transaction, TypeTransaction
from kampusbank.domaine.utilisateur import User
from kampusbank.ihm.presentation import (
    chiffres_cles,
    fiche_utilisateur,
    formater_date,
    formater_date_heure,
    formater_montant,
    formater_montant_signe,
    ligne_client,
    ligne_compte,
    ligne_transaction,
    nom_court,
    total_soldes,
)
from kampusbank.ihm.saisie import lire_date, lire_date_facultative
from kampusbank.service.administration import Statistiques


@pytest.mark.parametrize(
    ("montant", "texte"),
    [
        (Decimal("0"), "0,00 €"),
        (Decimal("5.5"), "5,50 €"),
        (Decimal("1094.10"), "1 094,10 €"),
        (Decimal("1234567.89"), "1 234 567,89 €"),
    ],
)
def test_formater_montant(montant: Decimal, texte: str) -> None:
    assert formater_montant(montant) == texte


def test_formater_montant_signe() -> None:
    assert formater_montant_signe(Decimal("50")) == "+50,00 €"
    assert formater_montant_signe(Decimal("-1500")) == "-1 500,00 €"


def test_formater_dates() -> None:
    assert formater_date(date(2000, 5, 17)) == "17/05/2000"
    assert formater_date_heure(datetime(2026, 12, 10, 9, 5)) == "10/12/2026 09:05"


def test_ligne_compte() -> None:
    livret = LivretA(
        id=3,
        proprietaire_id=1,
        iban="FR76-KPBK-1234-5678-9012-3456-789",
        date_creation=datetime(2026, 12, 10, 14, 0),
        solde=Decimal("300"),
    )
    livret.bloquer()

    ligne = ligne_compte(livret)

    assert ligne.solde == "300,00 €"
    assert ligne.statut == "Bloqué"
    assert ligne.texte_choix == "Livret A - FR76-KPBK-1234-5678-9012-3456-789 (300,00 €)"


def test_ligne_transaction() -> None:
    retrait = Transaction(
        id=1,
        compte_source_id=3,
        type=TypeTransaction.RETRAIT,
        montant=Decimal("60"),
        date=datetime(2026, 12, 10, 14, 0),
    )
    ligne = ligne_transaction(retrait, {3: "FR76-KPBK-1234-5678-9012-3456-789"})
    assert ligne.montant == "-60,00 €"
    assert ligne.type == "Retrait"
    assert ligne.est_credit is False


def test_ligne_transaction_d_un_compte_supprime() -> None:
    depot = Transaction(
        id=1,
        compte_destinataire_id=9,
        type=TypeTransaction.DEPOT,
        montant=Decimal("10"),
        date=datetime(2026, 12, 10, 14, 0),
    )
    assert "supprimé" in ligne_transaction(depot, {}).compte


# --- Saisie des dates --------------------------------------------------------------------------


def test_lire_date() -> None:
    assert lire_date(" 17/05/2000 ", "Date de naissance") == date(2000, 5, 17)


@pytest.mark.parametrize("texte", ["", "2000-05-17", "31/02/2000", "17/05", "demain"])
def test_lire_date_invalide(texte: str) -> None:
    with pytest.raises(DonneeInvalideError, match="JJ/MM/AAAA"):
        lire_date(texte, "Date de naissance")


def test_lire_date_facultative() -> None:
    assert lire_date_facultative("   ", "Du") is None
    assert lire_date_facultative("01/12/2026", "Du") == date(2026, 12, 1)


# --- Autres fonctions de présentation ------------------------------------------------


def test_fiche_utilisateur(client: User) -> None:
    fiche = fiche_utilisateur(client)
    assert fiche.nom_complet == "Alice Martin"
    assert fiche.date_naissance == "17/05/2000"


def test_nom_court_et_total_des_soldes() -> None:
    comptes: list[CompteBancaire] = [
        LivretA(
            id=1,
            proprietaire_id=1,
            iban="FR76-KPBK-1234-5678-9012-3456-789",
            date_creation=datetime(2026, 12, 10, 14, 0),
            solde=Decimal("300"),
        ),
        CompteCourant(
            id=2,
            proprietaire_id=1,
            iban="FR76-KPBK-1111-2222-3333-4444-555",
            date_creation=datetime(2026, 12, 10, 14, 0),
            solde=Decimal("1200.50"),
        ),
    ]
    assert nom_court(comptes[0]) == "Livret A (3456-789)"
    assert total_soldes(comptes) == "1 500,50 €"
    assert "LivretA(id=1" in repr(comptes[0])


def test_ligne_client(client: User) -> None:
    ligne = ligne_client(client, 3)
    assert (ligne.nom, ligne.nombre_comptes) == ("Martin", "3")


def test_chiffres_cles() -> None:
    chiffres = chiffres_cles(Statistiques(5, 10, Decimal("12500"), Decimal("9800.40")))
    assert chiffres.nombre_clients == "5"
    assert chiffres.total_operations_depot == "12 500,00 €"
    assert chiffres.total_soldes == "9 800,40 €"
