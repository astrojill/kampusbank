"""Tests du dépôt JSON (EC6). Tout se passe dans un dossier temporaire (EC9)."""

from datetime import datetime, timedelta
from pathlib import Path

import pytest

from kampusbank.domaine.exceptions import PersistanceError
from kampusbank.domaine.utilisateur import User
from kampusbank.persistance.depot import Depot
from kampusbank.persistance.depot_json import DepotJson


def test_depot_json_respecte_le_contrat_depot(depot: DepotJson) -> None:
    assert isinstance(depot, Depot)


def test_depot_vide_au_depart(depot: DepotJson) -> None:
    assert depot.lister_utilisateurs() == []
    assert depot.trouver_utilisateur(1) is None


def test_le_fichier_et_son_dossier_sont_crees(
    depot: DepotJson, client: User, fichier_donnees: Path
) -> None:
    assert not fichier_donnees.exists()
    depot.enregistrer_utilisateur(client)
    assert fichier_donnees.exists()


def test_les_donnees_survivent_a_un_redemarrage(
    depot: DepotJson, client: User, fichier_donnees: Path
) -> None:
    depot.enregistrer_utilisateur(client)

    # Un nouveau dépôt relit le fichier, comme au prochain lancement de l'application
    relu = DepotJson(fichier_donnees).trouver_utilisateur(client.id)

    assert relu is not None
    assert relu.email == client.email
    assert relu.date_naissance == client.date_naissance
    assert relu.mot_de_passe_hash == client.mot_de_passe_hash
    assert relu.admin is False


def test_le_blocage_rg3_est_enregistre(
    depot: DepotJson, client: User, fichier_donnees: Path
) -> None:
    # Seuil de 1 échec pour bloquer tout de suite
    client.enregistrer_echec_connexion(datetime(2026, 12, 10, 14, 0), 1, timedelta(minutes=15))
    depot.enregistrer_utilisateur(client)

    relu = DepotJson(fichier_donnees).trouver_utilisateur(client.id)

    assert relu is not None
    assert relu.bloque_jusqu_a == datetime(2026, 12, 10, 14, 15)


def test_recherche_par_email_sans_tenir_compte_des_majuscules(
    depot: DepotJson, client: User
) -> None:
    depot.enregistrer_utilisateur(client)
    trouve = depot.trouver_utilisateur_par_email("  ALICE.Martin@Example.com ")
    assert trouve is not None
    assert trouve.id == client.id


def test_mise_a_jour_d_un_utilisateur(depot: DepotJson, client: User) -> None:
    depot.enregistrer_utilisateur(client)
    client.adresse = "Nouvelle adresse"
    depot.enregistrer_utilisateur(client)

    assert len(depot.lister_utilisateurs()) == 1
    relu = depot.trouver_utilisateur(client.id)
    assert relu is not None
    assert relu.adresse == "Nouvelle adresse"


def test_le_depot_renvoie_des_copies(depot: DepotJson, client: User) -> None:
    """Modifier un objet lu ne change rien tant qu'on ne l'enregistre pas."""
    depot.enregistrer_utilisateur(client)
    copie = depot.trouver_utilisateur(client.id)
    assert copie is not None
    copie.nom = "Autre"

    relu = depot.trouver_utilisateur(client.id)
    assert relu is not None
    assert relu.nom == "Martin"


def test_suppression(depot: DepotJson, client: User) -> None:
    depot.enregistrer_utilisateur(client)
    depot.supprimer_utilisateur(client.id)
    assert depot.trouver_utilisateur(client.id) is None


def test_les_identifiants_se_suivent(depot: DepotJson) -> None:
    premier = depot.nouvel_id_utilisateur()
    deuxieme = depot.nouvel_id_utilisateur()
    assert (premier, deuxieme) == (1, 2)


def test_le_compteur_d_identifiants_est_enregistre(
    depot: DepotJson, client: User, fichier_donnees: Path
) -> None:
    depot.nouvel_id_utilisateur()
    depot.enregistrer_utilisateur(client)
    depot.supprimer_utilisateur(client.id)

    # Après redémarrage, le prochain id n'est pas 1 même si la liste est vide
    assert DepotJson(fichier_donnees).nouvel_id_utilisateur() == 2


def test_fichier_json_abime(fichier_donnees: Path) -> None:
    fichier_donnees.parent.mkdir(parents=True)
    fichier_donnees.write_text("{ ceci n'est pas du JSON", encoding="utf-8")
    with pytest.raises(PersistanceError):
        DepotJson(fichier_donnees)


def test_utilisateur_mal_enregistre(fichier_donnees: Path) -> None:
    fichier_donnees.parent.mkdir(parents=True)
    fichier_donnees.write_text('{"utilisateurs": [{"id": 1}]}', encoding="utf-8")
    depot = DepotJson(fichier_donnees)
    with pytest.raises(PersistanceError):
        depot.lister_utilisateurs()
