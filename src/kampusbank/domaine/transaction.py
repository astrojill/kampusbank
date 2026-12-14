"""Transactions : la trace de chaque opération bancaire réussie (RG12)."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum

from kampusbank.domaine.exceptions import OperationInvalideError
from kampusbank.domaine.validation import valider_montant


class TypeTransaction(Enum):
    """Les différents types de transaction."""

    DEPOT = "DEPOT"
    RETRAIT = "RETRAIT"
    VIREMENT_EMIS = "VIREMENT_EMIS"
    VIREMENT_RECU = "VIREMENT_RECU"
    ANNULATION = "ANNULATION"


# Pour l'affichage dans l'interface
LIBELLES_TYPES = {
    TypeTransaction.DEPOT: "Dépôt",
    TypeTransaction.RETRAIT: "Retrait",
    TypeTransaction.VIREMENT_EMIS: "Virement émis",
    TypeTransaction.VIREMENT_RECU: "Virement reçu",
    TypeTransaction.ANNULATION: "Annulation",
}

# Types qui concernent deux comptes (source ET destinataire)
TYPES_VIREMENT = (TypeTransaction.VIREMENT_EMIS, TypeTransaction.VIREMENT_RECU)


@dataclass(frozen=True, kw_only=True)
class Transaction:
    """Une transaction : elle est IMMUABLE (``frozen=True``).

    Une fois créée, on ne peut plus la modifier : l'historique d'une banque ne
    se réécrit pas. Pour corriger une erreur, on crée une nouvelle transaction
    de type ANNULATION (RG13).

    ``kw_only=True`` oblige à nommer les paramètres à la création
    (``Transaction(id=1, type=..., ...)``) : plus lisible et sans risque
    d'inverser deux valeurs.

    Comptes référencés selon le type :
    - DEPOT : seulement le destinataire (l'argent arrive) ;
    - RETRAIT : seulement la source (l'argent part) ;
    - VIREMENT_EMIS et VIREMENT_RECU : la source ET le destinataire ;
    - ANNULATION : un seul des deux, selon que l'argent revient ou repart.
    """

    id: int
    compte_source_id: int | None = None
    compte_destinataire_id: int | None = None
    type: TypeTransaction
    montant: Decimal
    libelle: str = ""
    date: datetime

    def __post_init__(self) -> None:
        """Vérifie la transaction juste après sa création."""
        valider_montant(self.montant)  # RG17 : positif, 2 décimales au maximum
        source = self.compte_source_id
        destinataire = self.compte_destinataire_id

        if self.type in TYPES_VIREMENT:
            if source is None or destinataire is None:
                raise OperationInvalideError(
                    "Un virement relie un compte source et un destinataire."
                )
            if source == destinataire:
                raise OperationInvalideError("Un virement relie deux comptes différents.")
        elif self.type is TypeTransaction.DEPOT:
            if source is not None or destinataire is None:
                raise OperationInvalideError("Un dépôt n'a qu'un compte destinataire.")
        elif self.type is TypeTransaction.RETRAIT:
            if source is None or destinataire is not None:
                raise OperationInvalideError("Un retrait n'a qu'un compte source.")
        elif (source is None) == (destinataire is None):  # ANNULATION
            raise OperationInvalideError("Une annulation concerne un seul compte.")

    @property
    def compte_concerne_id(self) -> int:
        """Le compte dans l'historique duquel cette transaction apparaît.

        Un virement produit deux transactions qui citent les deux comptes :
        VIREMENT_EMIS apparaît chez la source, VIREMENT_RECU chez le destinataire.
        Les autres types ne citent qu'un seul compte.
        """
        if self.type is TypeTransaction.VIREMENT_EMIS:
            compte = self.compte_source_id
        elif self.type is TypeTransaction.VIREMENT_RECU:
            compte = self.compte_destinataire_id
        elif self.compte_destinataire_id is not None:
            compte = self.compte_destinataire_id
        else:
            compte = self.compte_source_id
        assert compte is not None  # garanti par __post_init__
        return compte

    @property
    def est_credit(self) -> bool:
        """True si l'argent ARRIVE sur le compte concerné, False s'il en part."""
        return self.compte_concerne_id == self.compte_destinataire_id

    @property
    def montant_signe(self) -> Decimal:
        """Montant vu du compte concerné : positif pour un crédit, négatif pour un débit."""
        return self.montant if self.est_credit else -self.montant

    @property
    def libelle_type(self) -> str:
        """Nom du type, pour l'affichage ("Virement émis"...)."""
        return LIBELLES_TYPES[self.type]
