"""Tests de la classe User (encapsulation et validation à la création)."""

from datetime import date

import pytest

from kampusbank.domaine.exceptions import (
    ChampObligatoireError,
    EmailInvalideError,
    TelephoneInvalideError,
)
from kampusbank.domaine.utilisateur import User


def test_creation_client(client: User) -> None:
    assert client.id == 1
    assert client.nom_complet == "Alice Martin"
    assert client.email == "alice.martin@example.com"
    assert client.date_naissance == date(2000, 5, 17)


def test_admin_faux_par_defaut(client: User) -> None:
    assert client.admin is False


def test_creation_administrateur() -> None:
    admin = User(
        id=2,
        nom="Admin",
        prenom="Kampus",
        email="admin@kampusbank.fr",
        telephone="0100000000",
        adresse="1 rue de la Banque",
        date_naissance=date(1980, 1, 1),
        mot_de_passe_hash="$2b$04$factice",
        admin=True,
    )
    assert admin.admin is True


def test_rg14_creation_avec_email_invalide_refusee() -> None:
    with pytest.raises(EmailInvalideError):
        User(
            id=3,
            nom="Durand",
            prenom="Paul",
            email="pas-un-email",
            telephone="0612345678",
            adresse="Lyon",
            date_naissance=date(1999, 1, 1),
            mot_de_passe_hash="$2b$04$factice",
        )


def test_rg15_modification_avec_telephone_invalide_refusee(client: User) -> None:
    with pytest.raises(TelephoneInvalideError):
        client.telephone = "123"
    # La valeur précédente est conservée
    assert client.telephone == "0612345678"


def test_modification_valide_du_profil(client: User) -> None:
    client.adresse = "  5 avenue Foch, Lyon  "
    client.email = "Alice.Nouvelle@Example.com"
    assert client.adresse == "5 avenue Foch, Lyon"
    assert client.email == "alice.nouvelle@example.com"


def test_nom_vide_refuse(client: User) -> None:
    with pytest.raises(ChampObligatoireError):
        client.nom = "   "


def test_id_en_lecture_seule(client: User) -> None:
    """L'identifiant n'a pas de setter : on ne peut pas le modifier."""
    with pytest.raises(AttributeError):
        client.id = 99  # type: ignore[misc]


def test_changer_mot_de_passe_hash(client: User) -> None:
    client.changer_mot_de_passe_hash("$2b$04$nouveau")
    assert client.mot_de_passe_hash == "$2b$04$nouveau"


def test_repr_ne_montre_pas_le_hachage(client: User) -> None:
    assert "$2b$" not in repr(client)
