"""Tests du dépôt JSON (EC6). Tout se passe dans un dossier temporaire (EC9)."""

from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest

from kampusbank.domaine.compte import LivretA, StatutCompte
from kampusbank.domaine.exceptions import PersistanceError
from kampusbank.domaine.transaction import Transaction, TypeTransaction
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


# --- Comptes bancaires ------------------------------------------------------------------

IBAN_TEST = "FR76-KPBK-1111-2222-3333-4444-555"


def nouveau_livret(depot: DepotJson, proprietaire_id: int = 1) -> LivretA:
    """Crée un Livret A avec 150 € (non enregistré)."""
    livret = LivretA(
        id=depot.nouvel_id_compte(),
        proprietaire_id=proprietaire_id,
        iban=IBAN_TEST,
        date_creation=datetime(2026, 12, 10, 14, 0),
    )
    livret.crediter(Decimal("150.00"))
    return livret


def test_compte_relu_a_l_identique(depot: DepotJson, fichier_donnees: Path) -> None:
    livret = nouveau_livret(depot)
    livret.bloquer()
    depot.enregistrer_compte(livret)

    relu = DepotJson(fichier_donnees).trouver_compte(livret.id)

    assert isinstance(relu, LivretA)  # la bonne sous-classe est recréée (EC2)
    assert relu.solde == Decimal("150.00")
    assert relu.statut is StatutCompte.BLOQUE
    assert relu.date_creation == datetime(2026, 12, 10, 14, 0)


def test_solde_enregistre_en_texte_pour_garder_la_precision(
    depot: DepotJson, fichier_donnees: Path
) -> None:
    depot.enregistrer_compte(nouveau_livret(depot))
    assert '"solde": "150.00"' in fichier_donnees.read_text(encoding="utf-8")


def test_trouver_un_compte_par_iban(depot: DepotJson) -> None:
    livret = nouveau_livret(depot)
    depot.enregistrer_compte(livret)
    trouve = depot.trouver_compte_par_iban(IBAN_TEST)
    assert trouve is not None
    assert trouve.id == livret.id
    assert depot.trouver_compte_par_iban("FR76-KPBK-0000-0000-0000-0000-000") is None


def test_comptes_d_un_client(depot: DepotJson) -> None:
    depot.enregistrer_compte(nouveau_livret(depot, proprietaire_id=1))
    assert len(depot.lister_comptes_du_client(1)) == 1
    assert depot.lister_comptes_du_client(2) == []


def test_type_de_compte_inconnu_dans_le_fichier(fichier_donnees: Path) -> None:
    fichier_donnees.parent.mkdir(parents=True)
    fichier_donnees.write_text(
        '{"comptes": [{"id": 1, "type": "INCONNU", "proprietaire_id": 1, "iban": "x",'
        ' "solde": "0", "statut": "ACTIF", "date_creation": "2026-01-01T00:00:00"}]}',
        encoding="utf-8",
    )
    with pytest.raises(PersistanceError):
        DepotJson(fichier_donnees).lister_comptes()


def test_fichier_d_une_ancienne_version_sans_comptes(fichier_donnees: Path) -> None:
    """Un fichier d'une version précédente (sans "comptes") doit se relire sans erreur."""
    fichier_donnees.parent.mkdir(parents=True)
    fichier_donnees.write_text(
        '{"compteurs": {"utilisateurs": 0}, "utilisateurs": []}', encoding="utf-8"
    )
    depot = DepotJson(fichier_donnees)
    assert depot.lister_comptes() == []
    assert depot.nouvel_id_compte() == 1


# --- Transactions et enregistrement atomique -----------------------------------------


def nouveau_depot_transaction(depot: DepotJson, id_compte: int) -> Transaction:
    """Transaction de dépôt de 150 € sur le compte donné."""
    return Transaction(
        id=depot.nouvel_id_transaction(),
        compte_destinataire_id=id_compte,
        type=TypeTransaction.DEPOT,
        montant=Decimal("150.00"),
        libelle="Premier dépôt",
        date=datetime(2026, 12, 10, 14, 0),
    )


def test_operation_relue_a_l_identique(depot: DepotJson, fichier_donnees: Path) -> None:
    livret = nouveau_livret(depot)
    transaction = nouveau_depot_transaction(depot, livret.id)
    depot.enregistrer_operation([livret], [transaction])

    relu = DepotJson(fichier_donnees)

    assert relu.lister_transactions() == [transaction]  # dataclass : comparaison champ par champ
    compte = relu.trouver_compte(livret.id)
    assert compte is not None
    assert compte.solde == Decimal("150.00")


def test_rg11_enregistrement_tout_ou_rien(
    depot: DepotJson, fichier_donnees: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Si l'écriture du fichier échoue, ni le compte ni la transaction ne sont gardés."""
    livret = nouveau_livret(depot)
    transaction = nouveau_depot_transaction(depot, livret.id)

    def disque_plein() -> None:
        raise OSError("disque plein")

    # monkeypatch remplace temporairement une méthode, le temps du test
    monkeypatch.setattr(depot, "_sauvegarder", disque_plein)

    with pytest.raises(PersistanceError):
        depot.enregistrer_operation([livret], [transaction])

    assert depot.lister_comptes() == []
    assert depot.lister_transactions() == []
    assert not fichier_donnees.exists()


# --- Robustesse : fichier abîmé, illisible ou impossible à écrire ------------------


@pytest.mark.parametrize(
    "contenu",
    [
        "[1, 2, 3]",  # une liste au lieu d'un objet
        '{"compteurs": [1, 2]}',  # compteurs n'est pas un objet
        '{"comptes": "aucun"}',  # une collection n'est pas une liste
    ],
)
def test_fichier_de_mauvaise_forme(fichier_donnees: Path, contenu: str) -> None:
    fichier_donnees.parent.mkdir(parents=True)
    fichier_donnees.write_text(contenu, encoding="utf-8")
    with pytest.raises(PersistanceError):
        DepotJson(fichier_donnees)


def test_fichier_illisible(fichier_donnees: Path) -> None:
    """Un dossier à la place du fichier : la lecture échoue avec une erreur système."""
    fichier_donnees.mkdir(parents=True)
    with pytest.raises(PersistanceError, match="Impossible de lire"):
        DepotJson(fichier_donnees)


def test_transaction_mal_enregistree(fichier_donnees: Path) -> None:
    fichier_donnees.parent.mkdir(parents=True)
    fichier_donnees.write_text('{"transactions": [{"id": 1}]}', encoding="utf-8")
    with pytest.raises(PersistanceError):
        DepotJson(fichier_donnees).lister_transactions()


def test_ecriture_impossible_ne_change_rien(
    depot: DepotJson, client: User, fichier_donnees: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Fichier verrouillé (OneDrive, antivirus...) : erreur claire, mémoire inchangée."""

    def fichier_verrouille() -> None:
        raise PermissionError("fichier utilisé par un autre programme")

    monkeypatch.setattr(depot, "_sauvegarder", fichier_verrouille)

    with pytest.raises(PersistanceError, match="Enregistrement impossible"):
        depot.enregistrer_utilisateur(client)
    assert depot.lister_utilisateurs() == []
    assert not fichier_donnees.exists()
