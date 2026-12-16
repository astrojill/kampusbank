"""Tests de la consultation et de la modification du profil (RG2, RG14 à RG16, EC5)."""

from datetime import date

import pytest

from kampusbank.domaine.exceptions import (
    AccesRefuseError,
    AuthentificationError,
    EmailDejaUtiliseError,
    MotDePasseInvalideError,
    TelephoneInvalideError,
    UtilisateurIntrouvableError,
)
from kampusbank.domaine.utilisateur import User
from kampusbank.persistance.depot_json import DepotJson
from kampusbank.service.authentification import ServiceAuthentification
from kampusbank.service.profil import ServiceProfil
from kampusbank.service.session import Session
from tests.conftest import MOT_DE_PASSE_ALICE


def modifier(service: ServiceProfil, utilisateur: User, **modifications: str) -> User:
    """Modifie le profil en gardant les valeurs actuelles sauf celles données."""
    donnees = {
        "nom": utilisateur.nom,
        "prenom": utilisateur.prenom,
        "email": utilisateur.email,
        "telephone": utilisateur.telephone,
        "adresse": utilisateur.adresse,
    }
    donnees.update(modifications)
    return service.modifier_profil(date_naissance=utilisateur.date_naissance, **donnees)


def test_rg2_profil_inaccessible_sans_connexion(service_profil: ServiceProfil, alice: User) -> None:
    with pytest.raises(AccesRefuseError):
        service_profil.consulter_profil()


def test_consulter_son_profil(service_profil: ServiceProfil, alice_connectee: User) -> None:
    assert service_profil.consulter_profil().email == alice_connectee.email


def test_modification_enregistree(
    service_profil: ServiceProfil, depot: DepotJson, session: Session, alice_connectee: User
) -> None:
    modifier(
        service_profil, alice_connectee, adresse="5 avenue Foch, Lyon", telephone="06 00 00 00 01"
    )

    relu = depot.trouver_utilisateur(alice_connectee.id)
    assert relu is not None
    assert relu.adresse == "5 avenue Foch, Lyon"
    assert relu.telephone == "0600000001"
    # La session connaît la nouvelle version
    assert session.utilisateur is not None
    assert session.utilisateur.adresse == "5 avenue Foch, Lyon"


def test_garder_son_propre_email(service_profil: ServiceProfil, alice_connectee: User) -> None:
    """Modifier son profil sans changer d'email ne doit pas déclencher RG14."""
    assert modifier(service_profil, alice_connectee, nom="Martin-Dupont").nom == "Martin-Dupont"


def test_rg14_email_d_un_autre_client_refuse(
    service_auth: ServiceAuthentification, service_profil: ServiceProfil, alice_connectee: User
) -> None:
    service_auth.inscrire(
        nom="Durand",
        prenom="Bob",
        email="bob@example.com",
        telephone="0798765432",
        adresse="Lyon",
        date_naissance=date(1998, 3, 2),
        mot_de_passe="Motdepasse1",
    )
    with pytest.raises(EmailDejaUtiliseError):
        modifier(service_profil, alice_connectee, email="bob@example.com")


def test_rg15_modification_invalide_ne_change_rien(
    service_profil: ServiceProfil, depot: DepotJson, alice_connectee: User
) -> None:
    """Le nom est valide mais pas le téléphone : RIEN ne doit être enregistré."""
    with pytest.raises(TelephoneInvalideError):
        modifier(service_profil, alice_connectee, nom="Nouveau", telephone="123")

    relu = depot.trouver_utilisateur(alice_connectee.id)
    assert relu is not None
    assert relu.nom == "Martin"


def test_changer_mot_de_passe(
    service_profil: ServiceProfil, service_auth: ServiceAuthentification, alice_connectee: User
) -> None:
    service_profil.changer_mot_de_passe(MOT_DE_PASSE_ALICE, "Nouveau456")
    service_auth.deconnecter()

    with pytest.raises(AuthentificationError):
        service_auth.connecter(alice_connectee.email, MOT_DE_PASSE_ALICE)
    assert service_auth.connecter(alice_connectee.email, "Nouveau456").id == alice_connectee.id


def test_changer_mot_de_passe_avec_mauvais_ancien(
    service_profil: ServiceProfil, alice_connectee: User
) -> None:
    with pytest.raises(AuthentificationError):
        service_profil.changer_mot_de_passe("Mauvais123", "Nouveau456")


def test_rg16_nouveau_mot_de_passe_trop_faible(
    service_profil: ServiceProfil, alice_connectee: User
) -> None:
    with pytest.raises(MotDePasseInvalideError):
        service_profil.changer_mot_de_passe(MOT_DE_PASSE_ALICE, "faible")


def test_profil_d_un_utilisateur_supprime(
    service_profil: ServiceProfil, depot: DepotJson, alice_connectee: User
) -> None:
    depot.supprimer_utilisateur(alice_connectee.id)
    with pytest.raises(UtilisateurIntrouvableError):
        service_profil.consulter_profil()
