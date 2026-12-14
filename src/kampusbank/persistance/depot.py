"""Classe abstraite Depot : le "contrat" de la persistance (EC6).

Les services ne savent pas COMMENT les données sont enregistrées : ils ne
connaissent que cette classe abstraite. Aujourd'hui l'implémentation est
DepotJson ; une implémentation MySQL pourrait s'ajouter (DepotMySQL) sans
changer une seule ligne des services.

Règle importante : les objets renvoyés sont des COPIES. Modifier un User lu
dans le dépôt ne change rien tant qu'on n'appelle pas ``enregistrer_utilisateur``.
Ainsi, si une modification échoue à mi-chemin (donnée invalide), rien n'est
enregistré.

Une opération bancaire modifie plusieurs objets à la fois (deux comptes et
deux transactions pour un virement). ``enregistrer_operation`` les enregistre
TOUS ENSEMBLE ou AUCUN : c'est ce qui rend un virement atomique (RG11).
"""

from abc import ABC, abstractmethod

from kampusbank.domaine.compte import CompteBancaire
from kampusbank.domaine.transaction import Transaction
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

    # --- Comptes bancaires ------------------------------------------------------

    @abstractmethod
    def lister_comptes(self) -> list[CompteBancaire]:
        """Renvoie tous les comptes, triés par identifiant."""

    @abstractmethod
    def lister_comptes_du_client(self, proprietaire_id: int) -> list[CompteBancaire]:
        """Renvoie les comptes d'un client, triés par identifiant."""

    @abstractmethod
    def trouver_compte(self, id_compte: int) -> CompteBancaire | None:
        """Renvoie le compte ayant cet identifiant, ou None."""

    @abstractmethod
    def trouver_compte_par_iban(self, iban: str) -> CompteBancaire | None:
        """Renvoie le compte ayant cet IBAN, ou None."""

    @abstractmethod
    def nouvel_id_compte(self) -> int:
        """Réserve et renvoie un identifiant de compte jamais utilisé."""

    @abstractmethod
    def enregistrer_compte(self, compte: CompteBancaire) -> None:
        """Ajoute le compte, ou le met à jour s'il existe déjà (même id)."""

    @abstractmethod
    def supprimer_compte(self, id_compte: int) -> None:
        """Supprime le compte ayant cet identifiant (s'il existe)."""

    # --- Transactions -------------------------------------------------------------

    @abstractmethod
    def lister_transactions(self) -> list[Transaction]:
        """Renvoie toutes les transactions, triées par identifiant (ordre chronologique)."""

    @abstractmethod
    def nouvel_id_transaction(self) -> int:
        """Réserve et renvoie un identifiant de transaction jamais utilisé."""

    @abstractmethod
    def enregistrer_operation(
        self, comptes: list[CompteBancaire], transactions: list[Transaction]
    ) -> None:
        """Enregistre d'un seul coup des comptes modifiés et de nouvelles transactions.

        Tout est enregistré, ou rien du tout (RG11).
        """
