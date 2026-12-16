"""Présentation : transforme les objets métier en texte prêt à afficher.

Les vues ne reçoivent QUE ces petites classes de texte : elles ne connaissent
ni les services, ni les objets métier (EC8). C'est le contrôleur qui appelle
les fonctions de ce module avant de donner les données à une vue.
"""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from kampusbank.domaine.compte import CompteBancaire

# formater_montant est écrite une seule fois, dans le domaine : les messages
# d'erreur et l'interface écrivent les montants de la même façon (EC5).
# Le "as" indique à mypy qu'on la propose aussi aux autres modules de l'interface.
from kampusbank.domaine.montants import formater_montant as formater_montant
from kampusbank.domaine.transaction import Transaction
from kampusbank.domaine.utilisateur import User
from kampusbank.service.administration import Statistiques

# --- Mise en forme --------------------------------------------------------------------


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
    """Un compte bancaire, sous forme de texte.

    ``titulaire`` n'est rempli que dans l'espace administrateur.
    """

    id: int
    libelle: str
    iban: str
    solde: str
    statut: str
    date_creation: str
    bloque: bool = False
    titulaire: str = ""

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


@dataclass(frozen=True)
class LigneClient:
    """Un client dans la liste de l'administrateur."""

    id: int
    nom: str
    prenom: str
    email: str
    telephone: str
    nombre_comptes: str


@dataclass(frozen=True)
class ChiffresCles:
    """Statistiques de la banque, sous forme de texte."""

    nombre_clients: str
    nombre_comptes: str
    total_operations_depot: str
    total_soldes: str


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


def ligne_compte(compte: CompteBancaire, titulaire: str = "") -> LigneCompte:
    """Prépare l'affichage d'un compte (avec le nom du titulaire pour l'administrateur)."""
    return LigneCompte(
        id=compte.id,
        libelle=compte.libelle,
        iban=compte.iban,
        solde=formater_montant(compte.solde),
        statut="Bloqué" if compte.est_bloque() else "Actif",
        date_creation=formater_date_heure(compte.date_creation),
        bloque=compte.est_bloque(),
        titulaire=titulaire,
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


def ligne_client(client: User, nombre_comptes: int) -> LigneClient:
    """Prépare l'affichage d'un client dans une liste."""
    return LigneClient(
        id=client.id,
        nom=client.nom,
        prenom=client.prenom,
        email=client.email,
        telephone=client.telephone,
        nombre_comptes=str(nombre_comptes),
    )


def chiffres_cles(statistiques: Statistiques) -> ChiffresCles:
    """Prépare l'affichage des statistiques."""
    return ChiffresCles(
        nombre_clients=str(statistiques.nombre_clients),
        nombre_comptes=str(statistiques.nombre_comptes),
        total_operations_depot=formater_montant(statistiques.total_operations_depot),
        total_soldes=formater_montant(statistiques.total_soldes),
    )
