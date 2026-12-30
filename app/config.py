"""Configuration chargée depuis les variables d'environnement (.env)."""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

RACINE = Path(__file__).resolve().parent.parent
DOSSIER_DONNEES = RACINE / "data"


def _bool(nom, defaut):
    return os.getenv(nom, str(defaut)).strip().lower() in {"1", "true", "oui", "yes"}


@dataclass
class Config:
    base_de_donnees: str = str(DOSSIER_DONNEES / "assistant.db")
    secret_key: str = field(default="", repr=False)
    admin_identifiant: str = "admin"
    admin_mot_de_passe: str = field(default="", repr=False)
    technicien_identifiant: str = "technicien"
    technicien_mot_de_passe: str = field(default="", repr=False)
    modele_embeddings: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    moteur: str = "auto"  # auto | transformer | tfidf
    seuil_confiance: float = 0.45
    nb_suggestions: int = 3
    limite_active: bool = True
    limite_par_minute: int = 120
    limite_ia_par_minute: int = 30
    limite_connexion_par_minute: int = 10
    duree_session_minutes: int = 480
    donnees_demo: bool = True

    @classmethod
    def depuis_env(cls):
        load_dotenv(RACINE / ".env")
        d = cls()
        chemin = Path(os.getenv("DATABASE_PATH", d.base_de_donnees))
        if not chemin.is_absolute():
            chemin = RACINE / chemin
        return cls(
            base_de_donnees=str(chemin),
            secret_key=os.getenv("SECRET_KEY", ""),
            admin_identifiant=os.getenv("ADMIN_USERNAME", d.admin_identifiant),
            admin_mot_de_passe=os.getenv("ADMIN_PASSWORD", ""),
            technicien_identifiant=os.getenv("TECH_USERNAME", d.technicien_identifiant),
            technicien_mot_de_passe=os.getenv("TECH_PASSWORD", ""),
            modele_embeddings=os.getenv("EMBEDDING_MODEL", d.modele_embeddings),
            moteur=os.getenv("AI_ENGINE", d.moteur),
            seuil_confiance=float(os.getenv("CONFIDENCE_THRESHOLD", d.seuil_confiance)),
            limite_active=_bool("RATE_LIMIT_ENABLED", True),
            limite_par_minute=int(os.getenv("RATE_LIMIT_PER_MINUTE", d.limite_par_minute)),
            limite_ia_par_minute=int(os.getenv("RATE_LIMIT_AI_PER_MINUTE", d.limite_ia_par_minute)),
            limite_connexion_par_minute=int(
                os.getenv("RATE_LIMIT_LOGIN_PER_MINUTE", d.limite_connexion_par_minute)
            ),
            donnees_demo=_bool("DEMO_DATA", True),
        )
