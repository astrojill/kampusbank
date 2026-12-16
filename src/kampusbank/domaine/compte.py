"""Comptes bancaires : classe abstraite CompteBancaire et ses sous-classes (EC2, EC3).

Pour AJOUTER un type de compte, il suffit d'écrire une nouvelle sous-classe
dans ce fichier, avec son TYPE, son LIBELLE et son plafond :

    class CompteJeune(CompteBancaire):
        TYPE = "JEUNE"
        LIBELLE = "Compte jeune"

        @property
        def plafond(self) -> Decimal | None:
            return Decimal("1600.00")

La sous-classe s'inscrit toute seule dans la liste des types disponibles
(voir ``__init_subclass__``). Les services, la persistance et l'interface
utilisent cette liste : aucun ``if type == "PEL"`` n'est nécessaire.
"""

# Permet d'écrire "CompteBancaire" dans les annotations de la classe elle-même
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any, ClassVar

from kampusbank.domaine.exceptions import (
    CompteBloqueError,
    CompteNonVideError,
    PlafondCompteDepasseError,
    SoldeInsuffisantError,
    TypeCompteInconnuError,
)
from kampusbank.domaine.montants import formater_montant
from kampusbank.domaine.validation import valider_iban, valider_montant

ZERO = Decimal("0.00")


class StatutCompte(Enum):
    """Statut d'un compte bancaire."""

    ACTIF = "ACTIF"
    BLOQUE = "BLOQUE"


class CompteBancaire(ABC):
    """Compte bancaire générique. Classe abstraite : on ne peut pas l'instancier.

    Encapsulation (EC3) :
    - le solde est dans l'attribut "privé" ``_solde`` et se lit par la
      propriété ``solde`` (sans setter : impossible d'écrire ``compte.solde = 5``) ;
    - il ne change QUE par ``crediter`` et ``debiter``, qui garantissent qu'il
      ne devient jamais négatif, qu'il respecte le plafond du type de compte,
      et qu'un compte bloqué ne bouge pas (RG7).
    """

    # Chaque sous-classe DOIT définir ces deux constantes
    TYPE: ClassVar[str]  # code enregistré, ex : "LIVRET_A"
    LIBELLE: ClassVar[str]  # nom affiché, ex : "Livret A"

    # Registre des types disponibles : {"COURANT": CompteCourant, ...}
    _types_disponibles: ClassVar[dict[str, type[CompteBancaire]]] = {}

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Appelé automatiquement par Python à chaque création d'une sous-classe.

        On en profite pour inscrire la sous-classe dans le registre des types.
        """
        super().__init_subclass__(**kwargs)
        CompteBancaire._types_disponibles[cls.TYPE] = cls

    def __init__(
        self,
        id: int,
        proprietaire_id: int,
        iban: str,
        date_creation: datetime,
        solde: Decimal = ZERO,
        statut: StatutCompte = StatutCompte.ACTIF,
    ) -> None:
        if solde < 0:
            raise SoldeInsuffisantError("Le solde d'un compte ne peut pas être négatif.")
        self._id = id
        self._proprietaire_id = proprietaire_id
        self._iban = valider_iban(iban)
        self._date_creation = date_creation
        self._solde = solde.quantize(Decimal("0.01"))
        self._statut = statut

    # --- Registre des types de compte -------------------------------------------

    @staticmethod
    def types_disponibles() -> list[type[CompteBancaire]]:
        """Renvoie toutes les sous-classes de compte (pour l'interface, par exemple)."""
        return list(CompteBancaire._types_disponibles.values())

    @staticmethod
    def classe_du_type(code_type: str) -> type[CompteBancaire]:
        """Renvoie la sous-classe correspondant à un code ("PEL" -> classe PEL)."""
        classe = CompteBancaire._types_disponibles.get(code_type)
        if classe is None:
            raise TypeCompteInconnuError(f"Type de compte inconnu : « {code_type} ».")
        return classe

    # --- Partie abstraite : chaque sous-classe la définit à sa façon -------------

    @property
    @abstractmethod
    def plafond(self) -> Decimal | None:
        """Solde maximum autorisé, ou None s'il n'y a pas de plafond."""

    # --- Propriétés en lecture seule ------------------------------------------

    @property
    def id(self) -> int:
        """Identifiant unique du compte."""
        return self._id

    @property
    def proprietaire_id(self) -> int:
        """Identifiant du client propriétaire."""
        return self._proprietaire_id

    @property
    def iban(self) -> str:
        """IBAN du compte (unique)."""
        return self._iban

    @property
    def type(self) -> str:
        """Code du type de compte : COURANT, LIVRET_A, PEL..."""
        return self.TYPE

    @property
    def libelle(self) -> str:
        """Nom du type de compte, pour l'affichage."""
        return self.LIBELLE

    @property
    def solde(self) -> Decimal:
        """Solde actuel. Pas de setter : on passe par crediter() et debiter()."""
        return self._solde

    @property
    def statut(self) -> StatutCompte:
        """ACTIF ou BLOQUE."""
        return self._statut

    @property
    def date_creation(self) -> datetime:
        """Date et heure d'ouverture du compte."""
        return self._date_creation

    def est_bloque(self) -> bool:
        """Renvoie True si le compte est bloqué."""
        return self._statut is StatutCompte.BLOQUE

    # --- Mouvements d'argent (les SEULES façons de changer le solde) ------------

    def crediter(self, montant: Decimal) -> None:
        """Ajoute de l'argent sur le compte.

        Lève CompteBloqueError (RG7), MontantInvalideError (RG17) ou
        PlafondCompteDepasseError.
        """
        self._verifier_actif()
        montant = valider_montant(montant)
        plafond = self.plafond
        if plafond is not None and self._solde + montant > plafond:
            raise PlafondCompteDepasseError(
                f"Le plafond du {self.LIBELLE} ({formater_montant(plafond)}) serait dépassé."
            )
        self._solde += montant

    def debiter(self, montant: Decimal) -> None:
        """Retire de l'argent du compte. Le solde ne devient jamais négatif.

        Lève CompteBloqueError (RG7), MontantInvalideError (RG17) ou
        SoldeInsuffisantError.
        """
        self._verifier_actif()
        montant = valider_montant(montant)
        if montant > self._solde:
            raise SoldeInsuffisantError(
                f"Solde insuffisant : {formater_montant(self._solde)} disponibles, "
                f"{formater_montant(montant)} demandés."
            )
        self._solde -= montant

    # --- Gestion du compte -----------------------------------------------------

    def bloquer(self) -> None:
        """Bloque le compte : plus aucune transaction possible (RG7)."""
        self._statut = StatutCompte.BLOQUE

    def debloquer(self) -> None:
        """Débloque le compte."""
        self._statut = StatutCompte.ACTIF

    def verifier_suppression_possible(self) -> None:
        """RG6 : lève CompteNonVideError si le solde n'est pas exactement 0,00 €."""
        if self._solde != ZERO:
            raise CompteNonVideError(
                f"Le compte ne peut être supprimé que si son solde vaut 0,00 € "
                f"(solde actuel : {formater_montant(self._solde)})."
            )

    def _verifier_actif(self) -> None:
        """RG7 : lève CompteBloqueError si le compte est bloqué."""
        if self.est_bloque():
            raise CompteBloqueError(f"Le compte {self._iban} est bloqué.")

    def __repr__(self) -> str:
        """Représentation lisible pour le débogage."""
        return f"{type(self).__name__}(id={self._id}, iban={self._iban!r}, solde={self._solde})"


# --- Les types de compte ------------------------------------------------------


class CompteCourant(CompteBancaire):
    """Compte courant : pas de plafond."""

    TYPE = "COURANT"
    LIBELLE = "Compte courant"

    @property
    def plafond(self) -> Decimal | None:
        """Pas de plafond pour un compte courant."""
        return None


class LivretA(CompteBancaire):
    """Livret A : compte d'épargne plafonné à 22 950 €."""

    TYPE = "LIVRET_A"
    LIBELLE = "Livret A"

    @property
    def plafond(self) -> Decimal | None:
        """Plafond réglementaire du Livret A."""
        return Decimal("22950.00")


class PEL(CompteBancaire):
    """Plan d'épargne logement : plafonné à 61 200 €."""

    TYPE = "PEL"
    LIBELLE = "PEL"

    @property
    def plafond(self) -> Decimal | None:
        """Plafond réglementaire du PEL."""
        return Decimal("61200.00")
