"""Écran "Mon profil" : modifier ses informations et son mot de passe."""

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from kampusbank.ihm.presentation import FicheUtilisateur, FormulaireIdentite
from kampusbank.ihm.vues.base import ajouter_champ, ajouter_titre, vider_champs
from kampusbank.ihm.vues.formulaire import CadreIdentite


class VueProfil(ttk.Frame):
    """Formulaire d'informations personnelles et changement de mot de passe."""

    def __init__(
        self,
        parent: tk.Misc,
        fiche: FicheUtilisateur,
        on_enregistrer: Callable[[FormulaireIdentite], None],
        on_changer_mot_de_passe: Callable[[str, str, str], None],
    ) -> None:
        super().__init__(parent)
        ajouter_titre(self, "Mon profil")

        infos = ttk.LabelFrame(self, text="Informations personnelles")
        infos.pack(fill="x", pady=(0, 16))
        self._identite = CadreIdentite(infos)
        self._identite.pack(fill="x")
        self._identite.remplir(fiche)
        ttk.Button(
            infos,
            text="Enregistrer les modifications",
            style="Principal.TButton",
            command=lambda: on_enregistrer(self._identite.lire()),
        ).pack(anchor="e", pady=(12, 0))

        mdp = ttk.LabelFrame(self, text="Changer de mot de passe")
        mdp.pack(fill="x")
        self._ancien = ajouter_champ(mdp, "Mot de passe actuel", 0, masque=True)
        self._nouveau = ajouter_champ(mdp, "Nouveau mot de passe", 1, masque=True)
        self._confirmation = ajouter_champ(mdp, "Confirmation", 2, masque=True)
        ttk.Label(
            mdp,
            text="Au moins 8 caractères, dont une majuscule et un chiffre.",
            style="Discret.TLabel",
        ).grid(row=3, column=1, sticky="w")
        ttk.Button(
            mdp,
            text="Changer le mot de passe",
            command=lambda: on_changer_mot_de_passe(
                self._ancien.get(), self._nouveau.get(), self._confirmation.get()
            ),
        ).grid(row=4, column=1, sticky="e", pady=(12, 0))
        mdp.columnconfigure(1, weight=1)

    def vider_mots_de_passe(self) -> None:
        """Efface les trois champs de mot de passe."""
        vider_champs(self._ancien, self._nouveau, self._confirmation)
