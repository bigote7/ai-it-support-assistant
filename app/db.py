"""Accès à la base SQLite."""

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS comptes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    identifiant TEXT UNIQUE NOT NULL,
    nom TEXT NOT NULL,
    empreinte TEXT NOT NULL,
    role TEXT NOT NULL,
    actif INTEGER NOT NULL DEFAULT 1,
    cree_le TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS categories (
    code TEXT PRIMARY KEY,
    libelle TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    priorite_defaut TEXT NOT NULL DEFAULT 'moyenne',
    actif INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS articles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reference TEXT UNIQUE NOT NULL,
    titre TEXT NOT NULL,
    categorie TEXT NOT NULL,
    resume TEXT NOT NULL,
    mots_cles TEXT NOT NULL DEFAULT '',
    etapes TEXT NOT NULL,
    equipements TEXT NOT NULL DEFAULT '[]',
    systemes TEXT NOT NULL DEFAULT '[]',
    visibilite TEXT NOT NULL DEFAULT 'public',
    actif INTEGER NOT NULL DEFAULT 1,
    version INTEGER NOT NULL DEFAULT 1,
    auteur TEXT NOT NULL DEFAULT 'systeme',
    cree_le TEXT NOT NULL,
    modifie_le TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS incidents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    proprietaire TEXT NOT NULL,
    equipement TEXT NOT NULL,
    systeme TEXT NOT NULL,
    message_erreur TEXT NOT NULL DEFAULT '',
    description TEXT NOT NULL,
    categorie TEXT NOT NULL,
    confiance_categorie REAL NOT NULL DEFAULT 0,
    priorite TEXT NOT NULL,
    raison_priorite TEXT NOT NULL DEFAULT '',
    statut TEXT NOT NULL DEFAULT 'nouveau',
    confiance REAL,
    suggestions TEXT NOT NULL DEFAULT '[]',
    erreur_modele INTEGER NOT NULL DEFAULT 0,
    cree_le TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS feedbacks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_id INTEGER NOT NULL REFERENCES incidents(id),
    article_id INTEGER NOT NULL REFERENCES articles(id),
    resolu INTEGER NOT NULL,
    note INTEGER,
    obsolete INTEGER NOT NULL DEFAULT 0,
    commentaire TEXT NOT NULL DEFAULT '',
    etapes_suivies INTEGER,
    traite INTEGER NOT NULL DEFAULT 0,
    cree_le TEXT NOT NULL,
    UNIQUE (incident_id, article_id)
);
CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_id INTEGER UNIQUE NOT NULL REFERENCES incidents(id),
    motif TEXT NOT NULL,
    commentaire TEXT NOT NULL DEFAULT '',
    priorite TEXT NOT NULL,
    statut TEXT NOT NULL DEFAULT 'ouvert',
    assigne_a TEXT,
    resolution TEXT NOT NULL DEFAULT '',
    cree_le TEXT NOT NULL,
    modifie_le TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS journal (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    requete_id TEXT NOT NULL,
    horodatage TEXT NOT NULL,
    methode TEXT NOT NULL,
    chemin TEXT NOT NULL,
    statut INTEGER NOT NULL,
    duree_ms REAL NOT NULL,
    acteur TEXT NOT NULL,
    role TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_incidents_prop ON incidents(proprietaire);
"""

CHAMPS_JSON = {"etapes", "equipements", "systemes", "suggestions"}
CHAMPS_BOOL = {"actif", "resolu", "obsolete", "traite", "erreur_modele"}


def maintenant():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _vers_dict(ligne):
    d = dict(ligne)
    for k, v in d.items():
        if k in CHAMPS_JSON and isinstance(v, str):
            d[k] = json.loads(v)
        elif k in CHAMPS_BOOL:
            d[k] = bool(v)
    return d


class Connexion:
    def __init__(self, cx):
        self.cx = cx

    def tous(self, sql, *params):
        return [_vers_dict(l) for l in self.cx.execute(sql, params).fetchall()]

    def un(self, sql, *params):
        l = self.cx.execute(sql, params).fetchone()
        return _vers_dict(l) if l else None

    def valeur(self, sql, *params):
        return self.cx.execute(sql, params).fetchone()[0]

    def executer(self, sql, *params):
        return self.cx.execute(sql, params)

    @staticmethod
    def _prep(v):
        if isinstance(v, (list, dict)):
            return json.dumps(v, ensure_ascii=False)
        return int(v) if isinstance(v, bool) else v

    def inserer(self, table, **champs):
        cols = ", ".join(champs)
        marques = ", ".join("?" * len(champs))
        cur = self.cx.execute(f"INSERT INTO {table} ({cols}) VALUES ({marques})",
                              [self._prep(v) for v in champs.values()])
        return cur.lastrowid

    def modifier(self, table, cle, identifiant, **champs):
        if not champs:
            return
        affect = ", ".join(f"{c} = ?" for c in champs)
        self.cx.execute(f"UPDATE {table} SET {affect} WHERE {cle} = ?",
                        [self._prep(v) for v in champs.values()] + [identifiant])


class Base:
    def __init__(self, chemin):
        self.chemin = chemin
        Path(chemin).parent.mkdir(parents=True, exist_ok=True)
        with self.connexion() as c:
            c.cx.execute("PRAGMA journal_mode=WAL")
            c.cx.executescript(SCHEMA)

    @contextmanager
    def connexion(self):
        cx = sqlite3.connect(self.chemin, timeout=15)
        cx.row_factory = sqlite3.Row
        cx.execute("PRAGMA foreign_keys=ON")
        try:
            yield Connexion(cx)
            cx.commit()
        except Exception:
            cx.rollback()
            raise
        finally:
            cx.close()
