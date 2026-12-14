"""Classe abstraite Depot : le "contrat" de la persistance (EC6).

Les services ne savent pas COMMENT les données sont enregistrées : ils ne
connaissent que cette classe abstraite. Aujourd'hui l'implémentation est
DepotJson ; une implémentation MySQL pourrait s'ajouter (DepotMySQL) sans
changer une seule ligne des services.

Règle importante : les objets renvoyés sont des COPIES. Modifier un User lu
dans le dépôt ne change rien tant qu'on n'appelle pas ``enregistrer_utilisateur``.
Ainsi, si une modification échoue à mi-chemin (donnée invalide), rien n'est
enregistré.

Les méthodes pour les comptes et les transactions seront ajoutées aux étapes 3
et 4.
"""

from abc import ABC, abstractmethod

from kampusbank.domaine.utilisateur import User


class Depot(ABC):
    """Contrat commun à toutes les façons d'enregistrer les données."""

    # --- Utilisateurs ---------------------------------------------------------

    @abstractmethod
    def lister_utilisateurs(self) -> list[User]:
        """Renvoie tous les utilisateurs, triés par identifiant."""

    @abstractmethod
    def trouver_utilisateur(self, id_utilisateur: int) -> User | None:
        """Renvoie l'utilisateur ayant cet identifiant, ou None."""

    @abstractmethod
    def trouver_utilisateur_par_email(self, email: str) -> User | None:
        """Renvoie l'utilisateur ayant cet email (sans tenir compte des majuscules), ou None."""

    @abstractmethod
    def nouvel_id_utilisateur(self) -> int:
        """Réserve et renvoie un identifiant jamais utilisé."""

    @abstractmethod
    def enregistrer_utilisateur(self, utilisateur: User) -> None:
        """Ajoute l'utilisateur, ou le met à jour s'il existe déjà (même id)."""

    @abstractmethod
    def supprimer_utilisateur(self, id_utilisateur: int) -> None:
        """Supprime l'utilisateur ayant cet identifiant (s'il existe)."""
