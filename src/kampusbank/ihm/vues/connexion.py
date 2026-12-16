"""Écrans de connexion et d'inscription."""

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from kampusbank.ihm.presentation import FormulaireIdentite
from kampusbank.ihm.vues.base import VueBase, ajouter_champ
from kampusbank.ihm.vues.formulaire import CadreIdentite


class VueConnexion(VueBase):
    """Écran de connexion : email et mot de passe.

    Quand on clique sur "Se connecter", la vue appelle ``on_connexion`` avec
    le texte saisi. Elle ne vérifie rien elle-même : c'est le travail du
    contrôleur et des services.
    """

    def __init__(
        self,
        parent: tk.Misc,
        on_connexion: Callable[[str, str], None],
        on_inscription: Callable[[], None],
        email_initial: str = "",
    ) -> None:
        super().__init__(parent)
        self._on_connexion = on_connexion

        carte = ttk.Frame(self, style="Carte.TFrame", padding=36)
        carte.place(relx=0.5, rely=0.45, anchor="center")

        ttk.Label(carte, text="KampusBank", style="Logo.TLabel").grid(
            row=0, column=0, columnspan=2, pady=(0, 4)
        )
        ttk.Label(carte, text="Connexion à votre espace", style="CarteDiscret.TLabel").grid(
            row=1, column=0, columnspan=2, pady=(0, 20)
        )
        self._email = ajouter_champ(carte, "Email", 2, style_label="Carte.TLabel")
        self._mot_de_passe = ajouter_champ(
            carte, "Mot de passe", 3, masque=True, style_label="Carte.TLabel"
        )
        ttk.Button(
            carte, text="Se connecter", style="Principal.TButton", command=self._valider
        ).grid(row=4, column=0, columnspan=2, sticky="ew", pady=(20, 8))
        ttk.Button(
            carte,
            text="Pas encore client ? Créer un compte",
            style="Lien.TButton",
            command=on_inscription,
        ).grid(row=5, column=0, columnspan=2)

        # Entrée dans l'email passe au mot de passe ; Entrée dans le mot de passe valide
        self._email.bind("<Return>", lambda _evenement: self._mot_de_passe.focus_set())
        self._mot_de_passe.bind("<Return>", lambda _evenement: self._valider())
        self._email.insert(0, email_initial)
        (self._mot_de_passe if email_initial else self._email).focus_set()

    def _valider(self) -> None:
        """Transmet la saisie au contrôleur."""
        self._on_connexion(self._email.get(), self._mot_de_passe.get())

    def vider_mot_de_passe(self) -> None:
        """Efface le mot de passe (après un échec de connexion)."""
        self._mot_de_passe.delete(0, "end")
        self._mot_de_passe.focus_set()


class VueInscription(VueBase):
    """Écran d'inscription d'un nouveau client."""

    def __init__(
        self,
        parent: tk.Misc,
        on_valider: Callable[[FormulaireIdentite, str, str], None],
        on_retour: Callable[[], None],
    ) -> None:
        super().__init__(parent)
        self._on_valider = on_valider

        carte = ttk.Frame(self, style="Carte.TFrame", padding=32)
        carte.place(relx=0.5, rely=0.5, anchor="center")

        ttk.Label(carte, text="Créer un compte client", style="Logo.TLabel").pack(anchor="w")
        ttk.Label(
            carte, text="Tous les champs sont obligatoires.", style="CarteDiscret.TLabel"
        ).pack(anchor="w", pady=(0, 16))

        self._identite = CadreIdentite(
            carte, style_label="Carte.TLabel", style="CarteInterieur.TFrame"
        )
        self._identite.pack(fill="x")

        # Les mots de passe vont dans la même grille que l'identité (champs alignés)
        self._mot_de_passe = ajouter_champ(
            self._identite, "Mot de passe", 6, masque=True, style_label="Carte.TLabel"
        )
        self._confirmation = ajouter_champ(
            self._identite, "Confirmation", 7, masque=True, style_label="Carte.TLabel"
        )
        ttk.Label(
            carte,
            text="Au moins 8 caractères, dont une majuscule et un chiffre.",
            style="CarteDiscret.TLabel",
        ).pack(anchor="w", pady=(2, 16))

        boutons = ttk.Frame(carte, style="CarteInterieur.TFrame")
        boutons.pack(fill="x")
        ttk.Button(
            boutons, text="Créer mon compte", style="Principal.TButton", command=self._valider
        ).pack(side="right")
        ttk.Button(boutons, text="Retour à la connexion", command=on_retour).pack(side="left")

        self._identite.donner_le_focus()

    def _valider(self) -> None:
        """Transmet la saisie au contrôleur."""
        self._on_valider(self._identite.lire(), self._mot_de_passe.get(), self._confirmation.get())
