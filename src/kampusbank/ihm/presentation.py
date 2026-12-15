"""Présentation : transforme les objets métier en texte prêt à afficher.

Les vues ne reçoivent QUE ces petites classes de texte : elles ne connaissent
ni les services, ni les objets métier (EC8). C'est le contrôleur qui appelle
les fonctions de ce module avant de donner les données à une vue.
"""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from kampusbank.domaine.compte import CompteBancaire
from kampusbank.domaine.transaction import Transaction
from kampusbank.domaine.utilisateur import User

# --- Mise en forme --------------------------------------------------------------------


def formater_montant(montant: Decimal) -> str:
    """1094.1 -> "1 094,10 €" (format français)."""
    texte = f"{montant:,.2f}"  # "1,094.10"
    texte = texte.replace(",", " ").replace(".", ",")  # "1 094,10"
    return f"{texte} €"


def formater_montant_signe(montant: Decimal) -> str:
    """50 -> "+50,00 €" et -50 -> "-50,00 €"."""
    signe = "+" if montant >= 0 else "-"
    return signe + formater_montant(abs(montant))


def formater_date(jour: date) -> str:
    """date(2000, 5, 17) -> "17/05/2000"."""
    return f"{jour:%d/%m/%Y}"


def formater_date_heure(moment: datetime) -> str:
    """datetime(2026, 12, 10, 15, 44) -> "10/12/2026 15:44"."""
    return f"{moment:%d/%m/%Y %H:%M}"


# --- Données d'affichage --------------------------------------------------------------


@dataclass(frozen=True)
class FicheUtilisateur:
    """Informations personnelles d'un utilisateur, sous forme de texte."""

    id: int
    nom: str
    prenom: str
    email: str
    telephone: str
    adresse: str
    date_naissance: str

    @property
    def nom_complet(self) -> str:
        """Prénom et nom."""
        return f"{self.prenom} {self.nom}"


@dataclass(frozen=True)
class FormulaireIdentite:
    """Informations personnelles SAISIES dans un formulaire (texte brut, non vérifié)."""

    nom: str
    prenom: str
    email: str
    telephone: str
    adresse: str
    date_naissance: str


@dataclass(frozen=True)
class LigneCompte:
    """Un compte bancaire, sous forme de texte."""

    id: int
    libelle: str
    iban: str
    solde: str
    statut: str
    date_creation: str

    @property
    def texte_choix(self) -> str:
        """Texte pour une liste déroulante : "Livret A - FR76-... (300,00 €)"."""
        return f"{self.libelle} - {self.iban} ({self.solde})"


@dataclass(frozen=True)
class LigneTransaction:
    """Une transaction, sous forme de texte."""

    date: str
    compte: str
    type: str
    libelle: str
    montant: str
    est_credit: bool


# --- Conversions objet métier -> texte ------------------------------------------------


def fiche_utilisateur(utilisateur: User) -> FicheUtilisateur:
    """Prépare l'affichage des informations d'un utilisateur."""
    return FicheUtilisateur(
        id=utilisateur.id,
        nom=utilisateur.nom,
        prenom=utilisateur.prenom,
        email=utilisateur.email,
        telephone=utilisateur.telephone,
        adresse=utilisateur.adresse,
        date_naissance=formater_date(utilisateur.date_naissance),
    )


def ligne_compte(compte: CompteBancaire) -> LigneCompte:
    """Prépare l'affichage d'un compte."""
    return LigneCompte(
        id=compte.id,
        libelle=compte.libelle,
        iban=compte.iban,
        solde=formater_montant(compte.solde),
        statut="Bloqué" if compte.est_bloque() else "Actif",
        date_creation=formater_date_heure(compte.date_creation),
    )


def nom_court(compte: CompteBancaire) -> str:
    """Nom court d'un compte : "Livret A (3066-353)" (fin de l'IBAN)."""
    return f"{compte.libelle} ({compte.iban[-8:]})"


def ligne_transaction(transaction: Transaction, noms_comptes: dict[int, str]) -> LigneTransaction:
    """Prépare l'affichage d'une transaction.

    ``noms_comptes`` associe l'identifiant d'un compte à son nom court. Si le
    compte a été supprimé depuis, on affiche son numéro.
    """
    id_compte = transaction.compte_concerne_id
    return LigneTransaction(
        date=formater_date_heure(transaction.date),
        compte=noms_comptes.get(id_compte, f"Compte n°{id_compte} (supprimé)"),
        type=transaction.libelle_type,
        libelle=transaction.libelle,
        montant=formater_montant_signe(transaction.montant_signe),
        est_credit=transaction.est_credit,
    )


def total_soldes(comptes: list[CompteBancaire]) -> str:
    """Somme des soldes de plusieurs comptes, mise en forme."""
    return formater_montant(sum((compte.solde for compte in comptes), Decimal("0.00")))
