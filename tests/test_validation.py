"""Tests du module de validation (RG14 à RG17, EC5)."""

from datetime import date
from decimal import Decimal

import pytest

from kampusbank.domaine.exceptions import (
    ChampObligatoireError,
    DateNaissanceInvalideError,
    EmailInvalideError,
    IbanInvalideError,
    KampusBankError,
    MontantInvalideError,
    MotDePasseInvalideError,
    TelephoneInvalideError,
)
from kampusbank.domaine.validation import (
    valider_date_naissance,
    valider_email,
    valider_iban,
    valider_montant,
    valider_mot_de_passe,
    valider_telephone,
    valider_texte_obligatoire,
)

# --- Champs obligatoires ----------------------------------------------------


def test_texte_obligatoire_retire_les_espaces() -> None:
    assert valider_texte_obligatoire("  Martin  ", "nom") == "Martin"


@pytest.mark.parametrize("valeur", ["", "   "])
def test_texte_obligatoire_vide_refuse(valeur: str) -> None:
    with pytest.raises(ChampObligatoireError):
        valider_texte_obligatoire(valeur, "nom")


# --- RG14 : email -----------------------------------------------------------


@pytest.mark.parametrize(
    "email",
    ["alice@example.com", "a.b-c+d@mail.univ.fr", "PRENOM.NOM@KAMPUS.FR"],
)
def test_rg14_email_valide_accepte(email: str) -> None:
    assert valider_email(email) == email.lower()


def test_rg14_email_mis_en_minuscules_et_sans_espaces() -> None:
    assert valider_email("  Alice@Example.COM ") == "alice@example.com"


@pytest.mark.parametrize(
    "email",
    ["", "alice", "alice@", "@example.com", "alice@example", "alice example@test.fr", "a@b.c"],
)
def test_rg14_email_invalide_refuse(email: str) -> None:
    with pytest.raises(EmailInvalideError):
        valider_email(email)


# --- RG15 : téléphone -------------------------------------------------------


def test_rg15_telephone_10_chiffres_accepte() -> None:
    assert valider_telephone("0612345678") == "0612345678"


def test_rg15_telephone_avec_espaces_accepte() -> None:
    assert valider_telephone("06 12 34 56 78") == "0612345678"


@pytest.mark.parametrize(
    "telephone",
    ["", "061234567", "06123456789", "06-12-34-56", "06123456ab", "+33612345678"],
)
def test_rg15_telephone_invalide_refuse(telephone: str) -> None:
    with pytest.raises(TelephoneInvalideError):
        valider_telephone(telephone)


# --- RG16 : mot de passe ----------------------------------------------------


def test_rg16_mot_de_passe_valide_accepte() -> None:
    assert valider_mot_de_passe("Secret123") == "Secret123"


@pytest.mark.parametrize(
    ("mot_de_passe", "raison"),
    [
        ("Abc1234", "moins de 8 caractères"),
        ("secret123", "aucune majuscule"),
        ("SecretSecret", "aucun chiffre"),
        ("A1" + "a" * 80, "trop long pour bcrypt"),
    ],
)
def test_rg16_mot_de_passe_faible_refuse(mot_de_passe: str, raison: str) -> None:
    with pytest.raises(MotDePasseInvalideError):
        valider_mot_de_passe(mot_de_passe)


# --- Date de naissance ------------------------------------------------------


def test_date_naissance_passee_acceptee() -> None:
    assert valider_date_naissance(date(2000, 1, 1), aujourd_hui=date(2026, 1, 1)) == date(
        2000, 1, 1
    )


def test_date_naissance_future_refusee() -> None:
    with pytest.raises(DateNaissanceInvalideError):
        valider_date_naissance(date(2030, 1, 1), aujourd_hui=date(2026, 1, 1))


# --- RG17 : montants --------------------------------------------------------


@pytest.mark.parametrize(
    ("saisie", "attendu"),
    [
        ("10", Decimal("10.00")),
        ("10.5", Decimal("10.50")),
        ("10,25", Decimal("10.25")),
        (" 1000.00 ", Decimal("1000.00")),
        (42, Decimal("42.00")),
        (Decimal("0.01"), Decimal("0.01")),
    ],
)
def test_rg17_montant_valide_accepte(saisie: str | int | Decimal, attendu: Decimal) -> None:
    assert valider_montant(saisie) == attendu


def test_rg17_montant_toujours_a_deux_decimales() -> None:
    assert str(valider_montant("7")) == "7.00"


@pytest.mark.parametrize(
    "saisie",
    ["0", "-5", "10.555", "abc", "", "NaN", "Infinity", "1e40", 0, -3, Decimal("0.001")],
)
def test_rg17_montant_invalide_refuse(saisie: str | int | Decimal) -> None:
    with pytest.raises(MontantInvalideError):
        valider_montant(saisie)


def test_rg17_float_refuse() -> None:
    """Les float sont refusés : 0.1 + 0.2 ne vaut pas 0.3 en virgule flottante."""
    with pytest.raises(MontantInvalideError):
        valider_montant(0.1 + 0.2)  # type: ignore[arg-type]


def test_rg17_booleen_refuse() -> None:
    with pytest.raises(MontantInvalideError):
        valider_montant(True)


# --- EC4 : toutes ces erreurs sont des erreurs métier ------------------------


def test_erreurs_de_validation_derivent_de_kampusbankerror() -> None:
    with pytest.raises(KampusBankError):
        valider_email("pas-un-email")


@pytest.mark.parametrize(
    ("saisie", "attendu"),
    [
        ("1 000", Decimal("1000.00")),
        ("1 000,50", Decimal("1000.50")),
        ("2 500", Decimal("2500.00")),
    ],
)
def test_rg17_espaces_entre_les_milliers_acceptes(saisie: str, attendu: Decimal) -> None:
    assert valider_montant(saisie) == attendu


def test_rg17_montant_vide_message_clair() -> None:
    with pytest.raises(MontantInvalideError, match="Saisissez un montant"):
        valider_montant("   ")


def test_rg4_iban_vide_message_clair() -> None:
    with pytest.raises(IbanInvalideError, match="Saisissez"):
        valider_iban("")
