"""Service des comptes bancaires : ouverture, consultation, suppression, blocage."""

import random
from dataclasses import dataclass
from datetime import datetime

from kampusbank.domaine.compte import CompteBancaire
from kampusbank.domaine.exceptions import CompteIntrouvableError, KampusBankError
from kampusbank.domaine.iban import generer_iban
from kampusbank.persistance.depot import Depot
from kampusbank.service.horloge import Horloge
from kampusbank.service.session import Session

# Nombre d'essais pour trouver un IBAN libre. Avec 10^19 IBAN possibles, le
# premier essai réussit en pratique toujours : la boucle est une sécurité.
ESSAIS_MAX_IBAN = 100


@dataclass(frozen=True)
class TypeCompte:
    """Un type de compte proposé à l'ouverture (pour la liste déroulante de l'interface)."""

    code: str
    libelle: str


class ServiceComptes:
    """Gestion des comptes bancaires.

    - Côté client (RG2 : utilisateur connecté) : ouvrir, lister, consulter et
      supprimer SES comptes. Un client ne voit jamais les comptes des autres.
    - Côté administrateur (RG2 : administrateur) : lister tous les comptes,
      voir ceux d'un client, bloquer et débloquer.

    Le générateur aléatoire (pour l'IBAN) et l'horloge (pour la date de
    création) sont injectés : les tests peuvent les rendre prévisibles.
    """

    def __init__(
        self,
        depot: Depot,
        session: Session,
        aleatoire: random.Random | None = None,
        horloge: Horloge = datetime.now,
    ) -> None:
        self._depot = depot
        self._session = session
        self._aleatoire = aleatoire if aleatoire is not None else random.Random()
        self._horloge = horloge

    # --- Côté client ---------------------------------------------------------------

    @staticmethod
    def types_disponibles() -> list[TypeCompte]:
        """Types de compte que l'on peut ouvrir (lus dans le registre, EC2)."""
        return [
            TypeCompte(code=classe.TYPE, libelle=classe.LIBELLE)
            for classe in CompteBancaire.types_disponibles()
        ]

    def ouvrir_compte(self, code_type: str) -> CompteBancaire:
        """Ouvre un nouveau compte du type demandé pour l'utilisateur connecté.

        RG4 : l'IBAN est généré automatiquement et unique.
        RG5 : un client peut avoir plusieurs comptes.
        Le solde vaut 0,00 € et le statut ACTIF (valeurs par défaut du compte).
        """
        client = self._session.exiger_connexion()
        classe = CompteBancaire.classe_du_type(code_type)  # EC2 : pas de if/elif
        compte = classe(
            id=self._depot.nouvel_id_compte(),
            proprietaire_id=client.id,
            iban=self._nouvel_iban_unique(),
            date_creation=self._horloge(),
        )
        self._depot.enregistrer_compte(compte)
        return compte

    def lister_mes_comptes(self) -> list[CompteBancaire]:
        """Comptes de l'utilisateur connecté."""
        client = self._session.exiger_connexion()
        return self._depot.lister_comptes_du_client(client.id)

    def consulter_compte(self, id_compte: int) -> CompteBancaire:
        """Détail d'un compte de l'utilisateur connecté (solde, type, IBAN, date)."""
        return self.compte_du_client_connecte(id_compte)

    def supprimer_compte(self, id_compte: int) -> None:
        """Supprime un compte de l'utilisateur connecté.

        RG6 : uniquement si son solde vaut exactement 0,00 €.
        """
        compte = self.compte_du_client_connecte(id_compte)
        compte.verifier_suppression_possible()
        self._depot.supprimer_compte(compte.id)

    def compte_du_client_connecte(self, id_compte: int) -> CompteBancaire:
        """Renvoie un compte s'il appartient à l'utilisateur connecté.

        Si le compte appartient à quelqu'un d'autre, on répond "introuvable"
        plutôt que "interdit" : on ne révèle pas qu'il existe.
        Utilisé aussi par le service des opérations (étape 4).
        """
        client = self._session.exiger_connexion()
        compte = self._depot.trouver_compte(id_compte)
        if compte is None or compte.proprietaire_id != client.id:
            raise CompteIntrouvableError("Compte introuvable.")
        return compte

    # --- Côté administrateur ---------------------------------------------------------

    def lister_tous_les_comptes(self) -> list[CompteBancaire]:
        """Tous les comptes de la banque (administrateur)."""
        self._session.exiger_admin()
        return self._depot.lister_comptes()

    def lister_comptes_du_client(self, id_client: int) -> list[CompteBancaire]:
        """Comptes d'un client donné (administrateur)."""
        self._session.exiger_admin()
        return self._depot.lister_comptes_du_client(id_client)

    def bloquer_compte(self, id_compte: int) -> CompteBancaire:
        """Bloque un compte : plus aucune transaction possible (RG7). Administrateur."""
        self._session.exiger_admin()
        compte = self._trouver(id_compte)
        compte.bloquer()
        self._depot.enregistrer_compte(compte)
        return compte

    def debloquer_compte(self, id_compte: int) -> CompteBancaire:
        """Débloque un compte. Administrateur."""
        self._session.exiger_admin()
        compte = self._trouver(id_compte)
        compte.debloquer()
        self._depot.enregistrer_compte(compte)
        return compte

    # --- Outils internes ---------------------------------------------------------------

    def _trouver(self, id_compte: int) -> CompteBancaire:
        """Renvoie le compte ou lève CompteIntrouvableError."""
        compte = self._depot.trouver_compte(id_compte)
        if compte is None:
            raise CompteIntrouvableError(f"Aucun compte n°{id_compte}.")
        return compte

    def _nouvel_iban_unique(self) -> str:
        """RG4 : génère des IBAN jusqu'à en trouver un qui n'est pas déjà utilisé."""
        for _ in range(ESSAIS_MAX_IBAN):
            iban = generer_iban(self._aleatoire)
            if self._depot.trouver_compte_par_iban(iban) is None:
                return iban
        raise KampusBankError("Impossible de générer un IBAN unique.")
