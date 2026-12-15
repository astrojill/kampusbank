"""Cadre commun des espaces client et administrateur : menu à gauche, contenu à droite."""

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from kampusbank.ihm.fenetre import (
    COULEUR_PRINCIPALE,
    COULEUR_PRINCIPALE_CLAIRE,
    POLICE,
)
from kampusbank.ihm.vues.base import VueBase

# Une entrée du menu : (texte du bouton, fonction appelée au clic)
EntreeMenu = tuple[str, Callable[[], None]]


class VueEspace(VueBase):
    """Un espace (client ou administrateur).

    - à gauche : le nom de l'application, le nom de l'utilisateur, le menu et
      le bouton de déconnexion ;
    - à droite : la zone de contenu, où le contrôleur place l'écran choisi.
    """

    def __init__(
        self,
        parent: tk.Misc,
        titre_espace: str,
        nom_utilisateur: str,
        menu: list[EntreeMenu],
        on_deconnexion: Callable[[], None],
    ) -> None:
        super().__init__(parent)

        barre = tk.Frame(self, bg=COULEUR_PRINCIPALE, width=230)
        barre.pack(side="left", fill="y")
        barre.pack_propagate(False)  # garde la largeur de 230 pixels

        tk.Label(
            barre, text="KampusBank", bg=COULEUR_PRINCIPALE, fg="white", font=(POLICE, 18, "bold")
        ).pack(anchor="w", padx=20, pady=(24, 0))
        tk.Label(
            barre, text=titre_espace, bg=COULEUR_PRINCIPALE, fg="#b8c7dc", font=(POLICE, 10)
        ).pack(anchor="w", padx=20)
        self._bonjour = tk.Label(
            barre,
            text=f"Bonjour {nom_utilisateur}",
            bg=COULEUR_PRINCIPALE,
            fg="white",
            font=(POLICE, 11, "bold"),
        )
        self._bonjour.pack(anchor="w", padx=20, pady=(20, 16))

        self._boutons: list[tk.Button] = []
        for position, (texte, action) in enumerate(menu):
            bouton = self._bouton_menu(barre, texte, self._cliquer_menu(position, action))
            bouton.pack(fill="x")
            self._boutons.append(bouton)

        self._bouton_menu(barre, "Se déconnecter", on_deconnexion).pack(
            side="bottom", fill="x", pady=(0, 20)
        )

        self.zone = ttk.Frame(self, padding=28)
        self.zone.pack(side="left", fill="both", expand=True)
        self._contenu: ttk.Frame | None = None
        if self._boutons:
            self._surligner(0)

    def afficher_contenu(self, contenu: ttk.Frame) -> None:
        """Remplace le contenu de droite (``contenu`` doit avoir ``zone`` pour parent)."""
        if self._contenu is not None:
            self._contenu.destroy()
        self._contenu = contenu
        contenu.pack(fill="both", expand=True)

    def changer_nom(self, nom_utilisateur: str) -> None:
        """Met à jour le "Bonjour ..." (après une modification du profil)."""
        self._bonjour.configure(text=f"Bonjour {nom_utilisateur}")

    # --- Outils internes --------------------------------------------------------------

    def _cliquer_menu(self, position: int, action: Callable[[], None]) -> Callable[[], None]:
        """Fabrique la fonction appelée au clic : surligner le bouton, puis l'action."""

        def au_clic() -> None:
            self._surligner(position)
            action()

        return au_clic

    def _surligner(self, position: int) -> None:
        """Met en évidence le bouton du menu choisi."""
        for numero, bouton in enumerate(self._boutons):
            fond = COULEUR_PRINCIPALE_CLAIRE if numero == position else COULEUR_PRINCIPALE
            bouton.configure(bg=fond)

    @staticmethod
    def _bouton_menu(parent: tk.Misc, texte: str, action: Callable[[], None]) -> tk.Button:
        """Crée un bouton plat pour le menu de gauche."""
        return tk.Button(
            parent,
            text=texte,
            command=action,
            anchor="w",
            padx=20,
            pady=10,
            relief="flat",
            borderwidth=0,
            highlightthickness=0,
            bg=COULEUR_PRINCIPALE,
            fg="white",
            activebackground=COULEUR_PRINCIPALE_CLAIRE,
            activeforeground="white",
            font=(POLICE, 11),
            cursor="hand2",
        )
