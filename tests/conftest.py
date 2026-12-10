"""Fixtures pytest partagées par tous les fichiers de tests.

Une fixture est une fonction qui prépare un objet pour les tests. pytest
l'appelle automatiquement quand un test la demande en paramètre. Chaque test
reçoit un objet neuf : les tests restent indépendants les uns des autres (EC9).
"""

from datetime import date

import pytest

from kampusbank.domaine.utilisateur import User
from kampusbank.service.hachage import HacheurMotDePasse


@pytest.fixture
def hacheur() -> HacheurMotDePasse:
    """Hacheur bcrypt avec un coût minimal (4) pour que les tests soient rapides."""
    return HacheurMotDePasse(cout=4)


@pytest.fixture
def client() -> User:
    """Un client valide, prêt à l'emploi."""
    return User(
        id=1,
        nom="Martin",
        prenom="Alice",
        email="alice.martin@example.com",
        telephone="0612345678",
        adresse="10 rue des Lilas, 75011 Paris",
        date_naissance=date(2000, 5, 17),
        mot_de_passe_hash="$2b$04$hachage-factice-pour-les-tests",
    )
