"use strict";
/* Guides pratiques et écrans de gestion (Tailwind). S'appuie sur les outils de app.js. */

/* ---------- Icônes SVG locales ---------- */
const ICONES = {
  wifi: '<path d="M12 20h.01M2 8.82a15 15 0 0 1 20 0M5 12.86a10 10 0 0 1 14 0M8.5 16.43a5 5 0 0 1 7 0"/>',
  imprimante: '<path d="M6 9V3h12v6M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="7" rx="1"/>',
  mail: '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-10 6L2 7"/>',
  ecran: '<rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/>',
  appli: '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M9 21V9"/>',
  clavier: '<rect x="2" y="5" width="20" height="14" rx="2"/><path d="M6 9h.01M10 9h.01M14 9h.01M18 9h.01M8 13h.01M12 13h.01M16 13h.01M7 16h10"/>',
  bouclier: '<path d="M20 13c0 5-3.5 7.5-8 9-4.5-1.5-8-4-8-9V6l8-3 8 3z"/><path d="m9 12 2 2 4-4"/>',
  livre: '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20V2H6.5A2.5 2.5 0 0 0 4 4.5zM4 19.5A2.5 2.5 0 0 0 6.5 22H20v-5"/>',
  loupe: '<circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/>',
  x: '<path d="M18 6 6 18M6 6l12 12"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  check: '<path d="M20 6 9 17l-5-5"/>',
  droite: '<path d="M5 12h14M13 6l6 6-6 6"/>',
  gauche: '<path d="M19 12H5M11 18l-6-6 6-6"/>',
  haut: '<path d="m18 15-6-6-6 6"/>',
  bas: '<path d="m6 9 6 6 6-6"/>',
  liste: '<path d="M10 6h11M10 12h11M10 18h11M3 6l1 1 2-2M3 12l1 1 2-2M3 18l1 1 2-2"/>',
  grille: '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
  lignes: '<path d="M3 6h18M3 12h18M3 18h18"/>',
  crayon: '<path d="M17 3a2.85 2.85 0 0 1 4 4L7.5 20.5 2 22l1.5-5.5z"/>',
  corbeille: '<path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6M10 11v6M14 11v6"/>',
  oeil: '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
  oeilBarre: '<path d="M9.9 4.24A9 9 0 0 1 12 4c6.5 0 10 8 10 8a18 18 0 0 1-2.16 3.19M6.6 6.6A18 18 0 0 0 2 12s3.5 8 10 8a9.7 9.7 0 0 0 5.4-1.6M2 2l20 20M14.12 14.12a3 3 0 0 1-4.24-4.24"/>',
  copier: '<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
  globe: '<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15 15 0 0 1 0 20 15 15 0 0 1 0-20"/>',
  cadenas: '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
  alerte: '<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0zM12 9v4M12 17h.01"/>',
  etoile: '<path d="m12 2 3.1 6.3 6.9 1-5 4.9 1.2 6.8L12 17.8 5.8 21 7 14.2 2 9.3l6.9-1z"/>',
  power: '<path d="M12 2v10M18.4 6.6a9 9 0 1 1-12.8 0"/>',
  mobile: '<rect x="6" y="2" width="12" height="20" rx="2"/><path d="M12 18h.01"/>',
  aide: '<circle cx="12" cy="12" r="10"/><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3M12 17h.01"/>',
  casque: '<path d="M3 14v-2a9 9 0 0 1 18 0v2M21 16a2 2 0 0 1-2 2h-1v-6h1a2 2 0 0 1 2 2zM3 16a2 2 0 0 0 2 2h1v-6H5a2 2 0 0 0-2 2z"/>',
  etiquette: '<path d="M12.6 2.6A2 2 0 0 0 11.2 2H4a2 2 0 0 0-2 2v7.2a2 2 0 0 0 .6 1.4l8.7 8.7a2.4 2.4 0 0 0 3.4 0l6.6-6.6a2.4 2.4 0 0 0 0-3.4z"/><path d="M7.5 7.5h.01"/>',
  poignee: '<path d="M9 5h.01M9 12h.01M9 19h.01M15 5h.01M15 12h.01M15 19h.01" stroke-width="3"/>',
  charge: '<path d="M21 12a9 9 0 1 1-6.2-8.56"/>',
  personne: '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
  calendrier: '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
  couches: '<path d="m12 2 10 5-10 5L2 7zM2 17l10 5 10-5M2 12l10 5 10-5"/>',
};
const ico = (n, cls = "size-5") => `<svg class="${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONES[n] || ICONES.livre}</svg>`;

const THEMES = {
  reseau: ["wifi", "bg-sky-50 text-sky-700 ring-sky-600/15"],
  impression: ["imprimante", "bg-violet-50 text-violet-700 ring-violet-600/15"],
  messagerie: ["mail", "bg-amber-50 text-amber-800 ring-amber-600/20"],
  systeme: ["ecran", "bg-indigo-50 text-indigo-700 ring-indigo-600/15"],
  logiciel: ["appli", "bg-brand-50 text-brand-800 ring-brand-600/20"],
  materiel: ["clavier", "bg-orange-50 text-orange-800 ring-orange-600/20"],
  acces: ["bouclier", "bg-rose-50 text-rose-700 ring-rose-600/15"],
};
const theme = (c) => THEMES[c] || ["livre", "bg-slate-100 text-slate-700 ring-slate-500/15"];
const pastille = (c, taille = "size-10", i = "size-5") => `<span class="grid ${taille} shrink-0 place-items-center rounded-xl ring-1 ring-inset ${theme(c)[1]}">${ico(theme(c)[0], i)}</span>`;
const ICO_EQUIP = { ordinateur: "ecran", imprimante: "imprimante", smartphone: "mobile", peripherique: "clavier", autre: "aide" };
const SYS_GESTION = { ...SYSTEMES, autre: "Autre" };
const TONS = {
  vert: "bg-emerald-50 text-emerald-800 ring-emerald-600/20",
  gris: "bg-slate-100 text-slate-700 ring-slate-500/20",
  ambre: "bg-amber-50 text-amber-900 ring-amber-600/25",
  bleu: "bg-blue-50 text-blue-800 ring-blue-600/20",
  rouge: "bg-rose-50 text-rose-800 ring-rose-600/20",
};
const etiquette = (ton, html) => `<span class="ui-badge ${TONS[ton]}">${html}</span>`;
const TON_PRIO = { basse: "vert", moyenne: "bleu", haute: "ambre", critique: "rouge" };
const jour = (d) => new Date(d).toLocaleDateString("fr-FR", { day: "numeric", month: "long", year: "numeric" });
const sansAccent = (x) => x.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
const correspond = (a, q) => { const t = sansAccent(`${a.reference} ${a.titre} ${a.resume} ${a.mots_cles} ${a.categorie_libelle}`); return sansAccent(q).split(/\s+/).filter(Boolean).every((m) => t.includes(m)); };

/* ---------- Composants communs ---------- */
let gardeFermeture = null;
function ouvrirUI(html, largeur = "w-[min(max(42rem,50vw),calc(100vw-1.5rem))]") {
  gardeFermeture = null;
  modale.className = `ui ${largeur}`;
  modale.setAttribute("aria-labelledby", "ui-titre");
  modale.innerHTML = `<div class="flex max-h-[calc(100dvh-1.5rem)] animate-apparait flex-col overflow-hidden rounded-2xl bg-white shadow-modale ring-1 ring-black/5">${html}</div>`;
  $$("[data-fermer]", modale).forEach((b) => (b.onclick = fermerUI));
  if (!modale.open) modale.showModal();
}
function fermerUI() { if (!gardeFermeture || gardeFermeture()) modale.close(); }
modale.addEventListener("cancel", (e) => { if (gardeFermeture && !gardeFermeture()) e.preventDefault(); });
modale.addEventListener("close", () => { if (!modale.open) { gardeFermeture = null; modale.className = ""; modale.removeAttribute("aria-labelledby"); } });

const btnFermer = (sombre) => `<button type="button" data-fermer aria-label="Fermer" class="ui-icone-btn ${sombre ? "text-white/80 hover:bg-white/10 hover:text-white" : ""}">${ico("x")}</button>`;
const enteteUI = (icone, titre, sous) => `<div class="flex items-start gap-3 border-b border-slate-200 bg-linear-to-r from-brand-50/80 to-white px-4 py-3 sm:px-6">
  <span class="hidden size-10 shrink-0 place-items-center rounded-xl bg-linear-to-br from-brand-600 to-foret-800 text-white shadow-md shadow-brand-900/20 sm:grid">${ico(icone, "size-6")}</span>
  <div class="min-w-0 flex-1"><h2 id="ui-titre" class="text-xl font-bold tracking-tight text-slate-900">${esc(titre)}</h2><p class="text-slate-600">${esc(sous)}</p></div>${btnFermer()}</div>`;
const piedUI = (libelle, extra = "") => `<div class="border-t border-slate-200 bg-slate-50/80 px-4 py-3 sm:px-6">
  <div data-erreur-form role="alert" hidden class="mb-3 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-rose-800"></div>
  <div data-abandon hidden class="mb-3 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-amber-900">
    <span class="font-medium">Vos modifications ne sont pas enregistrées.</span>
    <span class="flex gap-2"><button type="button" class="ui-btn ui-btn-sec" data-rester>Continuer</button><button type="button" class="ui-btn ui-btn-danger" data-quitter>Abandonner</button></span></div>
  <div class="flex flex-wrap items-center justify-end gap-3">${extra}<button type="button" class="ui-btn ui-btn-sec" data-fermer>Annuler</button>
  <button type="submit" class="ui-btn ui-btn-prim">${ico("check")}<span>${libelle}</span></button></div></div>`;

const champ = (nom, lib, ctrl, { aide = "", max = 0, requis = false } = {}) => `<div>
  <div class="flex items-baseline justify-between gap-2"><label class="ui-label" for="f-${nom}">${lib}${requis ? ' <span class="text-rose-700" aria-hidden="true">*</span>' : ""}</label>
  ${max ? `<span class="text-sm text-slate-600 tabular-nums" data-compte="${nom}" data-max="${max}"></span>` : ""}</div>
  ${ctrl}${aide ? `<p class="ui-aide" id="a-${nom}">${aide}</p>` : ""}<p class="ui-erreur" id="e-${nom}"></p></div>`;
const attrs = (nom, aide) => `id="f-${nom}" name="${nom}" aria-describedby="${aide ? `a-${nom} ` : ""}e-${nom}"`;

const choix = (type, nom, val, coche, contenu, cls = "") => `<label class="ui-choix ${cls}"><input class="sr-only" type="${type}" name="${nom}" value="${esc(val)}" ${coche ? "checked" : ""}>${contenu}</label>`;

function champRecherche(placeholder, grand) {
  return `<div class="relative flex-1"><label for="q" class="sr-only">${placeholder}</label>
  <span class="pointer-events-none absolute inset-y-0 left-4 grid place-items-center text-slate-500">${ico("loupe")}</span>
  <input id="q" type="search" autocomplete="off" placeholder="${placeholder}" class="ui-champ ${grand ? "min-h-12 rounded-xl border-transparent pl-12 pr-12 text-base shadow-xl shadow-black/20" : "pl-12 pr-12"}">
  <button type="button" data-effacer hidden aria-label="Effacer la recherche" class="ui-icone-btn absolute top-1/2 right-1.5 -translate-y-1/2">${ico("x")}</button></div>`;
}
function lierRecherche(racine, fn) {
  const q = $("#q", racine), x = $("[data-effacer]", racine);
  q.oninput = () => { x.hidden = !q.value; fn(); };
  x.onclick = () => { q.value = ""; q.oninput(); q.focus(); };
  return q;
}
const videUI = (icone, titre, texte, actions) => `<div class="ui-carte flex animate-monte flex-col items-center px-6 py-10 text-center">
  <span class="mb-5 grid size-16 place-items-center rounded-2xl bg-brand-50 text-brand-700 ring-8 ring-brand-50/50">${ico(icone, "size-8")}</span>
  <h3 class="text-xl font-semibold text-slate-900">${titre}</h3><p class="mt-2 max-w-md text-slate-600">${texte}</p>
  <div class="mt-6 flex flex-wrap justify-center gap-3">${actions}</div></div>`;

const squelette = `<div class="ui grid gap-5 sm:grid-cols-2 lg:grid-cols-3" role="status" aria-label="Chargement">${'<div class="ui-carte h-56 animate-pulse p-6"><div class="size-12 rounded-xl bg-slate-200"></div><div class="mt-5 h-4 w-3/4 rounded bg-slate-200"></div><div class="mt-3 h-4 w-full rounded bg-slate-100"></div><div class="mt-2 h-4 w-2/3 rounded bg-slate-100"></div></div>'.repeat(6)}</div>`;

async function occupe(btn, fn) {
  const avant = btn.innerHTML;
  btn.disabled = true; btn.setAttribute("aria-busy", "true");
  btn.innerHTML = ico("charge", "size-5 animate-spin") + (btn.textContent.trim() ? "<span>Patientez…</span>" : "");
  try { await fn(); } finally { btn.disabled = false; btn.removeAttribute("aria-busy"); btn.innerHTML = avant; }
}

/* Formulaire : compteurs, validation en ligne, erreurs serveur, garde contre la perte. */
function formulaireUI(lire, valider, enregistrer) {
  const f = $("form", modale), initial = JSON.stringify(lire());
  const errForm = $("[data-erreur-form]", f), abandon = $("[data-abandon]", f);
  const compter = () => $$("[data-compte]", f).forEach((c) => (c.textContent = `${f.elements[c.dataset.compte].value.length}/${c.dataset.max}`));
  compter();
  f.addEventListener("input", (e) => { compter(); abandon.hidden = true; errForm.hidden = true; if (e.target.name) marquer(e.target.name, ""); });
  function marquer(nom, msg) {
    const e = $(`#e-${nom}`, f), c = $(`#f-${nom}`, f);
    if (e) e.textContent = msg;
    if (c) msg ? c.setAttribute("aria-invalid", "true") : c.removeAttribute("aria-invalid");
  }
  gardeFermeture = () => { if (JSON.stringify(lire()) === initial) return true; abandon.hidden = false; $("[data-rester]", f).focus(); return false; };
  $("[data-rester]", f).onclick = () => (abandon.hidden = true);
  $("[data-quitter]", f).onclick = () => modale.close();
  f.onkeydown = (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); f.requestSubmit(); } };
  f.onsubmit = async (e) => {
    e.preventDefault();
    const btn = $("[type=submit]", f);
    if (btn.disabled) return;
    errForm.hidden = true;
    $$(".ui-erreur", f).forEach((x) => marquer(x.id.slice(2), ""));
    const d = lire(), erreurs = Object.entries(valider(d)).filter(([, m]) => m);
    if (erreurs.length) {
      erreurs.forEach(([k, m]) => marquer(k, m));
      errForm.textContent = erreurs.length > 1 ? `${erreurs.length} champs sont à corriger.` : "Un champ est à corriger."; errForm.hidden = false;
      ($(`#f-${erreurs[0][0]}`, f) || $(`#e-${erreurs[0][0]}`, f))?.focus();
      return;
    }
    try { await occupe(btn, () => enregistrer(d)); }
    catch (x) { errForm.textContent = x.message; errForm.hidden = false; }
  };
  return f;
}
const longueur = (v, min, quoi) => (v.length < min ? (v ? `${quoi} doit contenir au moins ${min} caractères.` : `${quoi} est obligatoire.`) : "");

function confirmerUI({ titre, texte, action, fn }) {
  ouvrirUI(`<div class="p-6 sm:p-7"><div class="flex gap-4"><span class="grid size-12 shrink-0 place-items-center rounded-full bg-rose-100 text-rose-700 ring-8 ring-rose-50">${ico("alerte", "size-6")}</span>
    <div><h2 id="ui-titre" class="text-lg font-bold text-slate-900">${esc(titre)}</h2><p class="mt-1 text-slate-600">${esc(texte)}</p></div></div>
    <p data-erreur-form role="alert" hidden class="mt-4 rounded-xl bg-rose-50 px-4 py-3 text-rose-800"></p>
    <div class="mt-7 flex flex-wrap justify-end gap-3"><button type="button" class="ui-btn ui-btn-sec" data-fermer autofocus>Annuler</button><button type="button" class="ui-btn ui-btn-danger" data-ok>${esc(action)}</button></div></div>`, "w-[min(30rem,calc(100vw-1.5rem))]");
  const b = $("[data-ok]", modale);
  b.onclick = () => occupe(b, async () => { await fn(); modale.close(); }).catch((x) => { const e = $("[data-erreur-form]", modale); e.textContent = x.message; e.hidden = false; });
}

/* ---------- Lecture d'un guide ---------- */
function contenuGuide(a, interactif) {
  const cibles = [...(a.equipements || []).map((k) => EQUIPEMENTS[k]), ...(a.systemes || []).map((k) => SYS_GESTION[k])].filter(Boolean);
  return `<p class="leading-relaxed text-slate-700">${esc(a.resume)}</p>
  ${cibles.length ? `<div class="mt-4 flex flex-wrap items-center gap-2"><span class="text-slate-600">Pour :</span>${cibles.map((c) => `<span class="rounded-lg bg-slate-100 px-2.5 py-1 font-medium text-slate-700">${esc(c)}</span>`).join("")}</div>` : ""}
  <div class="mt-5 mb-3 flex flex-wrap items-center justify-between gap-2"><h3 class="text-lg font-bold text-slate-900">Les étapes à suivre</h3>
  ${interactif ? `<span data-progres class="font-medium text-brand-800" aria-live="polite"></span>` : ""}</div>
  ${interactif ? `<div class="mb-4 h-2 overflow-hidden rounded-full bg-slate-100"><div data-barre class="h-full w-0 rounded-full bg-linear-to-r from-brand-500 to-brand-700 transition-all duration-200"></div></div>` : ""}
  <ol class="space-y-2">${a.etapes.map((e, i) => {
    const num = `<span class="grid size-8 shrink-0 place-items-center rounded-full bg-brand-100 font-bold text-brand-800 transition group-has-checked:bg-brand-700 group-has-checked:text-white"><span class="group-has-checked:hidden">${i + 1}</span>${ico("check", "hidden size-5 group-has-checked:block")}</span>`;
    return interactif
      ? `<li><label class="group flex cursor-pointer items-start gap-3 rounded-xl border border-slate-200 bg-white p-3 transition hover:border-brand-400 hover:shadow-carte has-checked:border-brand-200 has-checked:bg-brand-50/60 has-focus-visible:outline-3 has-focus-visible:outline-brand-500"><input type="checkbox" class="sr-only" data-etape>${num}<span class="pt-1 text-base leading-relaxed text-slate-800 group-has-checked:text-slate-600">${esc(e)}</span></label></li>`
      : `<li class="flex items-start gap-3 rounded-xl border border-slate-200 p-3">${num}<span class="pt-1 break-words text-slate-800">${esc(e)}</span></li>`;
  }).join("")}</ol>`;
}

async function voirArticle(id, voisins = []) {
  const a = await api(`/connaissances/${id}`);
  const pos = voisins.indexOf(a.id), support = estSupport();
  ouvrirUI(`<div class="relative shrink-0 overflow-hidden bg-linear-to-br from-foret-900 via-foret-800 to-brand-800 px-5 pt-3 pb-4 text-white sm:px-6">
    <div class="fond-grille pointer-events-none absolute inset-0"></div>
    <div class="relative flex items-start justify-between gap-4"><span class="inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1.5 font-medium ring-1 ring-white/20">${ico(theme(a.categorie)[0], "size-4")}${esc(a.categorie_libelle)}</span>${btnFermer(true)}</div>
    <h2 id="ui-titre" class="relative mt-1 text-xl leading-tight font-bold tracking-tight sm:text-2xl">${esc(a.titre)}</h2>
    <div class="relative mt-2 flex flex-wrap gap-x-5 gap-y-1 text-brand-100"><span class="flex items-center gap-2">${ico("liste", "size-4")}${pluriel(a.etapes.length, "étape", "étapes")}</span>
    <span class="flex items-center gap-2">${ico("calendrier", "size-4")}Mis à jour le ${jour(a.modifie_le)}</span><span>Réf. ${esc(a.reference)}${support ? ` · v${a.version}` : ""}</span></div></div>
  <div class="ui-defile flex-1 overflow-y-auto px-5 py-4 sm:px-6">
    ${support && a.avis?.length ? `<div class="mb-6">${avisUI(a.avis)}</div>` : ""}
    <p class="mb-3 text-slate-600">Touchez une étape pour la cocher quand vous l'avez faite.</p>${contenuGuide(a, true)}</div>
  <div class="flex flex-wrap items-center gap-2 border-t border-slate-200 bg-slate-50 px-4 py-2 sm:px-6">
    ${pos >= 0 && voisins.length > 1 ? `<button type="button" class="ui-icone-btn" data-v="${voisins[pos - 1] ?? ""}" ${pos === 0 ? "disabled" : ""} aria-label="Guide précédent">${ico("gauche")}</button>
    <span class="text-slate-600 tabular-nums">${pos + 1}/${voisins.length}</span>
    <button type="button" class="ui-icone-btn" data-v="${voisins[pos + 1] ?? ""}" ${pos === voisins.length - 1 ? "disabled" : ""} aria-label="Guide suivant">${ico("droite")}</button>` : ""}
    <div class="ml-auto flex flex-wrap gap-2"><button type="button" class="ui-btn ui-btn-sec" data-copier>${ico("copier")}<span aria-live="polite">Copier</span></button>
    ${support ? `<button type="button" class="ui-btn ui-btn-prim" data-modifier>${ico("crayon")}Modifier</button>` : `<a href="#/assistant" data-fermer class="ui-btn ui-btn-prim">${ico("casque")}Besoin d'aide ?</a>`}</div></div>`,
  "w-[min(max(45rem,55vw),calc(100vw-1.5rem))]");
  const cases = $$("[data-etape]", modale);
  const maj = () => {
    const n = cases.filter((c) => c.checked).length;
    $("[data-progres]", modale).textContent = n === cases.length ? "Toutes les étapes sont faites" : `${n} sur ${cases.length} ${n > 1 ? "faites" : "faite"}`;
    $("[data-barre]", modale).style.width = `${(n / cases.length) * 100}%`;
  };
  cases.forEach((c) => (c.onchange = maj)); maj();
  $$("[data-v]", modale).forEach((b) => (b.onclick = () => occupe(b, () => voirArticle(b.dataset.v, voisins)).catch((x) => toast(x.message, true))));
  const cp = $("[data-copier]", modale);
  cp.onclick = async () => {
    const txt = [a.titre, "", ...a.etapes.map((e, i) => `${i + 1}. ${e}`), "", `AssistIT · ${a.reference}`].join("\n");
    try { await navigator.clipboard.writeText(txt); $("span", cp).textContent = "Copié !"; } catch { $("span", cp).textContent = "Copie impossible"; }
    setTimeout(() => { const s = $("span", cp); if (s) s.textContent = "Copier"; }, 2000);
  };
  const m = $("[data-modifier]", modale);
  if (m) m.onclick = () => occupe(m, () => editerArticle(a)).catch((x) => toast(x.message, true));
}
const avisUI = (avis) => `<div class="rounded-2xl border border-amber-200 bg-amber-50 p-4 text-amber-950"><h3 class="flex items-center gap-2 font-semibold">${ico("alerte")}Retours des utilisateurs</h3>
  <ul class="mt-2 space-y-1.5">${avis.map((v) => `<li class="flex flex-wrap items-center gap-2">${v.obsolete ? etiquette("ambre", "Obsolète") : ""}${v.note ? etiquette("gris", `${v.note}/5`) : ""}<span>${esc(v.commentaire || "Sans commentaire")}</span></li>`).join("")}</ul></div>`;

/* ---------- Catalogue public ---------- */
const carteGuide = (a, attr = "") => `<${attr ? "button type=\"button\"" : "div"} ${attr} class="group ui-carte relative flex h-full w-full flex-col overflow-hidden p-4 text-left transition duration-200 hover:-translate-y-1 hover:border-brand-300 hover:shadow-flottant">
  <span class="absolute inset-x-0 top-0 h-1 origin-left scale-x-0 bg-linear-to-r from-brand-500 to-foret-700 transition duration-200 group-hover:scale-x-100"></span>
  <span class="flex items-center gap-3">${pastille(a.categorie)}<span class="font-medium text-slate-600">${esc(a.categorie_libelle)}</span></span>
  <span class="mt-3 text-lg leading-snug font-bold text-slate-900 group-hover:text-brand-800">${esc(a.titre)}</span>
  <span class="mt-1.5 mb-3 line-clamp-2 text-base text-slate-600">${esc(a.resume)}</span>
  <span class="mt-auto flex items-center justify-between border-t border-slate-100 pt-3"><span class="flex items-center gap-2 text-slate-600">${ico("liste")}${pluriel(a.etapes.length, "étape", "étapes")}</span>
  <span class="flex items-center gap-1.5 font-semibold text-brand-700">Lire ${ico("droite", "size-5 transition duration-200 group-hover:translate-x-1")}</span></span></${attr ? "button" : "div"}>`;

async function pageConnaissances(_, actif) {
  app.innerHTML = squelette;
  const [cats, arts] = await Promise.all([api("/categories"), api("/connaissances")]);
  if (!actif()) return;
  const nb = (c) => arts.filter((a) => a.categorie === c).length;
  const visibles = cats.filter((c) => nb(c.code));
  let cat = "";
  const puce = (code, lib, n, i) => `<button type="button" class="ui-puce group shrink-0" data-cat="${esc(code)}" aria-pressed="${code === ""}">${ico(i)}<span>${esc(lib)}</span><span class="rounded-full bg-slate-100 px-2 text-slate-700 tabular-nums group-aria-pressed:bg-white/15 group-aria-pressed:text-white">${n}</span></button>`;
  app.innerHTML = `<div class="ui">
  <section class="relative overflow-hidden rounded-2xl bg-linear-to-br from-foret-950 via-foret-800 to-brand-800 px-5 py-5 text-white shadow-flottant sm:px-8 sm:py-7">
    <div class="fond-grille pointer-events-none absolute inset-0"></div>
    <div class="pointer-events-none absolute -top-24 -right-16 size-80 rounded-full bg-brand-400/25 blur-3xl"></div>
    <div class="relative grid items-center gap-4 lg:grid-cols-2 lg:gap-8"><div>
      <span class="inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-0.5 font-medium text-brand-100 ring-1 ring-white/20 backdrop-blur">${ico("livre", "size-4")}${pluriel(arts.length, "guide disponible", "guides disponibles")}</span>
      <h1 class="mt-2 text-[clamp(1.5rem,1.1rem+1.4vw,2.25rem)] leading-tight font-bold tracking-tight">Guides pratiques</h1>
      <p class="mt-1.5 text-brand-50/90">Des solutions simples, expliquées étape par étape, pour régler vous-même les problèmes courants.</p></div>
      <div class="flex">${champRecherche("Rechercher un guide", true)}</div>
    </div></section>
  <div class="ui-defile -mx-1 mt-4 flex gap-2 overflow-x-auto px-1 pt-1 pb-3 sm:flex-wrap sm:overflow-visible" role="group" aria-label="Filtrer par thème">
    ${puce("", "Tous", arts.length, "grille")}${visibles.map((c) => puce(c.code, c.libelle, nb(c.code), theme(c.code)[0])).join("")}</div>
  <div class="mt-1 mb-3 flex flex-wrap items-center justify-between gap-3"><p id="nb-guides" class="font-medium text-slate-700" aria-live="polite"></p>
    <div class="flex items-center gap-3"><label for="tri" class="whitespace-nowrap text-slate-600">Trier par</label>
    <select id="tri" class="ui-champ min-h-11 w-auto py-2"><option value="">Par thème</option><option value="az">Titre (A → Z)</option><option value="court">Moins d'étapes</option><option value="recent">Plus récents</option></select></div></div>
  <div id="la"></div>
  <section class="mt-8 flex flex-col items-start justify-between gap-4 rounded-2xl border border-brand-200 bg-linear-to-r from-brand-50 to-white p-5 sm:flex-row sm:items-center">
    <div class="flex items-center gap-4"><span class="grid size-12 shrink-0 place-items-center rounded-xl bg-white text-brand-700 shadow-carte">${ico("casque", "size-7")}</span>
    <div><h2 class="text-xl font-bold text-slate-900">Vous ne trouvez pas votre problème ?</h2><p class="text-slate-600">Décrivez-le avec vos mots. Nous vous guidons.</p></div></div>
    <a href="#/assistant" class="ui-btn ui-btn-prim">Obtenir de l'aide ${ico("droite")}</a></section></div>`;
  const racine = $(".ui", app), tri = $("#tri", racine);
  const choisir = (c) => { cat = c; $$("[data-cat]", racine).forEach((b) => b.setAttribute("aria-pressed", b.dataset.cat === c)); afficher(); };
  const afficher = () => {
    const l = arts.filter((a) => (!cat || a.categorie === cat) && correspond(a, q.value));
    if (!tri.value) l.sort((a, b) => a.categorie_libelle.localeCompare(b.categorie_libelle, "fr"));
    if (tri.value === "az") l.sort((a, b) => a.titre.localeCompare(b.titre, "fr"));
    if (tri.value === "court") l.sort((a, b) => a.etapes.length - b.etapes.length);
    if (tri.value === "recent") l.sort((a, b) => b.modifie_le.localeCompare(a.modifie_le));
    $("#nb-guides").textContent = pluriel(l.length, "guide trouvé", "guides trouvés");
    $("#la").innerHTML = l.length
      ? `<div class="grid grid-cols-[repeat(auto-fill,minmax(min(100%,17rem),1fr))] gap-4">${l.map((a) => `<div class="animate-monte">${carteGuide(a, `data-a="${a.id}"`)}</div>`).join("")}</div>`
      : arts.length ? videUI("loupe", "Aucun guide trouvé", "Essayez un autre mot ou regardez dans tous les thèmes.", `<button type="button" class="ui-btn ui-btn-prim" data-raz>Voir tous les guides</button>`)
      : videUI("livre", "Aucun guide pour le moment", "Les guides apparaîtront ici dès qu'ils seront publiés.", `<a href="#/assistant" class="ui-btn ui-btn-prim">Obtenir de l'aide</a>`);
    const ids = l.map((a) => a.id);
    $$("[data-a]").forEach((b) => (b.onclick = async () => {
      if (b.getAttribute("aria-busy")) return;
      b.setAttribute("aria-busy", "true"); b.classList.add("opacity-60");
      await agir(null, () => voirArticle(b.dataset.a, ids));
      b.removeAttribute("aria-busy"); b.classList.remove("opacity-60");
    }));
    const raz = $("[data-raz]");
    if (raz) raz.onclick = () => { q.value = ""; q.oninput(); choisir(""); q.focus(); };
  };
  const q = lierRecherche(racine, afficher);
  $$("[data-cat]", racine).forEach((b) => (b.onclick = () => choisir(b.dataset.cat)));
  tri.onchange = afficher;
  afficher();
}

/* ---------- Gestion des articles ---------- */
const tuile = (cle, lib, icone, ton) => `<button type="button" data-etat="${cle}" aria-pressed="false" class="ui-carte flex items-center gap-3 p-3 text-left transition duration-150 hover:border-brand-400 aria-pressed:border-brand-600 aria-pressed:bg-brand-50/50 aria-pressed:ring-1 aria-pressed:ring-brand-600">
  <span class="hidden size-11 shrink-0 place-items-center rounded-xl ring-1 ring-inset sm:grid ${TONS[ton]}">${ico(icone)}</span>
  <span><span class="block text-2xl leading-tight font-bold text-slate-900 tabular-nums" data-n="${cle}"></span><span class="text-slate-600">${lib}</span></span></button>`;

async function listeArticles(zone) {
  zone.innerHTML = squelette;
  const [cats, arts] = await Promise.all([api("/categories?inclure_inactives=true"), api("/connaissances?inclure_inactifs=true")]);
  const FILTRES = { "": () => true, actif: (a) => a.actif, inactif: (a) => !a.actif, signale: (a) => a.signalements > 0 };
  let etat = "", vue = localStorage.getItem("vueArticles") || "liste";
  zone.innerHTML = `<div class="ui space-y-4">
  <div class="flex flex-wrap items-end justify-between gap-4"><div><h2 class="text-2xl font-bold tracking-tight text-slate-900">Base de connaissances</h2><p class="text-slate-600">Les articles utilisés par l'assistant et publiés dans les guides.</p></div>
  <button type="button" id="ajout" class="ui-btn ui-btn-prim px-5">${ico("plus")}Nouvel article</button></div>
  <div class="grid grid-cols-2 gap-3 lg:grid-cols-4" role="group" aria-label="Filtrer par état">${tuile("", "Tous", "couches", "bleu")}${tuile("actif", "Actifs", "check", "vert")}${tuile("inactif", "Désactivés", "power", "gris")}${tuile("signale", "À revoir", "alerte", "ambre")}</div>
  <div class="ui-carte flex flex-col gap-3 p-3 md:flex-row md:items-center">${champRecherche("Rechercher par titre, référence, mot-clé…")}
    <label for="fc" class="sr-only">Catégorie</label><select id="fc" class="ui-champ md:w-60"><option value="">Toutes les catégories</option>${options(Object.fromEntries(cats.map((c) => [c.code, c.libelle])))}</select>
    <label for="tri" class="sr-only">Trier</label><select id="tri" class="ui-champ md:w-48"><option value="">Par référence</option><option value="recent">Modifiés récemment</option><option value="az">Titre A → Z</option><option value="note">Moins bien notés</option></select>
    <div class="flex shrink-0 self-end rounded-xl bg-slate-100 p-1 md:self-auto" role="group" aria-label="Affichage">${[["liste", "lignes", "Vue liste"], ["grille", "grille", "Vue grille"]].map(([v, i, l]) => `<button type="button" data-vue="${v}" aria-label="${l}" title="${l}" class="ui-icone-btn size-10 rounded-lg aria-pressed:bg-white aria-pressed:text-brand-800 aria-pressed:shadow-sm">${ico(i)}</button>`).join("")}</div></div>
  <p id="nb-art" class="sr-only" aria-live="polite"></p><div id="la"></div></div>`;
  const racine = $(".ui", zone), fc = $("#fc", racine), tri = $("#tri", racine);

  const badges = (a) => `${a.actif ? etiquette("vert", '<span class="size-1.5 rounded-full bg-emerald-600"></span>Actif') : etiquette("gris", '<span class="size-1.5 rounded-full bg-slate-500"></span>Désactivé')}
    ${a.visibilite === "interne" ? etiquette("bleu", ico("cadenas", "size-3.5") + "Interne") : ""}${a.signalements ? etiquette("ambre", ico("alerte", "size-3.5") + pluriel(a.signalements, "signalement", "signalements")) : ""}`;
  const meta = (a) => `<span class="flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-slate-600"><span class="font-mono font-semibold text-slate-700">${esc(a.reference)}</span><span>${esc(a.categorie_libelle)}</span><span>${pluriel(a.etapes.length, "étape", "étapes")}</span><span>v${a.version}</span>
    ${a.note_moyenne != null ? `<span class="flex items-center gap-1 font-medium text-slate-700">${ico("etoile", "size-4 fill-amber-400 text-amber-500")}${a.note_moyenne}/5</span>` : ""}</span>`;
  const actions = (a) => `<div class="flex shrink-0 items-center gap-1">
    <button type="button" class="ui-icone-btn" data-source="${a.id}" title="Aperçu" aria-label="Aperçu de ${esc(a.titre)}">${ico("oeil")}</button>
    <button type="button" class="ui-icone-btn" data-dup="${a.id}" title="Dupliquer" aria-label="Dupliquer ${esc(a.titre)}">${ico("copier")}</button>
    ${estAdmin() ? `<button type="button" class="ui-icone-btn ${a.actif ? "hover:bg-rose-50 hover:text-rose-700" : "hover:bg-emerald-50 hover:text-emerald-700"}" data-b="${a.id}" title="${a.actif ? "Désactiver" : "Réactiver"}" aria-label="${a.actif ? "Désactiver" : "Réactiver"} ${esc(a.titre)}">${ico("power")}</button>` : ""}
    <button type="button" class="ui-btn ui-btn-sec ml-1" data-e="${a.id}" aria-label="Modifier ${esc(a.titre)}">${ico("crayon", "size-4")}Modifier</button></div>`;

  const afficher = () => {
    $$("[data-etat]", racine).forEach((b) => { b.setAttribute("aria-pressed", b.dataset.etat === etat); $("[data-n]", b).textContent = arts.filter(FILTRES[b.dataset.etat]).length; });
    $$("[data-vue]", racine).forEach((b) => b.setAttribute("aria-pressed", b.dataset.vue === vue));
    const l = arts.filter((a) => FILTRES[etat](a) && (!fc.value || a.categorie === fc.value) && correspond(a, q.value));
    if (tri.value === "recent") l.sort((a, b) => b.modifie_le.localeCompare(a.modifie_le));
    if (tri.value === "az") l.sort((a, b) => a.titre.localeCompare(b.titre, "fr"));
    if (tri.value === "note") l.sort((a, b) => (a.note_moyenne ?? 9) - (b.note_moyenne ?? 9));
    $("#nb-art", racine).textContent = pluriel(l.length, "article", "articles");
    const la = $("#la", racine);
    if (!l.length) la.innerHTML = videUI("loupe", "Aucun article trouvé", "Modifiez vos filtres ou créez un nouvel article.", `<button type="button" class="ui-btn ui-btn-sec" data-raz>Effacer les filtres</button>`);
    else if (vue === "grille") la.innerHTML = `<div class="grid grid-cols-[repeat(auto-fill,minmax(min(100%,26rem),1fr))] gap-4">${l.map((a) => `<article class="ui-carte flex flex-col p-4 transition hover:shadow-flottant ${a.actif ? "" : "bg-slate-50"}">
      <div class="flex items-start gap-3">${pastille(a.categorie, "size-11", "size-5")}<div class="min-w-0"><h3 class="font-semibold text-slate-900">${esc(a.titre)}</h3>${meta(a)}</div></div>
      <p class="mt-3 mb-4 line-clamp-2 text-slate-600">${esc(a.resume)}</p><div class="mb-4 flex flex-wrap gap-2">${badges(a)}</div>
      <div class="mt-auto flex justify-end border-t border-slate-100 pt-3">${actions(a)}</div></article>`).join("")}</div>`;
    else la.innerHTML = `<ul class="ui-carte divide-y divide-slate-100 overflow-hidden">${l.map((a) => `<li class="flex flex-col gap-2 px-4 py-3 transition hover:bg-slate-50/80 md:flex-row md:items-center md:gap-4 ${a.actif ? "" : "bg-slate-50"}">
      <div class="flex min-w-0 flex-1 items-start gap-4">${pastille(a.categorie, "size-11", "size-5")}<div class="min-w-0"><div class="mb-1 flex flex-wrap items-center gap-2"><h3 class="font-semibold ${a.actif ? "text-slate-900" : "text-slate-600"}">${esc(a.titre)}</h3>${badges(a)}</div>${meta(a)}</div></div>
      <div class="self-end md:self-auto">${actions(a)}</div></li>`).join("")}</ul>`;
    const trouver = (id) => arts.find((a) => a.id === +id);
    const raz = $("[data-raz]", la);
    if (raz) raz.onclick = () => { etat = ""; fc.value = ""; q.value = ""; q.oninput(); };
    $$("[data-e]", la).forEach((b) => (b.onclick = () => occupe(b, async () => editerArticle(await api(`/connaissances/${b.dataset.e}`))).catch((x) => toast(x.message, true))));
    $$("[data-dup]", la).forEach((b) => (b.onclick = () => occupe(b, () => { const a = trouver(b.dataset.dup); return editerArticle({ ...a, id: null, titre: `${a.titre.slice(0, 140)} (copie)` }); }).catch((x) => toast(x.message, true))));
    $$("[data-b]", la).forEach((b) => (b.onclick = () => {
      const a = trouver(b.dataset.b);
      if (a.actif) confirmerUI({ titre: `Désactiver ${a.reference} ?`, texte: `« ${a.titre} » ne sera plus proposé aux utilisateurs. Vous pourrez le réactiver à tout moment.`, action: "Désactiver",
        fn: async () => { Object.assign(a, await api(`/connaissances/${a.id}`, { methode: "DELETE" })); toast("Article désactivé"); afficher(); } });
      else occupe(b, async () => { Object.assign(a, await api(`/connaissances/${a.id}`, { methode: "PATCH", corps: { actif: true } })); toast("Article réactivé"); afficher(); }).catch((x) => toast(x.message, true));
    }));
  };
  const q = lierRecherche(racine, afficher);
  fc.onchange = tri.onchange = afficher;
  $$("[data-etat]", racine).forEach((b) => (b.onclick = () => { etat = b.dataset.etat; afficher(); }));
  $$("[data-vue]", racine).forEach((b) => (b.onclick = () => { vue = b.dataset.vue; localStorage.setItem("vueArticles", vue); afficher(); }));
  $("#ajout", racine).onclick = (e) => occupe(e.currentTarget, () => editerArticle({})).catch((x) => toast(x.message, true));
  afficher();
}

/* ---------- Éditeur d'article ---------- */
const section = (n, titre, sous, corps) => `<section class="space-y-4"><div class="flex items-start gap-3"><span class="grid size-8 shrink-0 place-items-center rounded-lg bg-foret-900 text-sm font-bold text-white">${n}</span>
  <div><h3 class="text-lg leading-tight font-bold text-slate-900">${titre}</h3><p class="text-sm text-slate-600">${sous}</p></div></div>${corps}</section>`;

async function editerArticle(a) {
  const cats = await api("/categories");
  let etapes = a.etapes?.length ? [...a.etapes] : [""];
  const catInit = cats.some((c) => c.code === a.categorie) ? a.categorie : "";
  const groupe = (nom, lib, o, icones) => `<fieldset><legend class="ui-label">${lib}</legend><div class="flex flex-wrap gap-2">${Object.entries(o).map(([k, v]) => choix("checkbox", nom, k, (a[nom] || []).includes(k), `${icones ? ico(icones[k], "size-4") : ""}${v}`)).join("")}</div><p class="ui-aide">Aucune sélection : valable pour tous.</p></fieldset>`;
  ouvrirUI(`<form novalidate class="flex min-h-0 flex-1 flex-col">
  ${enteteUI(a.id ? "crayon" : "plus", a.id ? `Modifier ${a.reference}` : "Nouvel article", a.id ? `Version ${a.version} · modifié le ${jour(a.modifie_le)}` : "Rédigez une procédure que l'assistant pourra proposer.")}
  <div class="grid min-h-0 flex-1 lg:grid-cols-[minmax(0,1fr)_minmax(21rem,32%)]">
  <div class="ui-defile space-y-7 overflow-y-auto px-4 py-5 sm:px-6">
    ${a.avis?.length ? avisUI(a.avis) : ""}
    ${section(1, "Le problème", "Ce que la personne constate. L'assistant s'en sert pour trouver l'article.", `
    ${champ("titre", "Titre", `<input ${attrs("titre")} class="ui-champ" maxlength="150" required placeholder="Ex. : Impossible de se connecter au Wi-Fi" value="${esc(a.titre)}">`, { max: 150, requis: true })}
    <fieldset><legend class="ui-label">Catégorie <span class="text-rose-700" aria-hidden="true">*</span></legend>
      <div class="flex flex-wrap gap-2" id="f-categorie" tabindex="-1">${cats.map((c) => choix("radio", "categorie", c.code, c.code === catInit, `${ico(theme(c.code)[0])}<span>${esc(c.libelle)}</span>`)).join("")}</div><p class="ui-erreur" id="e-categorie"></p></fieldset>
    ${champ("resume", "Résumé des symptômes", `<textarea ${attrs("resume", 1)} class="ui-champ" rows="3" maxlength="1000" required placeholder="Décrivez ce que voit l'utilisateur, avec ses propres mots.">${esc(a.resume)}</textarea>`, { max: 1000, requis: true, aide: "Ce texte apparaît sur la carte du guide." })}
    ${champ("mots_cles", "Mots-clés", `<div class="relative"><span class="pointer-events-none absolute inset-y-0 left-3.5 grid place-items-center text-slate-500">${ico("etiquette")}</span><input ${attrs("mots_cles", 1)} class="ui-champ pl-11" maxlength="500" placeholder="wifi, réseau, sans fil" value="${esc(a.mots_cles)}"></div>`, { max: 500, aide: "Synonymes, sigles et codes d'erreur utiles à la recherche." })}`)}
    ${section(2, "Les étapes", "Une action par étape. Glissez la poignée ou utilisez les flèches pour réordonner.", `
    <div><ol id="f-etapes" tabindex="-1" class="space-y-3"></ol><p class="ui-erreur" id="e-etapes"></p>
    <button type="button" id="ajout-etape" class="mt-3 flex min-h-12 w-full items-center justify-center gap-2 rounded-xl border-2 border-dashed border-slate-300 font-semibold text-brand-800 transition hover:border-brand-500 hover:bg-brand-50 disabled:opacity-50">${ico("plus")}<span>Ajouter une étape</span></button>
    <p class="ui-aide">Astuce : collez plusieurs lignes pour créer plusieurs étapes d'un coup.</p></div>`)}
    ${section(3, "Diffusion", "Qui voit cet article et pour quel matériel.", `
    <fieldset><legend class="ui-label">Visibilité</legend><div class="grid gap-3 sm:grid-cols-2">
      ${choix("radio", "visibilite", "public", a.visibilite !== "interne", `${ico("globe", "size-6")}<span><span class="block font-semibold">Publique</span><span class="block text-sm font-normal text-slate-600">Visible par tous et proposée par l'assistant</span></span>`, "p-3")}
      ${choix("radio", "visibilite", "interne", a.visibilite === "interne", `${ico("cadenas", "size-6")}<span><span class="block font-semibold">Interne</span><span class="block text-sm font-normal text-slate-600">Réservée aux techniciens</span></span>`, "p-3")}</div></fieldset>
    ${groupe("equipements", "Appareils concernés", EQUIPEMENTS, ICO_EQUIP)}${groupe("systemes", "Systèmes concernés", SYS_GESTION)}`)}
  </div>
  <aside class="ui-defile hidden overflow-y-auto border-l border-slate-200 bg-slate-50 p-5 lg:block" aria-label="Aperçu">
    <h3 class="mb-4 flex items-center gap-2 font-semibold text-slate-700">${ico("oeil")}Aperçu en direct</h3><div id="apercu" class="space-y-5"></div></aside>
  </div>
  ${piedUI(a.id ? "Enregistrer" : "Créer l'article", `<span class="mr-auto hidden text-sm text-slate-600 sm:block"><kbd class="rounded-md border border-slate-300 bg-white px-1.5 py-0.5 font-sans text-xs">Ctrl</kbd> + <kbd class="rounded-md border border-slate-300 bg-white px-1.5 py-0.5 font-sans text-xs">Entrée</kbd> pour enregistrer</span>`)}
  </form>`, "w-[min(max(72rem,85vw),calc(100vw-1.5rem))]");

  const f = $("form", modale), ol = $("#f-etapes", f), ajout = $("#ajout-etape", f);
  const lire = () => {
    const fd = new FormData(f), v = (k) => (fd.get(k) || "").trim();
    return { titre: v("titre"), categorie: v("categorie"), resume: v("resume"), mots_cles: v("mots_cles"), visibilite: v("visibilite"),
      etapes: etapes.map((e) => e.trim()).filter(Boolean), equipements: fd.getAll("equipements"), systemes: fd.getAll("systemes") };
  };
  const apercu = () => {
    const d = lire(), c = cats.find((x) => x.code === d.categorie);
    const criteres = [[d.titre.length >= 5, "Titre"], [!!d.categorie, "Catégorie"], [d.resume.length >= 10, "Résumé"], [d.etapes.length > 0, "Au moins une étape"], [!!d.mots_cles, "Mots-clés (conseillé)"]];
    $("#apercu", f).innerHTML = `<div inert>${carteGuide({ ...d, titre: d.titre || "Titre de l'article", resume: d.resume || "Le résumé apparaîtra ici.", categorie_libelle: c?.libelle || "Catégorie" })}</div>
    ${d.etapes.length ? `<ol class="space-y-2">${d.etapes.map((e, i) => `<li class="flex gap-3 text-sm text-slate-700"><span class="grid size-6 shrink-0 place-items-center rounded-full bg-brand-100 text-xs font-bold text-brand-800">${i + 1}</span><span class="min-w-0 break-words">${esc(e)}</span></li>`).join("")}</ol>` : ""}
    <div class="ui-carte p-4"><h4 class="mb-2 font-semibold text-slate-800">Complétude</h4><ul class="space-y-1.5 text-sm">${criteres.map(([ok, l]) => `<li class="flex items-center gap-2 ${ok ? "text-emerald-800" : "text-slate-600"}"><span class="grid size-5 place-items-center rounded-full ${ok ? "bg-emerald-600 text-white" : "border-2 border-slate-300"}">${ok ? ico("check", "size-3.5") : ""}</span>${l}</li>`).join("")}</ul></div>`;
  };
  const ajuster = (t) => { t.style.height = "auto"; t.style.height = `${t.scrollHeight + 2}px`; };
  const dessiner = (focus) => {
    ol.innerHTML = etapes.map((e, i) => `<li data-i="${i}" class="group flex flex-col rounded-2xl border border-slate-200 bg-slate-50/70 p-2.5 transition sm:flex-row sm:items-start focus-within:border-brand-400 focus-within:bg-white focus-within:shadow-carte">
      <div class="flex min-w-0 flex-1 items-start gap-2"><span data-poignee class="mt-3 hidden cursor-grab text-slate-400 sm:block" title="Glisser pour déplacer">${ico("poignee")}</span>
      <span class="mt-2 grid size-8 shrink-0 place-items-center rounded-full bg-brand-100 font-bold text-brand-800">${i + 1}</span>
      <textarea data-txt rows="1" maxlength="500" aria-label="Étape ${i + 1}" placeholder="Commencez par un verbe : Vérifiez, Ouvrez, Redémarrez…" class="ui-champ min-w-0 flex-1 resize-none overflow-hidden">${esc(e)}</textarea></div>
      <div class="mt-0.5 flex shrink-0 justify-end"><button type="button" class="ui-icone-btn" data-m="-1" ${i === 0 ? "disabled" : ""} aria-label="Monter l'étape ${i + 1}">${ico("haut")}</button>
      <button type="button" class="ui-icone-btn" data-m="1" ${i === etapes.length - 1 ? "disabled" : ""} aria-label="Descendre l'étape ${i + 1}">${ico("bas")}</button>
      <button type="button" class="ui-icone-btn hover:bg-rose-50 hover:text-rose-700" data-sup aria-label="Supprimer l'étape ${i + 1}">${ico("corbeille")}</button></div></li>`).join("");
    $$("[data-txt]", ol).forEach(ajuster);
    ajout.disabled = etapes.length >= 15;
    $("span", ajout).textContent = etapes.length >= 15 ? "15 étapes maximum" : "Ajouter une étape";
    if (focus != null) $$("[data-txt]", ol)[focus]?.focus();
    apercu();
  };
  const deplacer = (de, vers) => { const [e] = etapes.splice(de, 1); etapes.splice(vers, 0, e); dessiner(); };
  const idx = (el) => +el.closest("li").dataset.i;
  ol.addEventListener("input", (e) => { etapes[idx(e.target)] = e.target.value; ajuster(e.target); $("#e-etapes", f).textContent = ""; });
  ol.addEventListener("paste", (e) => {
    const lignes = e.clipboardData.getData("text").split(/\r?\n/).map((l) => l.replace(/^\s*(\d+[.)]|[-*•])\s*/, "").trim()).filter(Boolean);
    if (lignes.length < 2 || e.target.value.trim()) return;
    e.preventDefault();
    const i = idx(e.target), place = 16 - etapes.length;
    etapes.splice(i, 1, ...lignes.slice(0, place).map((l) => l.slice(0, 500)));
    dessiner(Math.min(i + lignes.length, etapes.length) - 1);
  });
  ol.addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return;
    const i = idx(b);
    if (b.dataset.m) { const j = i + +b.dataset.m; deplacer(i, j); const c = $(`[data-i="${j}"] [data-m="${b.dataset.m}"]`, ol); (c.disabled ? $(`[data-i="${j}"] textarea`, ol) : c).focus(); }
    else { etapes.splice(i, 1); if (!etapes.length) etapes = [""]; dessiner(Math.min(i, etapes.length - 1)); }
  });
  let source = null;
  ol.addEventListener("pointerdown", (e) => { const p = e.target.closest("[data-poignee]"); if (p) p.closest("li").draggable = true; });
  ol.addEventListener("dragstart", (e) => { source = idx(e.target); e.dataTransfer.effectAllowed = "move"; e.dataTransfer.setData("text/plain", String(source)); e.target.classList.add("opacity-40"); });
  ol.addEventListener("dragover", (e) => { if (source !== null) e.preventDefault(); });
  ol.addEventListener("drop", (e) => { e.preventDefault(); const li = e.target.closest("li"); if (source !== null && li) { const s = source; source = null; deplacer(s, +li.dataset.i); } });
  ol.addEventListener("dragend", () => { if (source !== null) { source = null; dessiner(); } });
  ajout.onclick = () => { etapes.push(""); dessiner(etapes.length - 1); };

  formulaireUI(lire, (d) => ({
    titre: longueur(d.titre, 5, "Le titre"),
    categorie: d.categorie ? "" : "Choisissez une catégorie.",
    resume: longueur(d.resume, 10, "Le résumé"),
    etapes: !d.etapes.length ? "Ajoutez au moins une étape." : d.etapes.some((e) => e.length < 3) ? "Chaque étape doit contenir au moins 3 caractères." : "",
  }), async (d) => {
    await api(a.id ? `/connaissances/${a.id}` : "/connaissances", { methode: a.id ? "PATCH" : "POST", corps: d });
    modale.close(); toast(a.id ? "Article enregistré" : "Article créé");
    if (location.hash.endsWith("/articles")) router(); else location.hash = "#/support/articles";
  });
  f.addEventListener("input", apercu);
  dessiner();
  f.elements.titre.focus();
}

/* ---------- Gestion des catégories et des comptes ---------- */
const enteteGestion = (titre, sous, bouton) => `<div class="mb-5 flex flex-wrap items-end justify-between gap-4"><div><h2 class="text-2xl font-bold tracking-tight text-slate-900">${titre}</h2><p class="text-slate-600">${sous}</p></div>
  <button type="button" id="ajout" class="ui-btn ui-btn-prim px-5">${ico("plus")}${bouton}</button></div>`;
const actionsLigne = (cle, nom, actif, basculable = true) => `<div class="flex items-center gap-1">
  ${basculable ? `<button type="button" class="ui-icone-btn ${actif ? "hover:bg-rose-50 hover:text-rose-700" : "hover:bg-emerald-50 hover:text-emerald-700"}" data-b="${esc(cle)}" title="${actif ? "Désactiver" : "Réactiver"}" aria-label="${actif ? "Désactiver" : "Réactiver"} ${esc(nom)}">${ico("power")}</button>` : ""}
  <button type="button" class="ui-btn ui-btn-sec" data-e="${esc(cle)}" aria-label="Modifier ${esc(nom)}">${ico("crayon", "size-4")}Modifier</button></div>`;
function lierGestion(z, url, liste, cle, nom, editer, avertissement) {
  const trouver = (v) => liste.find((x) => String(x[cle]) === v);
  $("#ajout", z).onclick = () => editer();
  $$("[data-e]", z).forEach((b) => (b.onclick = () => editer(trouver(b.dataset.e))));
  $$("[data-b]", z).forEach((b) => (b.onclick = () => {
    const x = trouver(b.dataset.b);
    const go = async () => { await api(`${url}/${x[cle]}`, { methode: "PATCH", corps: { actif: !x.actif } }); toast(x.actif ? "Désactivation effectuée" : "Réactivation effectuée"); router(); };
    if (x.actif) confirmerUI({ titre: `Désactiver « ${x[nom]} » ?`, texte: avertissement, action: "Désactiver", fn: go });
    else occupe(b, go).catch((e) => toast(e.message, true));
  }));
}
const etatUI = (actif) => (actif ? etiquette("vert", "Actif") : etiquette("gris", "Désactivé"));

async function gestionCategories(z, actif) {
  z.innerHTML = squelette;
  const cats = await api("/categories?inclure_inactives=true");
  if (!actif()) return;
  z.innerHTML = `<div class="ui">${enteteGestion("Catégories", "Classez les incidents et fixez leur priorité par défaut.", "Nouvelle catégorie")}
  <div class="grid grid-cols-[repeat(auto-fill,minmax(min(100%,24rem),1fr))] gap-4">${cats.map((c) => `<article class="ui-carte flex flex-col p-4 transition hover:shadow-flottant ${c.actif ? "" : "bg-slate-50"}">
    <div class="flex items-start gap-4">${pastille(c.code)}<div class="min-w-0 flex-1"><h3 class="text-lg font-semibold text-slate-900">${esc(c.libelle)}</h3><code class="text-sm text-slate-600">${esc(c.code)}</code></div>${etatUI(c.actif)}</div>
    <p class="mt-3 mb-4 text-slate-600">${esc(c.description || "Aucune description.")}</p>
    <div class="mt-auto flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3">${etiquette(TON_PRIO[c.priorite_defaut], `Priorité ${PRIORITES[c.priorite_defaut].toLowerCase()}`)}${actionsLigne(c.code, c.libelle, c.actif)}</div></article>`).join("")}</div></div>`;
  lierGestion(z, "/categories", cats, "code", "libelle", editerCategorie, "Ses articles ne seront plus proposés aux utilisateurs tant qu'elle reste désactivée.");
}
function editerCategorie(c) {
  ouvrirUI(`<form novalidate class="flex min-h-0 flex-1 flex-col">${enteteUI("couches", c ? "Modifier la catégorie" : "Nouvelle catégorie", c ? `Code : ${c.code}` : "Ajoutez un thème à la base de connaissances.")}
  <div class="ui-defile space-y-4 overflow-y-auto px-4 py-5 sm:px-6">
  ${champ("libelle", "Libellé", `<input ${attrs("libelle")} class="ui-champ" maxlength="80" required placeholder="Ex. : Téléphonie" value="${esc(c?.libelle)}">`, { max: 80, requis: true })}
  ${c ? "" : champ("code", "Code", `<input ${attrs("code", 1)} class="ui-champ font-mono" maxlength="30" required placeholder="telephonie">`, { requis: true, aide: "Généré depuis le libellé. Minuscules, chiffres et _. Non modifiable ensuite." })}
  ${champ("description", "Description", `<textarea ${attrs("description")} class="ui-champ" rows="3" maxlength="300" placeholder="Quels problèmes entrent dans cette catégorie ?">${esc(c?.description)}</textarea>`, { max: 300 })}
  <fieldset><legend class="ui-label">Priorité par défaut</legend><div class="grid grid-cols-2 gap-2 sm:grid-cols-4">${Object.entries(PRIORITES).map(([k, v]) => choix("radio", "priorite_defaut", k, k === (c?.priorite_defaut || "moyenne"), v, "justify-center")).join("")}</div></fieldset>
  </div>${piedUI(c ? "Enregistrer" : "Créer la catégorie")}</form>`, "w-[min(36rem,calc(100vw-1.5rem))]");
  const f = $("form", modale);
  if (!c) {
    let manuel = false;
    f.elements.code.addEventListener("input", () => (manuel = !!f.elements.code.value));
    f.elements.libelle.addEventListener("input", () => { if (!manuel) f.elements.code.value = sansAccent(f.elements.libelle.value).replace(/[^a-z0-9]+/g, "_").replace(/^[^a-z]+|_+$/g, "").slice(0, 30); });
  }
  formulaireUI(() => Object.fromEntries(Object.entries(donnees(f)).map(([k, v]) => [k, v.trim()])), (d) => ({
    libelle: longueur(d.libelle, 2, "Le libellé"),
    code: c || /^[a-z][a-z0-9_]{1,29}$/.test(d.code) ? "" : "Le code doit commencer par une lettre et contenir 2 à 30 caractères (a-z, 0-9, _).",
  }), async (d) => { await api(c ? `/categories/${c.code}` : "/categories", { methode: c ? "PATCH" : "POST", corps: d }); modale.close(); toast("Catégorie enregistrée"); router(); });
  f.elements.libelle.focus();
}

async function gestionComptes(z, actif) {
  z.innerHTML = squelette;
  const comptes = await api("/comptes");
  if (!actif()) return;
  const initiales = (n) => n.split(/\s+/).slice(0, 2).map((m) => m[0]).join("").toUpperCase();
  z.innerHTML = `<div class="ui">${enteteGestion("Comptes", "Gérez les accès des techniciens et des administrateurs.", "Nouveau compte")}
  <ul class="ui-carte divide-y divide-slate-100 overflow-hidden">${comptes.map((c) => { const soi = c.identifiant === compte.identifiant; return `<li class="flex flex-wrap items-center gap-4 px-5 py-4 transition hover:bg-slate-50/80">
    <span class="grid size-11 shrink-0 place-items-center rounded-full bg-linear-to-br from-brand-600 to-foret-800 font-bold text-white" aria-hidden="true">${esc(initiales(c.nom))}</span>
    <div class="min-w-40 flex-1"><p class="font-semibold text-slate-900">${esc(c.nom)} ${soi ? '<span class="font-normal text-slate-600">(vous)</span>' : ""}</p><p class="text-sm text-slate-600">@${esc(c.identifiant)} · créé le ${jour(c.cree_le)}</p></div>
    <div class="flex flex-wrap gap-2">${etiquette(c.role === "administrateur" ? "bleu" : "gris", ico(c.role === "administrateur" ? "bouclier" : "casque", "size-3.5") + ROLES[c.role])}${etatUI(c.actif)}</div>
    <div class="ml-auto">${actionsLigne(c.id, c.nom, c.actif, !soi)}</div></li>`; }).join("")}</ul></div>`;
  lierGestion(z, "/comptes", comptes, "id", "nom", editerCompte, "Cette personne perdra immédiatement l'accès à l'espace technicien.");
}
function editerCompte(c) {
  ouvrirUI(`<form novalidate class="flex min-h-0 flex-1 flex-col">${enteteUI("personne", c ? `Modifier ${c.identifiant}` : "Nouveau compte", "Accès à l'espace technicien.")}
  <div class="ui-defile space-y-4 overflow-y-auto px-4 py-5 sm:px-6">
  <div class="grid gap-5 sm:grid-cols-2">${champ("nom", "Nom affiché", `<input ${attrs("nom")} class="ui-champ" maxlength="80" required value="${esc(c?.nom)}">`, { requis: true })}
  ${c ? "" : champ("identifiant", "Identifiant", `<input ${attrs("identifiant")} class="ui-champ" maxlength="50" required autocomplete="off" placeholder="prenom.nom">`, { requis: true })}</div>
  <fieldset><legend class="ui-label">Rôle</legend><div class="grid gap-3 sm:grid-cols-2">
  ${choix("radio", "role", "technicien", c?.role !== "administrateur", `${ico("casque", "size-6")}<span><span class="block font-semibold">Technicien</span><span class="block text-sm font-normal text-slate-600">Tickets et articles</span></span>`, "p-3")}
  ${choix("radio", "role", "administrateur", c?.role === "administrateur", `${ico("bouclier", "size-6")}<span><span class="block font-semibold">Administrateur</span><span class="block text-sm font-normal text-slate-600">Accès complet</span></span>`, "p-3")}</div></fieldset>
  ${champ("mot_de_passe", c ? "Nouveau mot de passe" : "Mot de passe", `<div class="relative"><input ${attrs("mot_de_passe", 1)} type="password" class="ui-champ pr-13" maxlength="128" autocomplete="new-password"><button type="button" data-voir class="ui-icone-btn absolute top-1/2 right-1 -translate-y-1/2" aria-label="Afficher le mot de passe" aria-pressed="false">${ico("oeil")}</button></div>
  <div class="mt-2 flex gap-1.5" aria-hidden="true">${'<span data-force class="h-1.5 flex-1 rounded-full bg-slate-200 transition"></span>'.repeat(4)}</div>`, { requis: !c, aide: c ? "Laissez vide pour conserver le mot de passe actuel." : "8 caractères minimum." })}
  </div>${piedUI(c ? "Enregistrer" : "Créer le compte")}</form>`, "w-[min(38rem,calc(100vw-1.5rem))]");
  const f = $("form", modale), mdp = f.elements.mot_de_passe, voir = $("[data-voir]", f);
  voir.onclick = () => { const v = mdp.type === "password"; mdp.type = v ? "text" : "password"; voir.innerHTML = ico(v ? "oeilBarre" : "oeil"); voir.setAttribute("aria-pressed", v); };
  mdp.addEventListener("input", () => {
    const v = mdp.value, n = !v ? 0 : v.length < 8 ? 1 : 1 + [v.length >= 12, /[a-z]/.test(v) && /[A-Z]/.test(v), /\d/.test(v) && /[^A-Za-z0-9]/.test(v)].filter(Boolean).length;
    const col = ["", "bg-rose-500", "bg-amber-500", "bg-brand-500", "bg-emerald-600"][n];
    $$("[data-force]", f).forEach((b, i) => (b.className = `h-1.5 flex-1 rounded-full transition ${i < n ? col : "bg-slate-200"}`));
  });
  formulaireUI(() => { const d = donnees(f); d.nom = d.nom.trim(); if ("identifiant" in d) d.identifiant = d.identifiant.trim(); if (c && !d.mot_de_passe) delete d.mot_de_passe; return d; }, (d) => ({
    nom: longueur(d.nom, 2, "Le nom"),
    identifiant: c || /^[a-zA-Z0-9._-]{3,50}$/.test(d.identifiant) ? "" : "3 caractères minimum : lettres, chiffres, point, tiret.",
    mot_de_passe: d.mot_de_passe === undefined || d.mot_de_passe.length >= 8 ? "" : "Le mot de passe doit contenir au moins 8 caractères.",
  }), async (d) => { await api(c ? `/comptes/${c.id}` : "/comptes", { methode: c ? "PATCH" : "POST", corps: d }); modale.close(); toast("Compte enregistré"); router(); });
  f.elements.nom.focus();
}
