"""Schémas de validation des requêtes."""

from typing import Annotated, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

Equipement = Literal["ordinateur", "imprimante", "smartphone", "peripherique", "autre"]
Systeme = Literal["windows", "macos", "linux", "android", "ios", "autre"]
Priorite = Literal["basse", "moyenne", "haute", "critique"]
Role = Literal["technicien", "administrateur"]
Visibilite = Literal["public", "interne"]
StatutTicket = Literal["ouvert", "en_cours", "resolu"]


def Texte(mini, maxi):
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=mini, max_length=maxi)]


Description = Texte(5, 2000)
Code = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[a-z][a-z0-9_]{1,29}$")]
Etape = Texte(3, 500)


def _contient_lettres(v):
    if v is not None and sum(c.isalpha() for c in v) < 3:
        raise ValueError("Le texte doit contenir au moins quelques lettres.")
    return v


class Modele(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ConnexionIn(Modele):
    identifiant: Texte(1, 50)
    mot_de_passe: str = Field(min_length=1, max_length=128)


# Systèmes admis par appareil. « autre » signifie « je ne sais pas » et reste toujours admis.
# Pour les appareils absents (imprimante, périphérique…), le système est celui de l'appareil relié.
SYSTEMES_PAR_EQUIPEMENT = {
    "ordinateur": {"windows", "macos", "linux"},
    "smartphone": {"android", "ios"},
}


def _verifier_compatibilite(equipement, systeme):
    admis = SYSTEMES_PAR_EQUIPEMENT.get(equipement)
    if admis and systeme and systeme != "autre" and systeme not in admis:
        raise ValueError(f"Le système « {systeme} » ne correspond pas à l'appareil « {equipement} ».")


class IncidentIn(Modele):
    equipement: Equipement = Field(examples=["ordinateur"])
    systeme: Systeme = Field("autre", examples=["windows"], description="« autre » : système inconnu")
    message_erreur: Texte(0, 500) = ""
    description: Description = Field(examples=["Impossible de me connecter au Wi-Fi du bureau"])

    _v = field_validator("description")(_contient_lettres)

    @model_validator(mode="after")
    def _compatible(self):
        _verifier_compatibilite(self.equipement, self.systeme)
        return self


class RechercheIn(Modele):
    incident_id: Optional[int] = Field(None, ge=1, description="Incident à traiter")
    texte: Optional[Description] = Field(None, description="Recherche libre, sans incident")
    equipement: Optional[Equipement] = None
    systeme: Optional[Systeme] = None

    _v = field_validator("texte")(_contient_lettres)

    @model_validator(mode="after")
    def _un_seul(self):
        if (self.incident_id is None) == (self.texte is None):
            raise ValueError("Fournissez soit incident_id, soit texte.")
        _verifier_compatibilite(self.equipement, self.systeme)
        return self


class FeedbackIn(Modele):
    incident_id: int = Field(ge=1)
    article_id: int = Field(ge=1)
    resolu: bool
    note: Optional[int] = Field(None, ge=1, le=5, description="Utilité de 1 à 5")
    obsolete: bool = False
    commentaire: Texte(0, 1000) = ""
    etapes_suivies: Optional[int] = Field(None, ge=0, le=50)


class EscaladeIn(Modele):
    commentaire: Texte(0, 1000) = ""


class TicketMaj(Modele):
    statut: Optional[StatutTicket] = None
    priorite: Optional[Priorite] = None
    resolution: Optional[Texte(0, 2000)] = None


class ArticleIn(Modele):
    titre: Texte(5, 150)
    categorie: Code
    resume: Texte(10, 1000)
    mots_cles: Texte(0, 500) = ""
    etapes: list[Etape] = Field(min_length=1, max_length=15)
    equipements: list[Equipement] = []
    systemes: list[Systeme] = []
    visibilite: Visibilite = "public"


class ArticleMaj(Modele):
    titre: Optional[Texte(5, 150)] = None
    categorie: Optional[Code] = None
    resume: Optional[Texte(10, 1000)] = None
    mots_cles: Optional[Texte(0, 500)] = None
    etapes: Optional[list[Etape]] = Field(None, min_length=1, max_length=15)
    equipements: Optional[list[Equipement]] = None
    systemes: Optional[list[Systeme]] = None
    visibilite: Optional[Visibilite] = None
    actif: Optional[bool] = None


class CategorieIn(Modele):
    code: Code
    libelle: Texte(2, 80)
    description: Texte(0, 300) = ""
    priorite_defaut: Priorite = "moyenne"


class CategorieMaj(Modele):
    libelle: Optional[Texte(2, 80)] = None
    description: Optional[Texte(0, 300)] = None
    priorite_defaut: Optional[Priorite] = None
    actif: Optional[bool] = None


class CompteIn(Modele):
    identifiant: Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, pattern=r"^[a-zA-Z0-9._-]{3,50}$")]
    nom: Texte(2, 80)
    mot_de_passe: str = Field(min_length=8, max_length=128)
    role: Role = "technicien"


class CompteMaj(Modele):
    nom: Optional[Texte(2, 80)] = None
    mot_de_passe: Optional[str] = Field(None, min_length=8, max_length=128)
    role: Optional[Role] = None
    actif: Optional[bool] = None
