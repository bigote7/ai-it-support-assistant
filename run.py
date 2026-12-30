"""Lance l'application : python run.py"""

import os
import secrets
from pathlib import Path

RACINE = Path(__file__).resolve().parent


def preparer_env():
    """Au premier lancement, crée .env avec des secrets aléatoires."""
    env = RACINE / ".env"
    if env.exists():
        return
    valeurs = {"SECRET_KEY": secrets.token_urlsafe(48), "ADMIN_PASSWORD": secrets.token_urlsafe(9),
               "TECH_PASSWORD": secrets.token_urlsafe(9)}
    lignes = []
    for ligne in (RACINE / ".env.example").read_text("utf-8").splitlines():
        cle = ligne.split("=")[0]
        lignes.append(f"{cle}={valeurs[cle]}" if cle in valeurs else ligne)
    env.write_text("\n".join(lignes) + "\n", "utf-8")
    print("Fichier .env créé. Les mots de passe des comptes admin et technicien s'y trouvent.")


if __name__ == "__main__":
    import uvicorn

    from app.config import Config
    from app.main import creer_application

    preparer_env()
    config = Config.depuis_env()
    port = int(os.getenv("PORT", "8012"))
    app = creer_application(config)
    print(f"\nInterface : http://127.0.0.1:{port}\nAPI       : http://127.0.0.1:{port}/docs\n")
    uvicorn.run(app, host="127.0.0.1", port=port, access_log=False)
