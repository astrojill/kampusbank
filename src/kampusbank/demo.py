"""Données de démonstration (livrable de la section 8.1 du cahier des charges).

Lancement, depuis le dossier du projet :

    python -m kampusbank.demo               # si aucune donnée n'existe encore
    python -m kampusbank.demo --remplacer   # efface les données et recommence

Toutes les données sont créées EN PASSANT PAR LES SERVICES, comme le ferait
un vrai utilisateur : les règles de gestion s'appliquent (mots de passe hachés,
IBAN uniques, montants vérifiés...). Une fausse horloge étale les opérations
sur trois mois pour que l'historique et ses filtres soient intéressants.

Contenu : l'administrateur initial, 5 clients, 10 comptes, plus de 70
transactions (dont une annulation) et un compte bloqué.
"""

import argparse
import sys
from dataclasses import dataclass
from datetime import date, datetime

from kampusbank.assemblage import Application, construire_application
from kampusbank.config.configuration import NOM_FICHIER_PAR_DEFAUT, charger_configuration
from kampusbank.domaine.compte import CompteBancaire
from kampusbank.domaine.exceptions import KampusBankError

MOT_DE_PASSE_DEMO = "Demo2026"
DEBUT_DEMO = datetime(2026, 9, 1, 8, 0)
MOIS_DEMO = (9, 10, 11)  # septembre, octobre, novembre 2026


@dataclass(frozen=True)
class ClientDemo:
    """Un client de démonstration et ce qu'il fait chaque mois."""

    nom: str
    prenom: str
    email: str
    telephone: str
    adresse: str
    date_naissance: date
    types_de_compte: tuple[str, ...]
    salaire: str
    epargne: tuple[tuple[str, str], ...]  # (type de compte, montant) virés chaque mois
    retrait: str


CLIENTS_DEMO = (
    ClientDemo(
        "Martin", "Alice", "alice.martin@example.com", "0612345678",
        "10 rue des Lilas, 75011 Paris", date(2000, 5, 17),
        ("COURANT", "LIVRET_A", "PEL"), "1450.00", (("LIVRET_A", "200"), ("PEL", "100")), "60",
    ),
    ClientDemo(
        "Durand", "Bob", "bob.durand@example.com", "0698765432",
        "3 place Bellecour, 69002 Lyon", date(1998, 3, 2),
        ("COURANT", "LIVRET_A"), "1800.00", (("LIVRET_A", "250"),), "80",
    ),
    ClientDemo(
        "Bernard", "Chloé", "chloe.bernard@example.com", "0611223344",
        "22 quai des Chartrons, 33000 Bordeaux", date(2001, 11, 30),
        ("COURANT", "PEL"), "1250.00", (("PEL", "150"),), "40",
    ),
    ClientDemo(
        "Petit", "David", "david.petit@example.com", "0755667788",
        "5 rue Nationale, 59000 Lille", date(1999, 7, 8),
        ("COURANT", "LIVRET_A"), "1600.00", (("LIVRET_A", "300"),), "100",
    ),
    ClientDemo(
        "Leroy", "Emma", "emma.leroy@example.com", "0644556677",
        "14 cours Mirabeau, 13100 Aix-en-Provence", date(2002, 2, 14),
        ("COURANT",), "1350.00", (), "50",
    ),
)  # fmt: skip

# Virements entre clients, chaque mois : (émetteur, bénéficiaire, montant, libellé)
VIREMENTS_ENTRE_CLIENTS = (
    ("bob.durand@example.com", "alice.martin@example.com", "25.50", "Remboursement restaurant"),
    ("emma.leroy@example.com", "chloe.bernard@example.com", "300.00", "Part du loyer"),
)


class HorlogeDemo:
    """Fausse horloge : on règle à la main la date des opérations."""

    def __init__(self, depart: datetime) -> None:
        self.maintenant = depart

    def __call__(self) -> datetime:
        """Renvoie la date et l'heure réglées."""
        return self.maintenant

    def regler(self, mois: int, jour: int, heure: int, minute: int = 0) -> None:
        """Règle l'horloge à une date de l'année 2026."""
        self.maintenant = datetime(2026, mois, jour, heure, minute)


@dataclass(frozen=True)
class ResumeDemo:
    """Ce qui a été créé (affiché à la fin du script)."""

    nombre_clients: int
    nombre_comptes: int
    nombre_transactions: int


def creer_donnees_demo(application: Application, horloge: HorlogeDemo) -> ResumeDemo:
    """Crée les clients, comptes et opérations de démonstration."""
    auth = application.authentification
    operations = application.operations
    config_admin = application.configuration.admin_initial

    # 1. Inscription des 5 clients (le 1er septembre)
    horloge.regler(9, 1, 8)
    for client in CLIENTS_DEMO:
        auth.inscrire(
            client.nom,
            client.prenom,
            client.email,
            client.telephone,
            client.adresse,
            client.date_naissance,
            MOT_DE_PASSE_DEMO,
        )

    # 2. Ouverture des comptes : comptes[email][type] -> compte
    comptes: dict[str, dict[str, CompteBancaire]] = {}
    for client in CLIENTS_DEMO:
        auth.connecter(client.email, MOT_DE_PASSE_DEMO)
        comptes[client.email] = {
            code: application.comptes.ouvrir_compte(code) for code in client.types_de_compte
        }

    # 3. Trois mois d'opérations
    for mois in MOIS_DEMO:
        for client in CLIENTS_DEMO:
            auth.connecter(client.email, MOT_DE_PASSE_DEMO)
            courant = comptes[client.email]["COURANT"]

            horloge.regler(mois, 1, 9)
            operations.deposer(courant.id, client.salaire, "Salaire")

            horloge.regler(mois, 3, 18)
            for code, montant in client.epargne:
                operations.virer_entre_mes_comptes(
                    courant.id, comptes[client.email][code].id, montant, "Épargne du mois"
                )

            horloge.regler(mois, 10, 12, 30)
            operations.retirer(courant.id, client.retrait, "Retrait distributeur")

            horloge.regler(mois, 15, 20)
            for emetteur, beneficiaire, montant, libelle in VIREMENTS_ENTRE_CLIENTS:
                if emetteur == client.email:
                    operations.virer_vers_iban(
                        courant.id, comptes[beneficiaire]["COURANT"].iban, montant, libelle
                    )

    # 4. Une erreur de saisie corrigée par l'administrateur (RG13)
    courant_emma = comptes["emma.leroy@example.com"]["COURANT"]
    auth.connecter("emma.leroy@example.com", MOT_DE_PASSE_DEMO)
    horloge.regler(12, 2, 10)
    operations.deposer(courant_emma.id, "450.00", "Dépôt saisi deux fois (erreur)")

    auth.connecter(config_admin.email, config_admin.mot_de_passe)
    horloge.regler(12, 2, 11)
    operations.annuler_derniere_operation(courant_emma.id)

    # 5. Un compte bloqué par l'administrateur (RG7)
    application.comptes.bloquer_compte(comptes["david.petit@example.com"]["LIVRET_A"].id)

    statistiques = application.administration.statistiques()
    nombre_transactions = len(
        {
            transaction.id
            for compte in application.comptes.lister_tous_les_comptes()
            for transaction in operations.historique_d_un_compte(compte.id)
        }
    )
    auth.deconnecter()
    return ResumeDemo(statistiques.nombre_clients, statistiques.nombre_comptes, nombre_transactions)


def main(arguments: list[str] | None = None) -> None:
    """Point d'entrée de ``python -m kampusbank.demo``."""
    lecteur = argparse.ArgumentParser(description="Crée les données de démonstration.")
    lecteur.add_argument(
        "--config", default=NOM_FICHIER_PAR_DEFAUT, help="fichier de configuration à utiliser"
    )
    lecteur.add_argument(
        "--remplacer",
        action="store_true",
        help="efface les données existantes avant de créer celles de démonstration",
    )
    options = lecteur.parse_args(arguments)

    try:
        configuration = charger_configuration(options.config)
    except KampusBankError as erreur:
        print(f"Erreur : {erreur}", file=sys.stderr)
        sys.exit(1)

    fichier = configuration.persistance.fichier_donnees
    if fichier.exists():
        if not options.remplacer:
            print(
                f"Des données existent déjà ({fichier}).\n"
                "Relancez avec --remplacer pour les effacer et créer les données de "
                "démonstration.",
                file=sys.stderr,
            )
            sys.exit(1)
        fichier.unlink()

    print("Création des données de démonstration...")
    horloge = HorlogeDemo(DEBUT_DEMO)
    resume = creer_donnees_demo(construire_application(configuration, horloge), horloge)

    print(f"Terminé : {fichier}")
    print(
        f"  1 administrateur, {resume.nombre_clients} clients, "
        f"{resume.nombre_comptes} comptes, {resume.nombre_transactions} transactions."
    )
    print(
        f"  Administrateur : {configuration.admin_initial.email} / "
        f"{configuration.admin_initial.mot_de_passe}"
    )
    print(f"  Clients (mot de passe {MOT_DE_PASSE_DEMO}) :")
    for client in CLIENTS_DEMO:
        print(f"    {client.prenom} {client.nom} : {client.email}")


if __name__ == "__main__":
    main()
