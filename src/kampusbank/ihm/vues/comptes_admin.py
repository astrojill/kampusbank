"""Comptes vus par l'administrateur : tableau + boutons bloquer, débloquer, historique."""

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from kampusbank.ihm.presentation import LigneCompte
from kampusbank.ihm.vues.base import Colonne, ajouter_titre, creer_tableau

# Action sur le compte sélectionné : reçoit son identifiant (ou None si rien n'est sélectionné)
ActionCompte = Callable[[int | None], None]

COLONNES_COMPTES_ADMIN: list[Colonne] = [
    ("titulaire", "Titulaire", 150, "w"),
    ("type", "Type", 115, "w"),
    ("iban", "IBAN", 265, "w"),
    ("solde", "Solde", 100, "e"),
    ("statut", "Statut", 70, "w"),
]


class CadreComptesAdmin(ttk.Frame):
    """Tableau de comptes avec les actions de l'administrateur.

    Utilisé à deux endroits : la liste de TOUS les comptes, et les comptes
    d'un client dans sa fiche.
    """

    def __init__(
        self,
        parent: tk.Misc,
        comptes: list[LigneCompte],
        on_bloquer: ActionCompte,
        on_debloquer: ActionCompte,
        on_historique: ActionCompte,
        hauteur: int = 10,
        avec_titulaire: bool = True,
    ) -> None:
        super().__init__(parent)
        # Dans la fiche d'un client, la colonne "Titulaire" serait inutile
        colonnes = COLONNES_COMPTES_ADMIN if avec_titulaire else COLONNES_COMPTES_ADMIN[1:]
        cadre, self._tableau = creer_tableau(self, colonnes, hauteur=hauteur)
        cadre.pack(fill="both", expand=True)
        for compte in comptes:
            valeurs = [compte.libelle, compte.iban, compte.solde, compte.statut]
            if avec_titulaire:
                valeurs.insert(0, compte.titulaire)
            self._tableau.insert(
                "",
                "end",
                iid=str(compte.id),
                values=valeurs,
                tags=("debit",) if compte.bloque else (),
            )
        # Double-clic sur une ligne : historique du compte
        self._tableau.bind("<Double-1>", lambda _evenement: on_historique(self._id_selectionne()))

        boutons = ttk.Frame(self)
        boutons.pack(fill="x", pady=(10, 0))
        ttk.Button(
            boutons,
            text="Historique et annulation",
            style="Principal.TButton",
            command=lambda: on_historique(self._id_selectionne()),
        ).pack(side="left")
        ttk.Button(
            boutons, text="Débloquer", command=lambda: on_debloquer(self._id_selectionne())
        ).pack(side="right")
        ttk.Button(
            boutons,
            text="Bloquer",
            style="Danger.TButton",
            command=lambda: on_bloquer(self._id_selectionne()),
        ).pack(side="right", padx=8)
        if not comptes:
            ttk.Label(self, text="Aucun compte.", style="Discret.TLabel").pack(anchor="w")

    def _id_selectionne(self) -> int | None:
        """Identifiant du compte sélectionné, ou None."""
        selection = self._tableau.selection()
        return int(selection[0]) if selection else None


class VueTousLesComptes(ttk.Frame):
    """Écran "Comptes" de l'administrateur : tous les comptes de la banque."""

    def __init__(
        self,
        parent: tk.Misc,
        comptes: list[LigneCompte],
        on_bloquer: ActionCompte,
        on_debloquer: ActionCompte,
        on_historique: ActionCompte,
    ) -> None:
        super().__init__(parent)
        ajouter_titre(self, "Tous les comptes")
        ttk.Label(
            self,
            text="Les comptes bloqués apparaissent en rouge. Double-cliquez sur un compte "
            "pour voir son historique.",
            style="Discret.TLabel",
        ).pack(anchor="w", pady=(0, 10))
        CadreComptesAdmin(self, comptes, on_bloquer, on_debloquer, on_historique, hauteur=14).pack(
            fill="both", expand=True
        )
