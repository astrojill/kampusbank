"""Tests du hachage des mots de passe (RG1).

Le test "haché automatiquement AVANT d'être enregistré" est dans
test_authentification.py (test_rg1_mot_de_passe_hache_avant_enregistrement).
"""

from kampusbank.service.hachage import HacheurMotDePasse


def test_rg1_le_hachage_ne_contient_pas_le_mot_de_passe(hacheur: HacheurMotDePasse) -> None:
    hachage = hacheur.hacher("Secret123")
    assert hachage != "Secret123"
    assert "Secret123" not in hachage


def test_rg1_le_hachage_est_au_format_bcrypt(hacheur: HacheurMotDePasse) -> None:
    assert hacheur.hacher("Secret123").startswith("$2b$")


def test_rg1_bon_mot_de_passe_verifie(hacheur: HacheurMotDePasse) -> None:
    hachage = hacheur.hacher("Secret123")
    assert hacheur.verifier("Secret123", hachage) is True


def test_rg1_mauvais_mot_de_passe_refuse(hacheur: HacheurMotDePasse) -> None:
    hachage = hacheur.hacher("Secret123")
    assert hacheur.verifier("Secret124", hachage) is False


def test_rg1_deux_hachages_du_meme_mot_de_passe_sont_differents(
    hacheur: HacheurMotDePasse,
) -> None:
    """Grâce au sel aléatoire de bcrypt."""
    assert hacheur.hacher("Secret123") != hacheur.hacher("Secret123")


def test_hachage_illisible_refuse_sans_planter(hacheur: HacheurMotDePasse) -> None:
    assert hacheur.verifier("Secret123", "pas-un-hachage-bcrypt") is False
