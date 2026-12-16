"""Implémentation JSON du dépôt (EC6).

Toutes les données tiennent dans un seul fichier JSON :

    {
      "compteurs": {"utilisateurs": 3, "comptes": 5, "transactions": 12},
      "utilisateurs": [ {"id": 1, "nom": "...", ...}, ... ],
      "comptes": [ {"id": 1, "type": "LIVRET_A", "solde": "150.00", ...}, ... ],
      "transactions": [ {"id": 1, "type": "DEPOT", "montant": "150.00", ...}, ... ]
    }

Fonctionnement :
- au démarrage, le fichier est lu une fois et gardé en mémoire (dictionnaires) ;
- à chaque modification, tout le fichier est réécrit, en "tout ou rien"
  (voir ``_ecrire``) ;
- les objets métier (User...) sont reconstruits à chaque lecture : on renvoie
  donc toujours des copies (voir la classe Depot).

C'est le SEUL endroit du projet qui importe le module json (EC1).
"""

import copy
import json
from collections.abc import Callable
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from kampusbank.domaine.compte import CompteBancaire, StatutCompte
from kampusbank.domaine.exceptions import KampusBankError, PersistanceError
from kampusbank.domaine.transaction import Transaction, TypeTransaction
from kampusbank.domaine.utilisateur import User
from kampusbank.persistance.depot import Depot

# Listes d'objets enregistrées dans le fichier
COLLECTIONS = ("utilisateurs", "comptes", "transactions")


class DepotJson(Depot):
    """Dépôt qui enregistre les données dans un fichier JSON."""

    def __init__(self, fichier: Path) -> None:
        self._fichier = fichier
        self._donnees = self._charger()

    # --- Lecture et écriture du fichier ---------------------------------------

    def _charger(self) -> dict[str, Any]:
        """Lit le fichier JSON, ou prépare des données vides s'il n'existe pas encore."""
        if self._fichier.exists():
            try:
                with self._fichier.open(encoding="utf-8") as fichier:
                    donnees = json.load(fichier)
            except (json.JSONDecodeError, UnicodeDecodeError) as erreur:
                raise PersistanceError(
                    f"Le fichier de données {self._fichier} est abîmé : {erreur}"
                ) from None
            except OSError as erreur:  # fichier illisible (droits, verrou...)
                raise PersistanceError(
                    f"Impossible de lire le fichier de données {self._fichier} : {erreur}"
                ) from None
        else:
            donnees = {}

        # Complète les parties manquantes (fichier neuf, ou créé par une version
        # précédente du programme qui n'avait pas encore toutes les collections),
        # et vérifie que chaque partie a la bonne forme.
        abime = PersistanceError(f"Le fichier de données {self._fichier} est abîmé.")
        if not isinstance(donnees, dict):
            raise abime
        donnees.setdefault("compteurs", {})
        if not isinstance(donnees["compteurs"], dict):
            raise abime
        for collection in COLLECTIONS:
            donnees.setdefault(collection, [])
            if not isinstance(donnees[collection], list):
                raise abime
            donnees["compteurs"].setdefault(collection, 0)
        return donnees

    def _ecrire(self, modifier: Callable[[], None]) -> None:
        """Applique une modification aux données, puis réécrit le fichier : tout ou rien.

        On garde une copie des données avant de les modifier. Si l'écriture du
        fichier échoue (disque plein, fichier verrouillé...), on remet la copie
        en place et on lève une PersistanceError : les données en mémoire
        restent identiques à celles du fichier.
        """
        avant = copy.deepcopy(self._donnees)
        try:
            modifier()
            self._sauvegarder()
        except OSError as erreur:
            self._donnees = avant
            raise PersistanceError(f"Enregistrement impossible : {erreur}") from None

    def _sauvegarder(self) -> None:
        """Réécrit tout le fichier JSON.

        On écrit d'abord dans un fichier temporaire, puis on le renomme : si le
        programme s'arrête en pleine écriture, l'ancien fichier reste intact.
        """
        self._fichier.parent.mkdir(parents=True, exist_ok=True)
        temporaire = self._fichier.with_name(self._fichier.name + ".tmp")
        with temporaire.open("w", encoding="utf-8") as fichier:
            json.dump(self._donnees, fichier, ensure_ascii=False, indent=2)
        temporaire.replace(self._fichier)

    def _nouvel_id(self, collection: str) -> int:
        """Augmente le compteur de la collection et renvoie la nouvelle valeur.

        Grâce au compteur, un identifiant n'est jamais réutilisé, même après
        une suppression.
        """
        compteurs: dict[str, int] = self._donnees["compteurs"]
        compteurs[collection] += 1
        return compteurs[collection]

    # --- Utilisateurs ---------------------------------------------------------

    def lister_utilisateurs(self) -> list[User]:
        """Renvoie tous les utilisateurs, triés par identifiant."""
        utilisateurs = [_dict_vers_utilisateur(d) for d in self._donnees["utilisateurs"]]
        return sorted(utilisateurs, key=lambda utilisateur: utilisateur.id)

    def trouver_utilisateur(self, id_utilisateur: int) -> User | None:
        """Renvoie l'utilisateur ayant cet identifiant, ou None."""
        for donnees in self._donnees["utilisateurs"]:
            if donnees["id"] == id_utilisateur:
                return _dict_vers_utilisateur(donnees)
        return None

    def trouver_utilisateur_par_email(self, email: str) -> User | None:
        """Renvoie l'utilisateur ayant cet email (sans tenir compte des majuscules), ou None."""
        email_cherche = email.strip().lower()
        for donnees in self._donnees["utilisateurs"]:
            if donnees["email"] == email_cherche:
                return _dict_vers_utilisateur(donnees)
        return None

    def nouvel_id_utilisateur(self) -> int:
        """Réserve et renvoie un identifiant jamais utilisé."""
        return self._nouvel_id("utilisateurs")

    def enregistrer_utilisateur(self, utilisateur: User) -> None:
        """Ajoute l'utilisateur, ou le met à jour s'il existe déjà (même id)."""
        donnees = _utilisateur_vers_dict(utilisateur)
        self._ecrire(lambda: self._ajouter_ou_remplacer("utilisateurs", donnees))

    def supprimer_utilisateur(self, id_utilisateur: int) -> None:
        """Supprime l'utilisateur ayant cet identifiant (s'il existe)."""
        self._ecrire(lambda: self._retirer("utilisateurs", id_utilisateur))

    # --- Comptes bancaires ------------------------------------------------------

    def lister_comptes(self) -> list[CompteBancaire]:
        """Renvoie tous les comptes, triés par identifiant."""
        comptes = [_dict_vers_compte(d) for d in self._donnees["comptes"]]
        return sorted(comptes, key=lambda compte: compte.id)

    def lister_comptes_du_client(self, proprietaire_id: int) -> list[CompteBancaire]:
        """Renvoie les comptes d'un client, triés par identifiant."""
        return [c for c in self.lister_comptes() if c.proprietaire_id == proprietaire_id]

    def trouver_compte(self, id_compte: int) -> CompteBancaire | None:
        """Renvoie le compte ayant cet identifiant, ou None."""
        for donnees in self._donnees["comptes"]:
            if donnees["id"] == id_compte:
                return _dict_vers_compte(donnees)
        return None

    def trouver_compte_par_iban(self, iban: str) -> CompteBancaire | None:
        """Renvoie le compte ayant cet IBAN, ou None."""
        for donnees in self._donnees["comptes"]:
            if donnees["iban"] == iban:
                return _dict_vers_compte(donnees)
        return None

    def nouvel_id_compte(self) -> int:
        """Réserve et renvoie un identifiant de compte jamais utilisé."""
        return self._nouvel_id("comptes")

    def enregistrer_compte(self, compte: CompteBancaire) -> None:
        """Ajoute le compte, ou le met à jour s'il existe déjà (même id)."""
        donnees = _compte_vers_dict(compte)
        self._ecrire(lambda: self._ajouter_ou_remplacer("comptes", donnees))

    def supprimer_compte(self, id_compte: int) -> None:
        """Supprime le compte ayant cet identifiant (s'il existe)."""
        self._ecrire(lambda: self._retirer("comptes", id_compte))

    # --- Transactions -------------------------------------------------------------

    def lister_transactions(self) -> list[Transaction]:
        """Renvoie toutes les transactions, triées par identifiant (ordre chronologique)."""
        transactions = [_dict_vers_transaction(d) for d in self._donnees["transactions"]]
        return sorted(transactions, key=lambda transaction: transaction.id)

    def nouvel_id_transaction(self) -> int:
        """Réserve et renvoie un identifiant de transaction jamais utilisé."""
        return self._nouvel_id("transactions")

    def enregistrer_operation(
        self, comptes: list[CompteBancaire], transactions: list[Transaction]
    ) -> None:
        """Enregistre d'un seul coup des comptes modifiés et de nouvelles transactions (RG11).

        Tout passe par ``_ecrire`` : une seule écriture du fichier, et en cas
        d'échec, rien n'est gardé, ni en mémoire ni sur le disque.
        """
        donnees_comptes = [_compte_vers_dict(compte) for compte in comptes]
        donnees_transactions = [_transaction_vers_dict(t) for t in transactions]

        def appliquer() -> None:
            for donnees in donnees_comptes:
                self._ajouter_ou_remplacer("comptes", donnees)
            for donnees in donnees_transactions:
                self._ajouter_ou_remplacer("transactions", donnees)

        self._ecrire(appliquer)

    # --- Outils communs à toutes les collections ----------------------------------

    def _ajouter_ou_remplacer(self, collection: str, nouvelles_donnees: dict[str, Any]) -> None:
        """Remplace l'élément de même id dans la collection, ou l'ajoute à la fin."""
        liste: list[dict[str, Any]] = self._donnees[collection]
        for position, donnees in enumerate(liste):
            if donnees["id"] == nouvelles_donnees["id"]:
                liste[position] = nouvelles_donnees
                return
        liste.append(nouvelles_donnees)

    def _retirer(self, collection: str, identifiant: int) -> None:
        """Retire de la collection l'élément ayant cet identifiant."""
        self._donnees[collection] = [d for d in self._donnees[collection] if d["id"] != identifiant]


# --- Conversions objet <-> dictionnaire JSON -----------------------------------
# JSON ne connaît ni les dates ni les Decimal : on les écrit sous forme de texte.


def _utilisateur_vers_dict(utilisateur: User) -> dict[str, Any]:
    """Transforme un User en dictionnaire enregistrable en JSON."""
    bloque = utilisateur.bloque_jusqu_a
    return {
        "id": utilisateur.id,
        "nom": utilisateur.nom,
        "prenom": utilisateur.prenom,
        "email": utilisateur.email,
        "telephone": utilisateur.telephone,
        "adresse": utilisateur.adresse,
        "date_naissance": utilisateur.date_naissance.isoformat(),
        "mot_de_passe_hash": utilisateur.mot_de_passe_hash,
        "admin": utilisateur.admin,
        "echecs_connexion": utilisateur.echecs_connexion,
        "bloque_jusqu_a": bloque.isoformat() if bloque is not None else None,
    }


def _dict_vers_utilisateur(donnees: dict[str, Any]) -> User:
    """Reconstruit un User à partir d'un dictionnaire lu dans le fichier JSON."""
    try:
        bloque = donnees.get("bloque_jusqu_a")
        return User(
            id=donnees["id"],
            nom=donnees["nom"],
            prenom=donnees["prenom"],
            email=donnees["email"],
            telephone=donnees["telephone"],
            adresse=donnees["adresse"],
            date_naissance=date.fromisoformat(donnees["date_naissance"]),
            mot_de_passe_hash=donnees["mot_de_passe_hash"],
            admin=donnees.get("admin", False),
            echecs_connexion=donnees.get("echecs_connexion", 0),
            bloque_jusqu_a=datetime.fromisoformat(bloque) if bloque is not None else None,
        )
    except (KeyError, ValueError, TypeError, KampusBankError) as erreur:
        raise PersistanceError(f"Utilisateur mal enregistré dans le fichier : {erreur}") from None


def _compte_vers_dict(compte: CompteBancaire) -> dict[str, Any]:
    """Transforme un compte en dictionnaire enregistrable en JSON.

    Le solde est écrit sous forme de texte ("150.00") : un nombre JSON serait
    relu comme un float, et on perdrait la précision du Decimal.
    """
    return {
        "id": compte.id,
        "proprietaire_id": compte.proprietaire_id,
        "iban": compte.iban,
        "type": compte.type,
        "solde": str(compte.solde),
        "statut": compte.statut.value,
        "date_creation": compte.date_creation.isoformat(),
    }


def _dict_vers_compte(donnees: dict[str, Any]) -> CompteBancaire:
    """Reconstruit un compte à partir d'un dictionnaire lu dans le fichier JSON.

    Le champ "type" indique quelle sous-classe créer (CompteCourant, LivretA...).
    On la retrouve dans le registre des types : pas de if/elif sur le type (EC2).
    """
    try:
        classe = CompteBancaire.classe_du_type(donnees["type"])
        return classe(
            id=donnees["id"],
            proprietaire_id=donnees["proprietaire_id"],
            iban=donnees["iban"],
            date_creation=datetime.fromisoformat(donnees["date_creation"]),
            solde=Decimal(donnees["solde"]),
            statut=StatutCompte(donnees["statut"]),
        )
    except (KeyError, ValueError, TypeError, InvalidOperation, KampusBankError) as erreur:
        raise PersistanceError(f"Compte mal enregistré dans le fichier : {erreur}") from None


def _transaction_vers_dict(transaction: Transaction) -> dict[str, Any]:
    """Transforme une transaction en dictionnaire enregistrable en JSON."""
    return {
        "id": transaction.id,
        "compte_source_id": transaction.compte_source_id,
        "compte_destinataire_id": transaction.compte_destinataire_id,
        "type": transaction.type.value,
        "montant": str(transaction.montant),
        "libelle": transaction.libelle,
        "date": transaction.date.isoformat(),
    }


def _dict_vers_transaction(donnees: dict[str, Any]) -> Transaction:
    """Reconstruit une transaction à partir d'un dictionnaire lu dans le fichier JSON."""
    try:
        return Transaction(
            id=donnees["id"],
            compte_source_id=donnees["compte_source_id"],
            compte_destinataire_id=donnees["compte_destinataire_id"],
            type=TypeTransaction(donnees["type"]),
            montant=Decimal(donnees["montant"]),
            libelle=donnees.get("libelle", ""),
            date=datetime.fromisoformat(donnees["date"]),
        )
    except (KeyError, ValueError, TypeError, InvalidOperation, KampusBankError) as erreur:
        raise PersistanceError(f"Transaction mal enregistrée dans le fichier : {erreur}") from None
