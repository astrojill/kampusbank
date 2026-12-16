"""Tests de l'inscription, de la connexion et du contrôle d'accès (RG1 à RG3, RG14 à RG16)."""

from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from kampusbank.config.configuration import ConfigSecurite
from kampusbank.domaine.exceptions import (
    AccesRefuseError,
    AuthentificationError,
    EmailDejaUtiliseError,
    EmailInvalideError,
    MotDePasseInvalideError,
    TelephoneInvalideError,
    UtilisateurBloqueError,
)
from kampusbank.domaine.utilisateur import User
from kampusbank.persistance.depot_json import DepotJson
from kampusbank.service.authentification import ServiceAuthentification
from kampusbank.service.hachage import HacheurMotDePasse
from kampusbank.service.session import Session
from tests.conftest import CONFIG_ADMIN, MOT_DE_PASSE_ALICE, HorlogeFactice


def inscrire_bob(service: ServiceAuthentification, **modifications: str) -> User:
    """Inscrit Bob ; ``modifications`` permet de changer un champ pour un test."""
    donnees = {
        "nom": "Durand",
        "prenom": "Bob",
        "email": "bob.durand@example.com",
        "telephone": "0798765432",
        "adresse": "3 place Bellecour, Lyon",
        "mot_de_passe": "Motdepasse1",
    }
    donnees.update(modifications)
    return service.inscrire(date_naissance=date(1998, 3, 2), **donnees)


# --- Inscription ------------------------------------------------------------------


def test_inscription_enregistre_le_client(
    service_auth: ServiceAuthentification, depot: DepotJson
) -> None:
    bob = inscrire_bob(service_auth)
    relu = depot.trouver_utilisateur(bob.id)
    assert relu is not None
    assert relu.nom_complet == "Bob Durand"
    assert relu.admin is False


def test_rg1_mot_de_passe_hache_avant_enregistrement(
    service_auth: ServiceAuthentification,
    depot: DepotJson,
    hacheur: HacheurMotDePasse,
    fichier_donnees: Path,
) -> None:
    bob = inscrire_bob(service_auth)

    # Le mot de passe en clair n'apparaît nulle part dans le fichier de données
    assert "Motdepasse1" not in fichier_donnees.read_text(encoding="utf-8")
    # ... mais le hachage enregistré permet bien de le vérifier
    relu = depot.trouver_utilisateur(bob.id)
    assert relu is not None
    assert hacheur.verifier("Motdepasse1", relu.mot_de_passe_hash)


def test_rg14_email_deja_utilise(service_auth: ServiceAuthentification) -> None:
    inscrire_bob(service_auth)
    with pytest.raises(EmailDejaUtiliseError):
        inscrire_bob(service_auth, email="  BOB.Durand@example.COM ")


def test_rg14_email_invalide(service_auth: ServiceAuthentification) -> None:
    with pytest.raises(EmailInvalideError):
        inscrire_bob(service_auth, email="bob-sans-arobase")


def test_rg15_telephone_invalide(service_auth: ServiceAuthentification) -> None:
    with pytest.raises(TelephoneInvalideError):
        inscrire_bob(service_auth, telephone="12345")


def test_rg16_mot_de_passe_trop_faible(
    service_auth: ServiceAuthentification, depot: DepotJson
) -> None:
    with pytest.raises(MotDePasseInvalideError):
        inscrire_bob(service_auth, mot_de_passe="faible")
    # Rien n'a été enregistré
    assert depot.lister_utilisateurs() == []


# --- Connexion --------------------------------------------------------------------


def test_connexion_reussie_ouvre_la_session(
    service_auth: ServiceAuthentification, session: Session, alice: User
) -> None:
    connecte = service_auth.connecter("Alice.Martin@example.com", MOT_DE_PASSE_ALICE)
    assert connecte.id == alice.id
    assert session.est_connecte()
    assert session.utilisateur is not None
    assert session.utilisateur.id == alice.id


def test_mauvais_mot_de_passe(
    service_auth: ServiceAuthentification, session: Session, alice: User
) -> None:
    with pytest.raises(AuthentificationError):
        service_auth.connecter(alice.email, "Mauvais123")
    assert not session.est_connecte()


def test_email_inconnu_meme_message_que_mauvais_mot_de_passe(
    service_auth: ServiceAuthentification, alice: User
) -> None:
    with pytest.raises(AuthentificationError) as erreur_email:
        service_auth.connecter("inconnu@example.com", MOT_DE_PASSE_ALICE)
    with pytest.raises(AuthentificationError) as erreur_mdp:
        service_auth.connecter(alice.email, "Mauvais123")
    assert str(erreur_email.value) == str(erreur_mdp.value)


def test_deconnexion(
    service_auth: ServiceAuthentification, session: Session, alice_connectee: User
) -> None:
    service_auth.deconnecter()
    assert not session.est_connecte()


# --- RG3 : blocage après 5 échecs ---------------------------------------------------


def echouer(service: ServiceAuthentification, email: str, fois: int) -> None:
    """Tente ``fois`` connexions avec un mauvais mot de passe."""
    for _ in range(fois):
        with pytest.raises(AuthentificationError):
            service.connecter(email, "Mauvais123")


def test_rg3_quatre_echecs_ne_bloquent_pas(
    service_auth: ServiceAuthentification, alice: User
) -> None:
    echouer(service_auth, alice.email, 4)
    assert service_auth.connecter(alice.email, MOT_DE_PASSE_ALICE).id == alice.id


def test_rg3_bloque_au_cinquieme_echec(service_auth: ServiceAuthentification, alice: User) -> None:
    echouer(service_auth, alice.email, 4)
    with pytest.raises(UtilisateurBloqueError):
        service_auth.connecter(alice.email, "Mauvais123")


def test_rg3_bon_mot_de_passe_refuse_pendant_le_blocage(
    service_auth: ServiceAuthentification, horloge: HorlogeFactice, alice: User
) -> None:
    echouer(service_auth, alice.email, 4)
    with pytest.raises(UtilisateurBloqueError):
        service_auth.connecter(alice.email, "Mauvais123")

    horloge.avancer(minutes=14)
    with pytest.raises(UtilisateurBloqueError):
        service_auth.connecter(alice.email, MOT_DE_PASSE_ALICE)


def test_rg3_debloque_apres_15_minutes(
    service_auth: ServiceAuthentification, horloge: HorlogeFactice, alice: User
) -> None:
    echouer(service_auth, alice.email, 4)
    with pytest.raises(UtilisateurBloqueError):
        service_auth.connecter(alice.email, "Mauvais123")

    horloge.avancer(minutes=15)
    assert service_auth.connecter(alice.email, MOT_DE_PASSE_ALICE).id == alice.id


def test_rg3_les_echecs_doivent_etre_consecutifs(
    service_auth: ServiceAuthentification, alice: User
) -> None:
    """Une connexion réussie remet le compteur à zéro."""
    echouer(service_auth, alice.email, 4)
    service_auth.connecter(alice.email, MOT_DE_PASSE_ALICE)
    echouer(service_auth, alice.email, 4)  # 4 nouveaux échecs : toujours pas bloquée
    assert service_auth.connecter(alice.email, MOT_DE_PASSE_ALICE).id == alice.id


def test_rg3_le_blocage_survit_a_un_redemarrage(
    service_auth: ServiceAuthentification,
    hacheur: HacheurMotDePasse,
    config_securite: ConfigSecurite,
    horloge: HorlogeFactice,
    fichier_donnees: Path,
    alice: User,
) -> None:
    echouer(service_auth, alice.email, 4)
    with pytest.raises(UtilisateurBloqueError):
        service_auth.connecter(alice.email, "Mauvais123")

    # On "relance l'application" : nouveau dépôt, nouvelle session, même fichier
    relance = ServiceAuthentification(
        DepotJson(fichier_donnees), hacheur, Session(), config_securite, horloge
    )
    with pytest.raises(UtilisateurBloqueError):
        relance.connecter(alice.email, MOT_DE_PASSE_ALICE)


# --- RG2 : contrôle d'accès ------------------------------------------------------


def test_rg2_personne_connecte(session: Session) -> None:
    with pytest.raises(AccesRefuseError):
        session.exiger_connexion()


def test_rg2_client_connecte_accede_aux_fonctions_client(
    session: Session, alice_connectee: User
) -> None:
    assert session.exiger_connexion().id == alice_connectee.id


def test_rg2_client_refuse_aux_fonctions_admin(session: Session, alice_connectee: User) -> None:
    with pytest.raises(AccesRefuseError):
        session.exiger_admin()


def test_rg2_admin_accede_aux_fonctions_admin(
    service_auth: ServiceAuthentification, session: Session
) -> None:
    service_auth.initialiser_admin(CONFIG_ADMIN)
    service_auth.connecter(CONFIG_ADMIN.email, CONFIG_ADMIN.mot_de_passe)
    assert session.exiger_admin().admin is True


def test_rg2_apres_deconnexion_plus_d_acces(
    service_auth: ServiceAuthentification, session: Session, alice_connectee: User
) -> None:
    service_auth.deconnecter()
    with pytest.raises(AccesRefuseError):
        session.exiger_connexion()


# --- Administrateur initial ---------------------------------------------------------


def test_admin_initial_cree_une_seule_fois(
    service_auth: ServiceAuthentification, depot: DepotJson, hacheur: HacheurMotDePasse
) -> None:
    service_auth.initialiser_admin(CONFIG_ADMIN)
    service_auth.initialiser_admin(CONFIG_ADMIN)  # deuxième lancement : rien ne change

    utilisateurs = depot.lister_utilisateurs()
    assert len(utilisateurs) == 1
    admin = utilisateurs[0]
    assert admin.admin is True
    assert admin.mot_de_passe_hash != "Admin1234"
    assert hacheur.verifier("Admin1234", admin.mot_de_passe_hash)


def test_pas_de_second_admin_si_l_admin_change_d_email(
    service_auth: ServiceAuthentification, depot: DepotJson, hacheur: HacheurMotDePasse
) -> None:
    """Bug corrigé : l'admin qui change d'email ne doit pas faire recréer un admin."""
    service_auth.initialiser_admin(CONFIG_ADMIN)
    admin = depot.trouver_utilisateur_par_email(CONFIG_ADMIN.email)
    assert admin is not None
    admin.email = "chef@kampusbank.fr"
    depot.enregistrer_utilisateur(admin)

    service_auth.initialiser_admin(CONFIG_ADMIN)  # lancement suivant de l'application

    admins = [u for u in depot.lister_utilisateurs() if u.admin]
    assert [a.email for a in admins] == ["chef@kampusbank.fr"]


def test_admin_initial_avec_l_email_d_un_client(
    service_auth: ServiceAuthentification, alice: User
) -> None:
    """Si un client utilise déjà l'email prévu pour l'admin, on refuse clairement."""
    config = replace(CONFIG_ADMIN, email=alice.email)
    with pytest.raises(EmailDejaUtiliseError):
        service_auth.initialiser_admin(config)
