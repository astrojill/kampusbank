"""Implémentation JSON du dépôt (EC6).

Toutes les données tiennent dans un seul fichier JSON :

    {
      "compteurs": {"utilisateurs": 3},
      "utilisateurs": [ {"id": 1, "nom": "...", ...}, ... ]
    }

Fonctionnement :
- au démarrage, le fichier est lu une fois et gardé en mémoire (dictionnaires) ;
- à chaque modification, tout le fichier est réécrit ;
- les objets métier (User...) sont reconstruits à chaque lecture : on renvoie
  donc toujours des copies (voir la classe Depot).

C'est le SEUL endroit du projet qui importe le module json (EC1).
"""

import json
from datetime import date, datetime
from pathlib import Path
from typing import Any

from kampusbank.domaine.exceptions import KampusBankError, PersistanceError
from kampusbank.domaine.utilisateur import User
from kampusbank.persistance.depot import Depot

# Listes d'objets enregistrées dans le fichier (d'autres s'ajouteront aux étapes suivantes)
COLLECTIONS = ("utilisateurs",)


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
            if not isinstance(donnees, dict):
                raise PersistanceError(f"Le fichier de données {self._fichier} est abîmé.")
        else:
            donnees = {}

        # Complète les parties manquantes (fichier neuf, ou créé par une version
        # précédente du programme qui n'avait pas encore toutes les collections).
        donnees.setdefault("compteurs", {})
        for collection in COLLECTIONS:
            donnees.setdefault(collection, [])
            donnees["compteurs"].setdefault(collection, 0)
        return donnees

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
        liste: list[dict[str, Any]] = self._donnees["utilisateurs"]
        nouvelles_donnees = _utilisateur_vers_dict(utilisateur)
        for position, donnees in enumerate(liste):
            if donnees["id"] == utilisateur.id:
                liste[position] = nouvelles_donnees
                break
        else:  # la boucle s'est terminée sans "break" : c'est un nouvel utilisateur
            liste.append(nouvelles_donnees)
        self._sauvegarder()

    def supprimer_utilisateur(self, id_utilisateur: int) -> None:
        """Supprime l'utilisateur ayant cet identifiant (s'il existe)."""
        self._donnees["utilisateurs"] = [
            d for d in self._donnees["utilisateurs"] if d["id"] != id_utilisateur
        ]
        self._sauvegarder()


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
