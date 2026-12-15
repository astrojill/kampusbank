"""Formulaire d'informations personnelles, réutilisé par plusieurs écrans.

Inscription, profil du client et modification d'un client par l'administrateur
affichent les mêmes champs : on écrit ce formulaire une seule fois.
"""

import tkinter as tk
from tkinter import ttk

from kampusbank.ihm.presentation import FicheUtilisateur, FormulaireIdentite
from kampusbank.ihm.vues.base import ajouter_champ

# (nom de l'attribut, texte affiché)
CHAMPS_IDENTITE = [
    ("nom", "Nom"),
    ("prenom", "Prénom"),
    ("email", "Email"),
    ("telephone", "Téléphone (10 chiffres)"),
    ("adresse", "Adresse postale"),
    ("date_naissance", "Date de naissance (JJ/MM/AAAA)"),
]


class CadreIdentite(ttk.Frame):
    """Les 6 champs d'identité d'un utilisateur."""

    def __init__(self, parent: tk.Misc, style_label: str = "TLabel", style: str = "TFrame") -> None:
        super().__init__(parent, style=style)
        self._entrees: dict[str, ttk.Entry] = {}
        for ligne, (cle, texte) in enumerate(CHAMPS_IDENTITE):
            self._entrees[cle] = ajouter_champ(self, texte, ligne, style_label=style_label)
        self.columnconfigure(1, weight=1)

    def lire(self) -> FormulaireIdentite:
        """Renvoie le texte saisi dans les 6 champs."""
        return FormulaireIdentite(
            nom=self._entrees["nom"].get(),
            prenom=self._entrees["prenom"].get(),
            email=self._entrees["email"].get(),
            telephone=self._entrees["telephone"].get(),
            adresse=self._entrees["adresse"].get(),
            date_naissance=self._entrees["date_naissance"].get(),
        )

    def remplir(self, fiche: FicheUtilisateur) -> None:
        """Pré-remplit les champs avec les informations actuelles."""
        for cle, _texte in CHAMPS_IDENTITE:
            entree = self._entrees[cle]
            entree.delete(0, "end")
            entree.insert(0, str(getattr(fiche, cle)))

    def donner_le_focus(self) -> None:
        """Place le curseur dans le premier champ."""
        self._entrees["nom"].focus_set()
