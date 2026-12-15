"""Écran "Opérations" : dépôt, retrait et virement, dans trois onglets."""

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from kampusbank.ihm.vues.base import (
    ajouter_champ,
    ajouter_liste_deroulante,
    ajouter_titre,
    vider_champs,
)

# (numéro du compte choisi, montant saisi, libellé saisi)
ActionSimple = Callable[[int, str, str], None]


class VueOperations(ttk.Frame):
    """Formulaires de dépôt, de retrait et de virement.

    Les comptes sont proposés dans des listes déroulantes ; la vue transmet au
    contrôleur la POSITION du compte choisi dans la liste (0, 1, 2...).
    """

    def __init__(
        self,
        parent: tk.Misc,
        comptes: list[str],
        on_depot: ActionSimple,
        on_retrait: ActionSimple,
        on_virement_interne: Callable[[int, int, str, str], None],
        on_virement_iban: Callable[[int, str, str, str], None],
    ) -> None:
        super().__init__(parent)
        self._on_virement_interne = on_virement_interne
        self._on_virement_iban = on_virement_iban
        # Listes et champs à remettre à jour après chaque opération
        self._listes: list[ttk.Combobox] = []
        self._champs: list[ttk.Entry] = []
        ajouter_titre(self, "Opérations")

        if not comptes:
            ttk.Label(
                self,
                text="Vous n'avez aucun compte : ouvrez-en un dans « Mes comptes ».",
                style="Discret.TLabel",
            ).pack(anchor="w")
            return

        onglets = ttk.Notebook(self)
        onglets.pack(fill="both", expand=True)

        # --- Dépôt
        depot = ttk.Frame(onglets, padding=20)
        onglets.add(depot, text="Dépôt")
        self._depot_compte = ajouter_liste_deroulante(depot, "Compte à créditer", 0, comptes)
        self._depot_montant = ajouter_champ(depot, "Montant (€)", 1, largeur=15)
        self._depot_libelle = ajouter_champ(depot, "Libellé (facultatif)", 2)
        ttk.Label(depot, text="Minimum 1,00 €.", style="Discret.TLabel").grid(
            row=3, column=1, sticky="w"
        )
        ttk.Button(
            depot,
            text="Déposer",
            style="Principal.TButton",
            command=lambda: on_depot(
                self._depot_compte.current(), self._depot_montant.get(), self._depot_libelle.get()
            ),
        ).grid(row=4, column=1, sticky="w", pady=(16, 0))

        # --- Retrait
        retrait = ttk.Frame(onglets, padding=20)
        onglets.add(retrait, text="Retrait")
        self._retrait_compte = ajouter_liste_deroulante(retrait, "Compte à débiter", 0, comptes)
        self._retrait_montant = ajouter_champ(retrait, "Montant (€)", 1, largeur=15)
        self._retrait_libelle = ajouter_champ(retrait, "Libellé (facultatif)", 2)
        ttk.Label(retrait, text="De 1,00 € à 1 000,00 € par retrait.", style="Discret.TLabel").grid(
            row=3, column=1, sticky="w"
        )
        ttk.Button(
            retrait,
            text="Retirer",
            style="Principal.TButton",
            command=lambda: on_retrait(
                self._retrait_compte.current(),
                self._retrait_montant.get(),
                self._retrait_libelle.get(),
            ),
        ).grid(row=4, column=1, sticky="w", pady=(16, 0))

        # --- Virement
        virement = ttk.Frame(onglets, padding=20)
        onglets.add(virement, text="Virement")
        self._virement_source = ajouter_liste_deroulante(virement, "Compte à débiter", 0, comptes)

        self._destination = tk.StringVar(value="interne")
        ttk.Radiobutton(
            virement,
            text="Vers un de mes comptes",
            variable=self._destination,
            value="interne",
            command=self._choix_destination,
        ).grid(row=1, column=0, sticky="w", pady=(12, 4))
        self._virement_dest = ttk.Combobox(virement, values=comptes, state="readonly", width=60)
        self._virement_dest.current(min(1, len(comptes) - 1))
        self._virement_dest.grid(row=1, column=1, sticky="w", pady=(12, 4))

        ttk.Radiobutton(
            virement,
            text="Vers un autre compte (IBAN)",
            variable=self._destination,
            value="iban",
            command=self._choix_destination,
        ).grid(row=2, column=0, sticky="w", pady=4)
        self._virement_iban = ttk.Entry(virement, width=40)
        self._virement_iban.grid(row=2, column=1, sticky="w", pady=4)

        self._virement_montant = ajouter_champ(virement, "Montant (€)", 3, largeur=15)
        self._virement_libelle = ajouter_champ(virement, "Libellé (facultatif)", 4)
        ttk.Label(
            virement,
            text="Minimum 1,00 €. IBAN au format FR76-KPBK-XXXX-XXXX-XXXX-XXXX-XXX.",
            style="Discret.TLabel",
        ).grid(row=5, column=1, sticky="w")
        ttk.Button(
            virement,
            text="Effectuer le virement",
            style="Principal.TButton",
            command=self._valider_virement,
        ).grid(row=6, column=1, sticky="w", pady=(16, 0))
        self._choix_destination()

        self._listes = [
            self._depot_compte,
            self._retrait_compte,
            self._virement_source,
            self._virement_dest,
        ]
        self._champs = [
            self._depot_montant,
            self._depot_libelle,
            self._retrait_montant,
            self._retrait_libelle,
            self._virement_montant,
            self._virement_libelle,
            self._virement_iban,
        ]

    def actualiser(self, comptes: list[str]) -> None:
        """Après une opération : met à jour les soldes affichés et vide les montants."""
        for liste in self._listes:
            position = liste.current()
            liste.configure(values=comptes)
            liste.current(position)
        vider_champs(*self._champs)

    def _choix_destination(self) -> None:
        """Active la liste de mes comptes OU le champ IBAN, selon le bouton choisi."""
        interne = self._destination.get() == "interne"
        self._virement_dest.configure(state="readonly" if interne else "disabled")
        self._virement_iban.configure(state="disabled" if interne else "normal")

    def _valider_virement(self) -> None:
        """Transmet le virement au contrôleur, selon le type de destinataire."""
        source = self._virement_source.current()
        montant = self._virement_montant.get()
        libelle = self._virement_libelle.get()
        if self._destination.get() == "interne":
            self._on_virement_interne(source, self._virement_dest.current(), montant, libelle)
        else:
            self._on_virement_iban(source, self._virement_iban.get(), montant, libelle)
