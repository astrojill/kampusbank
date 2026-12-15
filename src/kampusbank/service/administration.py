"""Service d'administration : gestion des clients, recherche et statistiques.

Toutes les méthodes sont réservées aux administrateurs (RG2) : elles commencent
par ``exiger_admin()``.

La gestion des comptes (lister, bloquer, débloquer) est dans ServiceComptes ;
l'historique d'un compte et l'annulation (RG13) sont dans ServiceOperations.
"""

import unicodedata
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from kampusbank.domaine.exceptions import UtilisateurIntrouvableError
from kampusbank.domaine.transaction import TypeTransaction
from kampusbank.domaine.utilisateur import User
from kampusbank.persistance.depot import Depot
from kampusbank.service.controles import modifier_informations
from kampusbank.service.session import Session


@dataclass(frozen=True)
class Statistiques:
    """Chiffres clés de la banque.

    Le cahier des charges demande la « somme totale des dépôts ». L'expression
    peut se comprendre de deux façons, on donne donc les deux :
    - ``total_operations_depot`` : somme de toutes les opérations de type DEPOT ;
    - ``total_soldes`` : argent détenu par la banque pour ses clients, c'est-à-dire
      la somme des soldes de tous les comptes (le sens bancaire de « dépôts »).
    """

    nombre_clients: int
    nombre_comptes: int
    total_operations_depot: Decimal
    total_soldes: Decimal


class ServiceAdministration:
    """Gestion des clients et statistiques, pour l'administrateur."""

    def __init__(self, depot: Depot, session: Session) -> None:
        self._depot = depot
        self._session = session

    # --- Clients ---------------------------------------------------------------------

    def lister_clients(self) -> list[User]:
        """Tous les clients (les administrateurs ne sont pas des clients)."""
        self._session.exiger_admin()
        return [u for u in self._depot.lister_utilisateurs() if not u.admin]

    def consulter_client(self, id_client: int) -> User:
        """Informations d'un client. Ses comptes : ServiceComptes.lister_comptes_du_client."""
        self._session.exiger_admin()
        return self._trouver_client(id_client)

    def modifier_client(
        self,
        id_client: int,
        nom: str,
        prenom: str,
        email: str,
        telephone: str,
        adresse: str,
        date_naissance: date,
    ) -> User:
        """Modifie les informations d'un client (mêmes contrôles que le profil, EC5)."""
        self._session.exiger_admin()
        client = self._trouver_client(id_client)
        modifier_informations(
            self._depot, client, nom, prenom, email, telephone, adresse, date_naissance
        )
        self._depot.enregistrer_utilisateur(client)
        return client

    def supprimer_client(self, id_client: int) -> None:
        """Supprime un client et ses comptes.

        La confirmation est demandée par l'interface avant l'appel.
        RG6 : comme un compte ne peut être supprimé que si son solde vaut
        0,00 €, TOUS les comptes du client doivent être vides. On vérifie
        tout AVANT de supprimer quoi que ce soit.
        L'historique des transactions est conservé (trace de la banque).
        """
        self._session.exiger_admin()
        client = self._trouver_client(id_client)
        comptes = self._depot.lister_comptes_du_client(client.id)
        for compte in comptes:
            compte.verifier_suppression_possible()  # lève CompteNonVideError

        for compte in comptes:
            self._depot.supprimer_compte(compte.id)
        self._depot.supprimer_utilisateur(client.id)

    def rechercher_clients(
        self, nom: str = "", email: str = "", numero_compte: str = ""
    ) -> list[User]:
        """Recherche des clients. Les critères remplis sont COMBINÉS (tous doivent correspondre).

        - ``nom`` : contenu dans le nom ou le prénom (majuscules et accents ignorés) ;
        - ``email`` : contenu dans l'email ;
        - ``numero_compte`` : contenu dans l'IBAN d'un des comptes du client
          (tirets et espaces ignorés, par exemple "1234 5678").
        Un critère vide est ignoré ; sans aucun critère, tous les clients sont renvoyés.
        """
        self._session.exiger_admin()
        nom_cherche = _normaliser(nom)
        email_cherche = _normaliser(email)
        numero_cherche = _compacter_iban(numero_compte)

        resultat = []
        for client in self.lister_clients():
            if nom_cherche and nom_cherche not in _normaliser(f"{client.prenom} {client.nom}"):
                continue
            if email_cherche and email_cherche not in client.email:
                continue
            if numero_cherche and not any(
                numero_cherche in _compacter_iban(compte.iban)
                for compte in self._depot.lister_comptes_du_client(client.id)
            ):
                continue
            resultat.append(client)
        return resultat

    # --- Statistiques ------------------------------------------------------------------

    def statistiques(self) -> Statistiques:
        """Nombre de clients, nombre de comptes et sommes des dépôts."""
        self._session.exiger_admin()
        comptes = self._depot.lister_comptes()
        depots = [
            t.montant for t in self._depot.lister_transactions() if t.type is TypeTransaction.DEPOT
        ]
        return Statistiques(
            nombre_clients=len(self.lister_clients()),
            nombre_comptes=len(comptes),
            total_operations_depot=sum(depots, Decimal("0.00")),
            total_soldes=sum((compte.solde for compte in comptes), Decimal("0.00")),
        )

    # --- Outils internes -------------------------------------------------------------------

    def _trouver_client(self, id_client: int) -> User:
        """Renvoie le client, ou lève UtilisateurIntrouvableError (un admin n'est pas un client)."""
        utilisateur = self._depot.trouver_utilisateur(id_client)
        if utilisateur is None or utilisateur.admin:
            raise UtilisateurIntrouvableError(f"Aucun client n°{id_client}.")
        return utilisateur


def _normaliser(texte: str) -> str:
    """Met un texte en minuscules, sans accents ni espaces autour ("Hélène " -> "helene")."""
    decompose = unicodedata.normalize("NFD", texte.strip().lower())
    # NFD sépare chaque lettre de son accent ; on garde tout sauf les accents
    return "".join(c for c in decompose if not unicodedata.combining(c))


def _compacter_iban(texte: str) -> str:
    """Retire tirets et espaces et met en majuscules ("fr76-kpbk 12" -> "FR76KPBK12")."""
    return texte.strip().upper().replace("-", "").replace(" ", "")
