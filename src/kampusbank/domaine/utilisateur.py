"""Classe User : un utilisateur de KampusBank (client ou administrateur)."""

from datetime import date, datetime, timedelta

from kampusbank.domaine.validation import (
    valider_date_naissance,
    valider_email,
    valider_telephone,
    valider_texte_obligatoire,
)


class User:
    """Un utilisateur de la banque : client ou administrateur.

    Encapsulation (EC3) : les attributs sont "privés" (préfixe ``_``) et lus par
    des propriétés. Les informations modifiables passent par des setters qui
    appellent le module de validation (EC5) : on ne peut donc jamais mettre un
    email ou un téléphone invalide dans un User, ni à la création, ni plus tard.

    Le mot de passe n'est JAMAIS stocké en clair : l'objet ne connaît que son
    hachage bcrypt (RG1). Le hachage est fait par le service, avant de créer
    l'objet.

    RG3 : l'utilisateur retient son nombre d'échecs de connexion consécutifs et,
    s'il est bloqué, la date de fin du blocage.
    """

    def __init__(
        self,
        id: int,
        nom: str,
        prenom: str,
        email: str,
        telephone: str,
        adresse: str,
        date_naissance: date,
        mot_de_passe_hash: str,
        admin: bool = False,
        echecs_connexion: int = 0,
        bloque_jusqu_a: datetime | None = None,
    ) -> None:
        self._id = id
        self._admin = admin
        self._echecs_connexion = echecs_connexion
        self._bloque_jusqu_a = bloque_jusqu_a
        self._mot_de_passe_hash = valider_texte_obligatoire(mot_de_passe_hash, "mot de passe")
        # Les affectations ci-dessous passent par les setters, donc par la validation.
        self.nom = nom
        self.prenom = prenom
        self.email = email
        self.telephone = telephone
        self.adresse = adresse
        self.date_naissance = date_naissance

    # --- Attributs en lecture seule ------------------------------------------

    @property
    def id(self) -> int:
        """Identifiant unique de l'utilisateur."""
        return self._id

    @property
    def admin(self) -> bool:
        """Vrai si l'utilisateur est administrateur."""
        return self._admin

    @property
    def mot_de_passe_hash(self) -> str:
        """Hachage bcrypt du mot de passe (jamais le mot de passe en clair)."""
        return self._mot_de_passe_hash

    @property
    def echecs_connexion(self) -> int:
        """RG3 : nombre d'échecs de connexion consécutifs."""
        return self._echecs_connexion

    @property
    def bloque_jusqu_a(self) -> datetime | None:
        """RG3 : date de fin du blocage, ou None si l'utilisateur n'a jamais été bloqué."""
        return self._bloque_jusqu_a

    @property
    def nom_complet(self) -> str:
        """Prénom et nom, pour l'affichage."""
        return f"{self._prenom} {self._nom}"

    # --- Attributs modifiables (avec validation) -----------------------------

    @property
    def nom(self) -> str:
        """Nom de famille."""
        return self._nom

    @nom.setter
    def nom(self, valeur: str) -> None:
        self._nom = valider_texte_obligatoire(valeur, "nom")

    @property
    def prenom(self) -> str:
        """Prénom."""
        return self._prenom

    @prenom.setter
    def prenom(self, valeur: str) -> None:
        self._prenom = valider_texte_obligatoire(valeur, "prénom")

    @property
    def email(self) -> str:
        """Adresse email (en minuscules), sert d'identifiant de connexion."""
        return self._email

    @email.setter
    def email(self, valeur: str) -> None:
        self._email = valider_email(valeur)

    @property
    def telephone(self) -> str:
        """Numéro de téléphone (10 chiffres)."""
        return self._telephone

    @telephone.setter
    def telephone(self, valeur: str) -> None:
        self._telephone = valider_telephone(valeur)

    @property
    def adresse(self) -> str:
        """Adresse postale."""
        return self._adresse

    @adresse.setter
    def adresse(self, valeur: str) -> None:
        self._adresse = valider_texte_obligatoire(valeur, "adresse")

    @property
    def date_naissance(self) -> date:
        """Date de naissance."""
        return self._date_naissance

    @date_naissance.setter
    def date_naissance(self, valeur: date) -> None:
        self._date_naissance = valider_date_naissance(valeur)

    # --- Méthodes ------------------------------------------------------------

    def est_bloque(self, maintenant: datetime) -> bool:
        """RG3 : renvoie True si l'utilisateur est encore bloqué à l'instant donné."""
        return self._bloque_jusqu_a is not None and maintenant < self._bloque_jusqu_a

    def enregistrer_echec_connexion(
        self, maintenant: datetime, max_echecs: int, duree_blocage: timedelta
    ) -> None:
        """RG3 : compte un échec de connexion et bloque l'utilisateur au seuil.

        Le seuil et la durée viennent de la configuration (EC7). Au moment du
        blocage, le compteur repart à 0 : après le blocage, l'utilisateur a de
        nouveau droit à ``max_echecs`` essais.
        """
        self._echecs_connexion += 1
        if self._echecs_connexion >= max_echecs:
            self._bloque_jusqu_a = maintenant + duree_blocage
            self._echecs_connexion = 0

    def reinitialiser_echecs_connexion(self) -> None:
        """RG3 : après une connexion réussie, les échecs sont oubliés."""
        self._echecs_connexion = 0
        self._bloque_jusqu_a = None

    def changer_mot_de_passe_hash(self, nouveau_hash: str) -> None:
        """Remplace le hachage du mot de passe (le hachage est fait par le service)."""
        self._mot_de_passe_hash = valider_texte_obligatoire(nouveau_hash, "mot de passe")

    def __repr__(self) -> str:
        """Représentation lisible pour le débogage (sans le hachage du mot de passe)."""
        role = "admin" if self._admin else "client"
        return f"User(id={self._id}, email={self._email!r}, role={role})"
