"""Service des opérations bancaires : dépôt, retrait, virement, historique, annulation.

Règles couvertes : RG8 à RG13.
"""

from datetime import date, datetime
from decimal import Decimal

from kampusbank.domaine.compte import CompteBancaire
from kampusbank.domaine.exceptions import (
    AnnulationImpossibleError,
    CompteIntrouvableError,
    DonneeInvalideError,
    OperationInvalideError,
)
from kampusbank.domaine.montants import formater_montant
from kampusbank.domaine.transaction import Transaction, TypeTransaction
from kampusbank.domaine.validation import valider_iban, valider_montant
from kampusbank.persistance.depot import Depot
from kampusbank.service.comptes import ServiceComptes
from kampusbank.service.horloge import Horloge
from kampusbank.service.session import Session

# Règles du tableau 5.3 du cahier des charges
MONTANT_MINIMUM = Decimal("1.00")  # RG8, RG9, RG10
PLAFOND_RETRAIT = Decimal("1000.00")  # RG9 : par retrait

# Un montant peut venir de l'interface (texte), ou être un entier ou un Decimal
Montant = str | int | Decimal


class ServiceOperations:
    """Dépôts, retraits, virements et historique de l'utilisateur connecté ;
    historique de n'importe quel compte et annulation pour l'administrateur.

    Chaque opération suit les mêmes étapes :
    1. vérifier que l'utilisateur est connecté et que le compte est à lui (RG2) ;
    2. vérifier le montant (RG17, minimum, plafond) ;
    3. modifier les comptes avec crediter() / debiter(), qui refusent un compte
       bloqué (RG7) et un solde négatif ;
    4. enregistrer comptes ET transactions en une seule fois (RG11, RG12).

    Si une étape échoue, une exception est levée et RIEN n'est enregistré :
    les comptes modifiés à l'étape 3 ne sont que des copies en mémoire.
    """

    def __init__(
        self,
        depot: Depot,
        session: Session,
        service_comptes: ServiceComptes,
        horloge: Horloge = datetime.now,
    ) -> None:
        self._depot = depot
        self._session = session
        self._comptes = service_comptes
        self._horloge = horloge

    # --- Opérations ------------------------------------------------------------------

    def deposer(self, id_compte: int, montant: Montant, libelle: str = "") -> Transaction:
        """RG8 : dépôt d'au moins 1,00 € sur un compte actif."""
        compte = self._comptes.compte_du_client_connecte(id_compte)
        valeur = self._verifier_montant(montant)

        compte.crediter(valeur)

        transaction = Transaction(
            id=self._depot.nouvel_id_transaction(),
            compte_destinataire_id=compte.id,
            type=TypeTransaction.DEPOT,
            montant=valeur,
            libelle=libelle.strip(),
            date=self._horloge(),
        )
        self._depot.enregistrer_operation([compte], [transaction])
        return transaction

    def retirer(self, id_compte: int, montant: Montant, libelle: str = "") -> Transaction:
        """RG9 : retrait de 1,00 € à 1 000,00 €, sans que le solde devienne négatif."""
        compte = self._comptes.compte_du_client_connecte(id_compte)
        valeur = self._verifier_montant(montant)
        if valeur > PLAFOND_RETRAIT:
            raise OperationInvalideError(
                f"Un retrait ne peut pas dépasser {formater_montant(PLAFOND_RETRAIT)}."
            )

        compte.debiter(valeur)  # lève SoldeInsuffisantError si besoin

        transaction = Transaction(
            id=self._depot.nouvel_id_transaction(),
            compte_source_id=compte.id,
            type=TypeTransaction.RETRAIT,
            montant=valeur,
            libelle=libelle.strip(),
            date=self._horloge(),
        )
        self._depot.enregistrer_operation([compte], [transaction])
        return transaction

    def virer_entre_mes_comptes(
        self, id_source: int, id_destination: int, montant: Montant, libelle: str = ""
    ) -> tuple[Transaction, Transaction]:
        """RG10 : virement entre deux comptes de l'utilisateur connecté."""
        source = self._comptes.compte_du_client_connecte(id_source)
        destination = self._comptes.compte_du_client_connecte(id_destination)
        return self._virer(source, destination, montant, libelle)

    def virer_vers_iban(
        self, id_source: int, iban_destinataire: str, montant: Montant, libelle: str = ""
    ) -> tuple[Transaction, Transaction]:
        """RG10 : virement vers n'importe quel compte (par exemple d'un autre client), par IBAN."""
        source = self._comptes.compte_du_client_connecte(id_source)
        iban = valider_iban(iban_destinataire)  # RG4 : format
        destination = self._depot.trouver_compte_par_iban(iban)
        if destination is None:
            raise CompteIntrouvableError(f"Aucun compte KampusBank avec l'IBAN {iban}.")
        return self._virer(source, destination, montant, libelle)

    # --- Historique ------------------------------------------------------------------

    def historique(
        self,
        id_compte: int | None = None,
        type_transaction: TypeTransaction | None = None,
        debut: date | None = None,
        fin: date | None = None,
    ) -> list[Transaction]:
        """Historique de l'utilisateur connecté, du plus récent au plus ancien.

        Chaque filtre est facultatif (None = pas de filtre) :
        - ``id_compte`` : un seul de ses comptes (sinon tous ses comptes) ;
        - ``type_transaction`` : un seul type (DEPOT, RETRAIT...) ;
        - ``debut`` et ``fin`` : période, dates incluses.
        """
        if id_compte is not None:
            ids_comptes = {self._comptes.compte_du_client_connecte(id_compte).id}
        else:
            ids_comptes = {compte.id for compte in self._comptes.lister_mes_comptes()}
        return self._filtrer(ids_comptes, type_transaction, debut, fin)

    def historique_d_un_compte(
        self,
        id_compte: int,
        type_transaction: TypeTransaction | None = None,
        debut: date | None = None,
        fin: date | None = None,
    ) -> list[Transaction]:
        """Historique de n'importe quel compte, du plus récent au plus ancien (administrateur)."""
        self._session.exiger_admin()
        compte = self._trouver_compte(id_compte)
        return self._filtrer({compte.id}, type_transaction, debut, fin)

    # --- RG13 : annulation (administrateur) -------------------------------------------

    def annuler_derniere_operation(self, id_compte: int) -> list[Transaction]:
        """RG13 : annule la dernière opération d'un compte (correction d'erreur).

        Principe, valable pour TOUS les types d'opération : une opération a
        crédité son compte destinataire (s'il existe) et débité son compte
        source (s'il existe). Pour l'annuler, on fait l'inverse :
        - on reprend le montant au compte destinataire ;
        - on rend le montant au compte source.
        Pour un virement, les deux soldes sont donc restaurés.

        Chaque compte touché reçoit une transaction ANNULATION (historisée).
        Tout est enregistré en une fois : si un mouvement est impossible
        (compte bloqué, solde insuffisant...), rien n'est modifié.
        """
        self._session.exiger_admin()
        compte = self._trouver_compte(id_compte)

        historique = self._filtrer({compte.id}, None, None, None)
        if not historique:
            raise AnnulationImpossibleError("Ce compte n'a aucune opération à annuler.")
        derniere = historique[0]  # le plus récent en premier
        if derniere.type is TypeTransaction.ANNULATION:
            raise AnnulationImpossibleError("La dernière opération est déjà une annulation.")

        maintenant = self._horloge()
        libelle = f"Annulation n°{derniere.id} ({derniere.libelle_type})"
        comptes_modifies: list[CompteBancaire] = []
        annulations: list[Transaction] = []

        if derniere.compte_destinataire_id is not None:
            # Ce compte avait reçu l'argent : on le lui reprend
            a_debiter = self._trouver_compte(derniere.compte_destinataire_id)
            a_debiter.debiter(derniere.montant)
            comptes_modifies.append(a_debiter)
            annulations.append(
                Transaction(
                    id=self._depot.nouvel_id_transaction(),
                    compte_source_id=a_debiter.id,
                    type=TypeTransaction.ANNULATION,
                    montant=derniere.montant,
                    libelle=libelle,
                    date=maintenant,
                )
            )

        if derniere.compte_source_id is not None:
            # Ce compte avait donné l'argent : on le lui rend
            a_crediter = self._trouver_compte(derniere.compte_source_id)
            a_crediter.crediter(derniere.montant)
            comptes_modifies.append(a_crediter)
            annulations.append(
                Transaction(
                    id=self._depot.nouvel_id_transaction(),
                    compte_destinataire_id=a_crediter.id,
                    type=TypeTransaction.ANNULATION,
                    montant=derniere.montant,
                    libelle=libelle,
                    date=maintenant,
                )
            )

        self._depot.enregistrer_operation(comptes_modifies, annulations)
        return annulations

    # --- Outils internes --------------------------------------------------------------

    def _filtrer(
        self,
        ids_comptes: set[int],
        type_transaction: TypeTransaction | None,
        debut: date | None,
        fin: date | None,
    ) -> list[Transaction]:
        """Transactions des comptes donnés, filtrées, du plus récent au plus ancien."""
        if debut is not None and fin is not None and debut > fin:
            raise DonneeInvalideError("La date de début doit être avant la date de fin.")
        resultat = [
            transaction
            for transaction in self._depot.lister_transactions()
            if transaction.compte_concerne_id in ids_comptes
            and (type_transaction is None or transaction.type is type_transaction)
            and (debut is None or transaction.date.date() >= debut)
            and (fin is None or transaction.date.date() <= fin)
        ]
        # Du plus récent au plus ancien (à date égale, le plus grand id d'abord)
        return sorted(resultat, key=lambda t: (t.date, t.id), reverse=True)

    def _trouver_compte(self, id_compte: int) -> CompteBancaire:
        """Renvoie le compte (quel que soit son propriétaire) ou lève CompteIntrouvableError."""
        compte = self._depot.trouver_compte(id_compte)
        if compte is None:
            raise CompteIntrouvableError(f"Le compte n°{id_compte} n'existe pas (ou plus).")
        return compte

    @staticmethod
    def _verifier_montant(montant: Montant) -> Decimal:
        """RG17 puis montant minimum de 1,00 € (RG8, RG9, RG10)."""
        valeur = valider_montant(montant)
        if valeur < MONTANT_MINIMUM:
            raise OperationInvalideError(
                f"Le montant minimum est de {formater_montant(MONTANT_MINIMUM)}."
            )
        return valeur

    def _virer(
        self,
        source: CompteBancaire,
        destination: CompteBancaire,
        montant: Montant,
        libelle: str,
    ) -> tuple[Transaction, Transaction]:
        """Virement atomique (RG11) : débit et crédit réussissent ensemble ou échouent ensemble.

        - si le débit échoue (solde insuffisant, compte bloqué), on s'arrête ;
        - si le crédit échoue APRÈS le débit (compte destinataire bloqué,
          plafond dépassé), le débit n'a été fait que sur une copie en mémoire :
          comme on n'enregistre rien, la source garde son solde.
        Les deux comptes et les deux transactions sont enregistrés en une fois.
        """
        if source.id == destination.id:
            raise OperationInvalideError("Impossible de faire un virement vers le même compte.")
        valeur = self._verifier_montant(montant)

        source.debiter(valeur)
        destination.crediter(valeur)

        maintenant = self._horloge()
        texte = libelle.strip()
        emis = Transaction(
            id=self._depot.nouvel_id_transaction(),
            compte_source_id=source.id,
            compte_destinataire_id=destination.id,
            type=TypeTransaction.VIREMENT_EMIS,
            montant=valeur,
            libelle=texte,
            date=maintenant,
        )
        recu = Transaction(
            id=self._depot.nouvel_id_transaction(),
            compte_source_id=source.id,
            compte_destinataire_id=destination.id,
            type=TypeTransaction.VIREMENT_RECU,
            montant=valeur,
            libelle=texte,
            date=maintenant,
        )
        self._depot.enregistrer_operation([source, destination], [emis, recu])
        return emis, recu
