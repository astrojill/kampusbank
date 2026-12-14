"""Horloge : d'où les services obtiennent la date et l'heure actuelles."""

from collections.abc import Callable
from datetime import datetime

# Une horloge est une fonction sans paramètre qui renvoie la date et l'heure
# actuelles. En vrai, c'est datetime.now ; dans les tests, une fausse horloge
# permet de fixer l'heure ou de "faire avancer le temps" (par exemple pour
# tester le blocage de 15 minutes de la RG3).
Horloge = Callable[[], datetime]
