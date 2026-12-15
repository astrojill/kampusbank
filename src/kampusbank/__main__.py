"""Point d'entrée : ``python -m kampusbank`` lance l'application.

On peut indiquer un autre fichier de configuration :
``python -m kampusbank chemin/vers/kampusbank.toml``
"""

import sys

from kampusbank.assemblage import construire_application
from kampusbank.config.configuration import NOM_FICHIER_PAR_DEFAUT, charger_configuration
from kampusbank.domaine.exceptions import KampusBankError
from kampusbank.ihm.controleurs.authentification import ControleurAuthentification
from kampusbank.ihm.fenetre import FenetrePrincipale


def main() -> None:
    """Lit la configuration, assemble l'application et ouvre la fenêtre."""
    chemin_config = sys.argv[1] if len(sys.argv) > 1 else NOM_FICHIER_PAR_DEFAUT
    try:
        application = construire_application(charger_configuration(chemin_config))
    except KampusBankError as erreur:
        print(f"Impossible de démarrer KampusBank : {erreur}", file=sys.stderr)
        sys.exit(1)

    fenetre = FenetrePrincipale()
    ControleurAuthentification(fenetre, application).afficher_connexion()
    fenetre.mainloop()


if __name__ == "__main__":
    main()
