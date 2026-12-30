"""Hachage des mots de passe, jetons signés, limitation de débit et masquage des secrets."""

import base64
import hashlib
import hmac
import json
import re
import secrets
import threading
import time
from collections import defaultdict, deque

ITERATIONS = 200_000


def hacher_mot_de_passe(mot_de_passe: str) -> str:
    sel = secrets.token_hex(16)
    empreinte = hashlib.pbkdf2_hmac("sha256", mot_de_passe.encode(), sel.encode(), ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${sel}${empreinte.hex()}"


def verifier_mot_de_passe(mot_de_passe: str, stocke: str) -> bool:
    try:
        _, iterations, sel, attendu = stocke.split("$")
        empreinte = hashlib.pbkdf2_hmac(
            "sha256", mot_de_passe.encode(), sel.encode(), int(iterations)
        )
    except (ValueError, AttributeError):
        return False
    return hmac.compare_digest(empreinte.hex(), attendu)


def _b64(donnees: bytes) -> str:
    return base64.urlsafe_b64encode(donnees).decode().rstrip("=")


def _deb64(texte: str) -> bytes:
    return base64.urlsafe_b64decode(texte + "=" * (-len(texte) % 4))


def creer_jeton(charge: dict, secret: str, duree_secondes: int) -> str:
    corps = _b64(json.dumps({**charge, "exp": int(time.time()) + duree_secondes}).encode())
    signature = _b64(hmac.new(secret.encode(), corps.encode(), hashlib.sha256).digest())
    return f"{corps}.{signature}"


def lire_jeton(jeton: str, secret: str):
    try:
        corps, signature = jeton.split(".")
        attendue = _b64(hmac.new(secret.encode(), corps.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(signature.encode(), attendue.encode()):
            return None
        charge = json.loads(_deb64(corps))
    except (ValueError, TypeError):
        return None
    if charge.get("exp", 0) < time.time():
        return None
    return charge


class LimiteurDebit:
    """Fenêtre glissante d'une minute, en mémoire."""

    def __init__(self, actif=True, fenetre=60):
        self.actif = actif
        self.fenetre = fenetre
        self._appels = defaultdict(deque)
        self._verrou = threading.Lock()

    def autoriser(self, cle: str, limite: int):
        """Retourne 0 si l'appel est accepté, sinon le nombre de secondes à attendre."""
        if not self.actif:
            return 0
        maintenant = time.monotonic()
        with self._verrou:
            if len(self._appels) > 10_000:
                self._appels = defaultdict(
                    deque,
                    {k: v for k, v in self._appels.items() if v and maintenant - v[-1] < self.fenetre},
                )
            file = self._appels[cle]
            while file and maintenant - file[0] >= self.fenetre:
                file.popleft()
            if len(file) >= limite:
                return max(1, int(self.fenetre - (maintenant - file[0])) + 1)
            file.append(maintenant)
            return 0


MASQUE = "[MASQUÉ]"
_MOTIFS_SECRETS = [
    # « mot de passe : xxx », « password=xxx », « mdp est xxx »
    re.compile(
        r"(?i)((?:mot\s*de\s*passe|mdp|password|passwd|pwd|code\s*pin|pin|token|jeton|"
        r"api[_ -]?key|cl[ée]\s*api|secret)\s*(?:[:=]|=>)\s*)(\S+)"
    ),
    re.compile(r"(?i)((?:mot\s*de\s*passe|mdp|password|code\s*pin)\s+(?:est|c'est|is)\s*[:=]?\s*)(?=\S*[\d@#$%&*])(\S+)"),
    re.compile(r"(?i)(bearer\s+)([A-Za-z0-9._\-]{10,})"),
    re.compile(r"()(\b(?:sk|ghp|xox[bp])[-_][A-Za-z0-9_\-]{12,})"),
    re.compile(r"()(\b(?:\d[ -]?){15}\d\b)"),
]


def masquer_secrets(texte: str):
    """Remplace les secrets saisis par erreur. Retourne (texte, masquage_effectue)."""
    if not texte:
        return texte, False
    resultat = texte
    for motif in _MOTIFS_SECRETS:
        resultat = motif.sub(lambda m: m.group(1) + MASQUE, resultat)
    return resultat, resultat != texte
