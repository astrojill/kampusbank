"""Tests des données de démonstration (section 8.1 : minimums exigés)."""

from pathlib import Path

import pytest

from kampusbank.demo import CLIENTS_DEMO, MOT_DE_PASSE_DEMO, main
from kampusbank.domaine.compte import StatutCompte
from kampusbank.domaine.transaction import TypeTransaction
from kampusbank.persistance.depot_json import DepotJson
from kampusbank.service.hachage import HacheurMotDePasse

RACINE_PROJET = Path(__file__).resolve().parent.parent


@pytest.fixture
def config_demo(tmp_path: Path) -> Path:
    """Copie du vrai kampusbank.toml dans un dossier temporaire (bcrypt rapide)."""
    contenu = (RACINE_PROJET / "kampusbank.toml").read_text(encoding="utf-8")
    chemin = tmp_path / "kampusbank.toml"
    chemin.write_text(contenu.replace("cout_bcrypt = 12", "cout_bcrypt = 4"), encoding="utf-8")
    return chemin


@pytest.fixture
def depot_demo(config_demo: Path) -> DepotJson:
    """Dépôt rempli par le script de démonstration."""
    main(["--config", str(config_demo)])
    return DepotJson(config_demo.parent / "donnees" / "kampusbank.json")


def test_minimums_du_cahier_des_charges(depot_demo: DepotJson) -> None:
    """Au moins 1 administrateur, 5 clients, 10 comptes et 30 transactions."""
    utilisateurs = depot_demo.lister_utilisateurs()
    assert sum(1 for u in utilisateurs if u.admin) >= 1
    assert sum(1 for u in utilisateurs if not u.admin) >= 5
    assert len(depot_demo.lister_comptes()) >= 10
    assert len(depot_demo.lister_transactions()) >= 30


def test_tous_les_types_de_compte_et_de_transaction_sont_presents(depot_demo: DepotJson) -> None:
    assert {c.type for c in depot_demo.lister_comptes()} == {"COURANT", "LIVRET_A", "PEL"}
    assert {t.type for t in depot_demo.lister_transactions()} == set(TypeTransaction)


def test_un_compte_bloque(depot_demo: DepotJson) -> None:
    statuts = [c.statut for c in depot_demo.lister_comptes()]
    assert statuts.count(StatutCompte.BLOQUE) == 1


def test_les_clients_ont_le_mot_de_passe_de_demo(depot_demo: DepotJson) -> None:
    hacheur = HacheurMotDePasse(cout=4)
    for client in CLIENTS_DEMO:
        utilisateur = depot_demo.trouver_utilisateur_par_email(client.email)
        assert utilisateur is not None
        assert hacheur.verifier(MOT_DE_PASSE_DEMO, utilisateur.mot_de_passe_hash)


def test_refuse_d_ecraser_des_donnees_existantes(config_demo: Path) -> None:
    main(["--config", str(config_demo)])
    with pytest.raises(SystemExit):
        main(["--config", str(config_demo)])


def test_remplacer_les_donnees(config_demo: Path) -> None:
    main(["--config", str(config_demo)])
    main(["--config", str(config_demo), "--remplacer"])
    depot = DepotJson(config_demo.parent / "donnees" / "kampusbank.json")
    assert len(depot.lister_comptes()) == 10  # pas 20 : les anciennes données ont été effacées


def test_configuration_absente(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        main(["--config", str(tmp_path / "absent.toml")])
