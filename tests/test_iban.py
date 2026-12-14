"""Tests du format et de la génération des IBAN (RG4)."""

import random
import re

import pytest

from kampusbank.domaine.exceptions import IbanInvalideError
from kampusbank.domaine.iban import generer_iban
from kampusbank.domaine.validation import valider_iban

# Le format exact demandé par le cahier des charges
FORMAT_RG4 = re.compile(r"^FR76-KPBK-\d{4}-\d{4}-\d{4}-\d{4}-\d{3}$")


def test_rg4_iban_genere_au_bon_format() -> None:
    aleatoire = random.Random(0)
    for _ in range(50):
        assert FORMAT_RG4.match(generer_iban(aleatoire))


def test_rg4_iban_genere_au_hasard() -> None:
    aleatoire = random.Random(0)
    ibans = {generer_iban(aleatoire) for _ in range(50)}
    assert len(ibans) == 50


def test_rg4_meme_graine_meme_iban() -> None:
    """Avec une graine fixe, le hasard devient prévisible : pratique pour les tests."""
    assert generer_iban(random.Random(42)) == generer_iban(random.Random(42))


@pytest.mark.parametrize(
    "saisie",
    [
        "FR76-KPBK-1234-5678-9012-3456-789",
        "fr76-kpbk-1234-5678-9012-3456-789",
        "FR76KPBK1234567890123456789",
        "  FR76 KPBK 1234 5678 9012 3456 789  ",
    ],
)
def test_rg4_saisie_d_iban_acceptee_et_remise_au_format(saisie: str) -> None:
    assert valider_iban(saisie) == "FR76-KPBK-1234-5678-9012-3456-789"


@pytest.mark.parametrize(
    "saisie",
    [
        "",
        "FR76-KPBK-1234-5678-9012-3456-78",  # un chiffre en moins
        "FR76-KPBK-1234-5678-9012-3456-7890",  # un chiffre en trop
        "FR76-ABCD-1234-5678-9012-3456-789",  # mauvaise banque
        "DE76-KPBK-1234-5678-9012-3456-789",  # mauvais pays
        "FR76-KPBK-1234-5678-9012-3456-78A",  # une lettre
    ],
)
def test_rg4_iban_invalide_refuse(saisie: str) -> None:
    with pytest.raises(IbanInvalideError):
        valider_iban(saisie)
