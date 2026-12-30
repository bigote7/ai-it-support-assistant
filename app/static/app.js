"use strict";

/* ---------- Outils ---------- */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const app = $("#app"), modale = $("#modale");
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const pct = (v) => (v == null ? "–" : Math.round(v * 100) + " %");
const date = (d) => new Date(d).toLocaleString("fr-FR", { dateStyle: "short", timeStyle: "short" });

const EQUIPEMENTS = { ordinateur: "Ordinateur", imprimante: "Imprimante", smartphone: "Smartphone / tablette", peripherique: "Périphérique", autre: "Autre" };
const SYSTEMES = { windows: "Windows", macos: "macOS", linux: "Linux", android: "Android", ios: "iOS", autre: "Je ne sais pas" };
const URGENCES = { basse: "Faible", moyenne: "Moyen", haute: "Élevé", critique: "Très élevé" };
const STATUTS_USER = { ouvert: "Envoyée", en_cours: "En cours", resolu: "Résolue", nouveau: "À terminer", en_assistance: "À terminer", escalade: "Envoyée" };
const MOTIFS_USER = {
  confiance_faible: "Aucune solution fiable trouvée",
  suggestions_inefficaces: "Les étapes proposées n'ont pas suffi",
  demande_utilisateur: "Vous avez demandé l'aide d'un technicien",
  erreur_modele: "L'assistant n'était pas disponible",
};
const RAISONS_USER = {
  "suspicion d'incident de sécurité": "Cela peut toucher votre sécurité.",
  "plusieurs utilisateurs touchés": "Plusieurs personnes sont touchées.",
  "activité bloquée ou urgence signalée": "Ce problème vous empêche d'avancer.",
  "gêne mineure": "La gêne semble limitée.",
};
const fiabilite = (v) => (v >= 0.8 ? "Solution très probable" : v >= 0.6 ? "Solution probable" : "Solution à vérifier");
const pluriel = (n, un, plusieurs) => `${n} ${n > 1 ? plusieurs : un}`;
const materiel = (o) => [EQUIPEMENTS[o.equipement], o.systeme === "autre" ? "" : SYSTEMES[o.systeme]].filter(Boolean).join(" · ");
const PRIORITES = { basse: "Basse", moyenne: "Moyenne", haute: "Haute", critique: "Critique" };
const STATUTS = { ouvert: "Ouvert", en_cours: "En cours", resolu: "Résolu", nouveau: "Nouveau", en_assistance: "En assistance", escalade: "Escaladé" };
const ROLES = { utilisateur: "Utilisateur", technicien: "Technicien", administrateur: "Administrateur" };
const options = (o, sel) => Object.entries(o).map(([k, v]) => `<option value="${esc(k)}" ${k === sel ? "selected" : ""}>${esc(v)}</option>`).join("");
const badge = (k, lib) => `<span class="badge b-${esc(k)}">${esc(lib ?? PRIORITES[k] ?? STATUTS[k] ?? k)}</span>`;
const urgence = (k) => badge(k, URGENCES[k] ?? k);
const statutUser = (k) => badge(k, STATUTS_USER[k] ?? k);
const motif = (t) => (estSupport() ? t.motif_libelle : MOTIFS_USER[t.motif] || "Un technicien doit regarder votre demande");
const donnees = (f) => Object.fromEntries(new FormData(f));

let minuteur;
function toast(msg, err = false) {
  const t = $("#toast"); t.textContent = msg; t.className = "vu" + (err ? " err" : "");
  clearTimeout(minuteur); minuteur = setTimeout(() => (t.className = ""), 3500);
}
function ouvrir(html) {
  gardeFermeture = null; modale.className = ""; modale.removeAttribute("aria-labelledby");
  modale.innerHTML = `<button class="fermer" aria-label="Fermer">×</button>${html}`;
  $(".fermer", modale).onclick = () => modale.close();
  if (!modale.open) modale.showModal();
}
modale.addEventListener("click", (e) => { if (e.target === modale) fermerUI(); });

/* Exécute une action en bloquant le bouton et en affichant les erreurs. */
async function agir(btn, fn) {
  if (btn) btn.disabled = true;
  try { await fn(); } catch (e) { toast(e.message, true); } finally { if (btn) btn.disabled = false; }
}
function soumettre(form, fn) {
  form.onsubmit = (e) => { e.preventDefault(); agir($("[type=submit]", form), () => fn(donnees(form), form)); };
}

/* ---------- Session et API ---------- */
const lire = (st, k) => { try { return JSON.parse(st.getItem(k)); } catch { return null; } };
let invite = lire(localStorage, "invite");
let compte = lire(sessionStorage, "compte");
const moi = () => compte || invite;
const estSupport = () => !!compte;
const estAdmin = () => compte?.role === "administrateur";

async function api(chemin, { methode = "GET", corps, auth = true, reessai = true } = {}) {
  const h = {};
  if (corps !== undefined) h["Content-Type"] = "application/json";
  if (auth && moi()) h.Authorization = "Bearer " + moi().jeton;
  let r;
  try { r = await fetch("/api/v1" + chemin, { method: methode, headers: h, body: corps === undefined ? undefined : JSON.stringify(corps) }); }
  catch { throw new Error(estSupport() ? "Serveur injoignable. Vérifiez que l'application est lancée." : "Impossible de joindre le service. Vérifiez votre connexion, puis réessayez."); }
  const rid = r.headers.get("X-Request-ID");
  if (rid) { dernierAppel = rid; const tr = $("#trace"); if (tr) tr.textContent = rid; }
  const json = await r.json().catch(() => ({}));
  if (r.ok) return json;
  if (r.status === 401 && auth && reessai) {
    if (compte) { deconnecter(); throw new Error("Votre session a expiré. Reconnectez-vous."); }
    await ouvrirSession();
    return api(chemin, { methode, corps, auth, reessai: false });
  }
  const e = json.erreur || {};
  const d = e.details?.map((x) => (x.champ ? `${x.champ} : ` : "") + x.message).join(" ; ");
  if (!estSupport() && chemin !== "/auth/connexion") throw new Error(erreurSimple(r.status, e));
  throw new Error((e.message || `Erreur ${r.status}`) + (d ? ` (${d})` : ""));
}
let dernierAppel = "";
function erreurSimple(code, e) {
  if (code === 422) {
    const champ = e.details?.[0]?.champ || "";
    if (champ === "description") return "Votre description est trop courte ou trop longue. Écrivez quelques mots sur votre problème.";
    if (champ === "message_erreur") return "Le message d'erreur est trop long. Gardez seulement l'essentiel.";
    if (champ === "systeme" || champ === "equipement" || (e.details?.[0]?.message || "").includes("ne correspond pas")) return "Ce système ne correspond pas à votre appareil. Choisissez-en un autre ou « Je ne sais pas ».";
    if (champ === "commentaire") return "Votre commentaire est trop long. Raccourcissez-le, puis réessayez.";
    return "Certaines informations ne sont pas valides. Vérifiez ce que vous avez saisi, puis réessayez.";
  }
  if (code === 401) return "Votre session a expiré. Rechargez la page pour continuer.";
  if (code === 403) return "Vous n'avez pas accès à cette page. Revenez à l'accueil.";
  if (code === 404) return "Nous ne trouvons plus cet élément. Rechargez la page ou revenez à l'accueil.";
  if (code === 409) return "Cette demande a déjà été traitée. Consultez « Mes demandes » pour voir où elle en est.";
  if (code === 413) return "Votre texte est trop long. Raccourcissez-le, puis réessayez.";
  if (code === 429) return "Vous avez fait beaucoup d'essais en peu de temps. Patientez une minute, puis réessayez.";
  return "Un problème est survenu de notre côté. Réessayez dans quelques instants.";
}
async function ouvrirSession() {
  invite = await api("/auth/invite", { methode: "POST", auth: false });
  localStorage.setItem("invite", JSON.stringify(invite));
}
function deconnecter() {
  compte = null; sessionStorage.removeItem("compte"); fil = null;
  if (location.hash === "#/assistant") router(); else location.hash = "#/assistant";
}
function formulaireConnexion() {
  ouvrir(`<h2>Espace technicien</h2><p class="doux">Cet espace est réservé aux techniciens. Pour obtenir de l'aide, vous n'avez pas besoin de compte.</p>
  <form><label>Identifiant<input name="identifiant" required autocomplete="username"></label>
  <label>Mot de passe<input name="mot_de_passe" type="password" required autocomplete="current-password"></label>
  <button class="btn prim" type="submit">Se connecter</button></form>`);
  soumettre($("form", modale), async (d) => {
    compte = await api("/auth/connexion", { methode: "POST", corps: d, auth: false });
    sessionStorage.setItem("compte", JSON.stringify(compte)); fil = null; modale.close();
    location.hash = "#/support"; toast(`Bienvenue, ${compte.nom}`);
  });
}

/* ---------- Routage ---------- */
const PAGES = { assistant: pageAssistant, tickets: pageTickets, connaissances: (...args) => pageConnaissances(...args), support: pageSupport, stats: pageStats, admin: pageAdmin };
function navigation(page) {
  const liens = [["assistant", "Obtenir de l'aide"], ["tickets", "Mes demandes"], ["connaissances", "Guides pratiques"]];
  if (estSupport()) liens.splice(1, 2, ["support", "Espace technicien"], ["stats", "Statistiques"]);
  if (estAdmin()) liens.push(["admin", "Administration"]);
  $("#nav").innerHTML = liens.map(([k, v]) => `<a href="#/${k}" class="${k === page ? "actif" : ""}">${v}</a>`).join("");
  $("#session").innerHTML = compte ? `<span>${esc(compte.nom)} · ${ROLES[compte.role]}</span><button class="btn sm">Déconnexion</button>` : `<button class="btn sm">Espace technicien</button>`;
  $("#session button").onclick = compte ? deconnecter : formulaireConnexion;
}
let rendu = 0;
async function router() {
  const [page = "assistant", sous] = location.hash.replace(/^#\/?/, "").split("/").filter(Boolean);
  if (!PAGES[page] || (["support", "stats"].includes(page) && !estSupport()) || (page === "admin" && !estAdmin())) { location.hash = "#/assistant"; return; }
  navigation(page);
  const n = ++rendu;
  if (page !== "assistant") app.innerHTML = `<p class="chargement">Chargement…</p>`;
  try { await PAGES[page](sous, () => n === rendu); }
  catch (e) {
    if (n !== rendu) return;
    app.innerHTML = `<div class="alerte err" role="alert">${esc(e.message)}</div><button class="btn" id="reessayer">Réessayer</button>`;
    $("#reessayer").onclick = router;
  }
}
window.addEventListener("hashchange", () => { window.scrollTo(0, 0); router(); });

/* ---------- Assistant ---------- */
let fil = null; // état du dialogue en cours, conservé pendant la navigation

const bulle = (html, cls = "") => `<div class="msg ${cls}">${cls ? "" : '<div class="avatar">IA</div>'}<div class="bulle">${html}</div></div>`;
const sourceHtml = (s) => `<div class="source">Guide utilisé : <button class="lien" data-source="${s.article_id}">${esc(s.titre)}</button> (réf. ${esc(s.reference)}, mis à jour le ${new Date(s.modifie_le).toLocaleDateString("fr-FR")})</div>`;

document.addEventListener("click", (e) => { const b = e.target.closest("[data-source]"); if (b) agir(null, () => voirArticle(b.dataset.source)); });

function pageAssistant() {
  if (fil) return dessinerFil();
  pageAccueil();
}

function demarrerFil(inc, res) {
  fil = { inc, res, i: 0, etape: 0, phase: res.repli ? "fin" : "guide", histo: [], ticket: res.ticket, resolu: null, note: 0 };
  if (location.hash === "#/assistant") dessinerFil(); else location.hash = "#/assistant";
}

function titreProbleme({ inc, res }) {
  if (res.suggestions.length) return res.suggestions[0].titre;
  const d = inc.description;
  return d.length > 70 ? d.slice(0, 70).replace(/\s+\S*$/, "") + "…" : d;
}
function dessinerFil() {
  const { inc, res } = fil;
  let h = bulle(`<div class="doux petit">${materiel(inc)}${inc.message_erreur ? " · Erreur : " + esc(inc.message_erreur) : ""}</div>${esc(inc.description)}`, "moi");
  let intro = inc.secret_masque ? `<div class="alerte">Nous avons caché une information qui ressemblait à un mot de passe. Ne l'écrivez pas ici.</div>` : "";
  if (res.erreur_modele) intro += `<p>L'assistant ne peut pas vous répondre pour le moment.</p>`;
  else intro += `<p>Voici ce que nous avons compris :</p><div class="diag">
    <div><small>Type de problème</small><b>${res.categorie === "indeterminee" ? "À préciser" : esc(res.categorie_libelle)}</b></div>
    <div><small>Niveau d'urgence</small>${urgence(res.priorite)}${RAISONS_USER[inc.raison_priorite] ? `<small>${RAISONS_USER[inc.raison_priorite]}</small>` : ""}</div>
    ${res.repli ? "" : `<div><small>Notre estimation</small><b>${fiabilite(res.confiance)}</b></div>`}</div>`;
  if (res.repli) intro += `<p>${res.erreur_modele ? "" : res.motif_repli === "suggestions_inefficaces" ? "Vous avez essayé toutes les solutions proposées. " : "Nous n'avons pas trouvé de solution fiable pour ce problème. "}Un technicien va vous aider.</p><p class="doux">En attendant :</p><ul>${res.conseils.map((c) => `<li>${esc(c)}</li>`).join("")}</ul>`;
  else intro += `<p>${res.suggestions.length > 1 ? `Nous avons trouvé ${res.suggestions.length} solutions possibles.` : "Nous avons trouvé une solution possible."} Suivez les étapes une par une.</p>`;
  h += bulle(intro);
  const contexte = h; h = "";
  h += fil.histo.map(([cls, html]) => bulle(html, cls)).join("");

  const s = res.suggestions[fil.i];
  if (fil.phase === "guide") {
    const n = s.etapes.length, k = fil.etape, der = k === n - 1, d = s.details;
    h += bulle(`<div class="ligne espace"><h3>${esc(s.titre)}</h3><span class="badge">${fiabilite(s.score)}</span></div>
      <p class="doux">${esc(s.resume)}</p>${sourceHtml(s.source)}
      <div class="ligne espace petit"><b>Étape ${k + 1} sur ${n}</b>${res.suggestions.length > 1 ? `<span class="doux">Solution ${fil.i + 1} sur ${res.suggestions.length}</span>` : ""}</div>
      <div class="progres"><i style="width:${((k + 1) / n) * 100}%"></i></div>
      <div class="etape" id="etape">${esc(s.etapes[k])}</div>
      <div class="ligne">${k > 0 ? '<button class="btn" id="prec">← Précédente</button>' : ""}${der ? "" : '<button class="btn prim" id="suiv">Étape suivante →</button>'}</div>
      <div class="question"><p><b>Le problème est-il résolu ?</b></p><div class="ligne">
        <button class="btn ok" id="oui">✓ Résolu</button><button class="btn ko" id="non">✗ Toujours en panne</button></div>
        ${der ? "" : '<p class="doux petit mt">« Toujours en panne » vous fait passer à l\'étape suivante.</p>'}</div>
      ${estSupport() ? `<details class="mt"><summary>Pourquoi cette suggestion ?</summary><p class="petit doux">Similarité sémantique : ${d.similarite_semantique} · Similarité lexicale : ${d.similarite_lexicale} · Probabilité de la catégorie : ${pct(d.probabilite_categorie)}${d.ajustement_compatibilite ? " · Compatibilité partielle avec votre matériel" : ""} · Modèle : ${esc(res.modele)}</p></details>` : ""}
      <p class="mt petit"><button class="lien" id="humain">Contacter un technicien</button></p>`);
  } else if (fil.phase === "avis") {
    h += bulle(`<h3>Votre avis sur « ${esc(s.titre)} »</h3><form id="f-avis">
      <div class="petit"><b>Cette aide vous a-t-elle été utile ?</b></div>
      <div class="etoiles">${[1, 2, 3, 4, 5].map((v) => `<button type="button" data-n="${v}" class="${v <= fil.note ? "on" : ""}" aria-label="${v} sur 5">★</button>`).join("")}</div>
      <label class="coche"><input type="checkbox" name="obsolete">Ce guide ne semble plus à jour</label>
      <label>Commentaire <span class="aide">(facultatif)</span><input name="commentaire" maxlength="1000"></label>
      <div class="ligne"><button class="btn prim" type="submit">Envoyer</button><button class="btn" type="button" id="passer">Passer</button></div></form>`);
  } else if (fil.phase === "choix") {
    h += bulle(`<p>Voulez-vous essayer une autre solution : <b>${esc(s.titre)}</b> ?</p><div class="ligne">
      <button class="btn prim" id="autre">Essayer cette solution</button><button class="btn" id="humain">Contacter un technicien</button></div>`);
  } else {
    const t = fil.ticket;
    h += bulle((t ? `<h3>Votre demande a été envoyée</h3><p>Un technicien va s'en occuper. Vous trouverez sa réponse dans « Mes demandes ».</p>
      <p>Numéro : <b>${esc(t.numero)}</b> · Niveau d'urgence : ${urgence(t.priorite)} · ${statutUser(t.statut)}</p>` : `<h3>Ravi d'avoir pu vous aider !</h3><p>Votre demande est marquée comme résolue.</p>`)
      + `<div class="ligne"><button class="btn prim" id="nouveau">Nouvelle demande</button><a class="btn" href="#/${estSupport() ? "support" : "tickets"}">${estSupport() ? "Espace technicien" : "Voir mes demandes"}</a></div>`);
  }
  app.innerHTML = `<div class="page-diag"><div class="ligne espace mb"><div><h1>${esc(titreProbleme(fil))}</h1><span class="doux petit">Demande n° ${inc.id}</span></div>${fil.phase !== "fin" ? '<button class="btn sm" id="nouveau">Recommencer</button>' : ""}</div><div class="diag-cols"><div class="fil">${contexte}</div><div class="fil">${h}</div></div></div>`;
  const on = (id, fn) => { const b = $("#" + id); if (b) b.onclick = () => fn(b); };
  on("nouveau", () => { fil = null; pageAssistant(); });
  on("prec", () => { fil.etape--; dessinerFil(); });
  on("suiv", () => { fil.etape++; dessinerFil(); });
  on("oui", () => versAvis(true));
  on("non", () => { if (fil.etape < s.etapes.length - 1) { fil.etape++; dessinerFil(); } else versAvis(false); });
  on("autre", () => { fil.phase = "guide"; dessinerFil(); });
  on("humain", (b) => agir(b, async () => {
    fil.ticket = await api(`/incidents/${inc.id}/escalader`, { methode: "POST", corps: {} });
    fil.histo.push(["moi", "Je préfère contacter un technicien."]); fil.phase = "fin"; dessinerFil();
  }));
  if (fil.phase === "avis") {
    $$("[data-n]").forEach((b) => (b.onclick = () => { fil.note = +b.dataset.n; $$("[data-n]").forEach((x) => x.classList.toggle("on", +x.dataset.n <= fil.note)); }));
    const f = $("#f-avis");
    soumettre(f, (d) => envoyerAvis({ note: fil.note || null, obsolete: !!d.obsolete, commentaire: d.commentaire }));
    on("passer", (b) => agir(b, () => envoyerAvis({})));
  }
  if (!fil.histo.length) window.scrollTo(0, 0);
  else if (fil.etape === 0 || fil.phase !== "guide") $(".msg:last-child").scrollIntoView({ behavior: "smooth", block: "nearest" });
}
function versAvis(resolu) {
  const s = fil.res.suggestions[fil.i];
  fil.resolu = resolu; fil.note = 0; fil.phase = "avis";
  fil.histo.push(["", `<b>${esc(s.titre)}</b>${sourceHtml(s.source)}<span class="doux petit">${pluriel(fil.etape + 1, "étape suivie", "étapes suivies")} sur ${s.etapes.length}</span>`]);
  fil.histo.push(["moi", resolu ? "C'est résolu, merci !" : "C'est toujours en panne."]);
  dessinerFil();
}
async function envoyerAvis(extra) {
  const s = fil.res.suggestions[fil.i];
  const r = await api("/assistance/feedback", { methode: "POST", corps: { incident_id: fil.inc.id, article_id: s.article_id, resolu: fil.resolu, etapes_suivies: fil.etape + 1, ...extra } });
  if (r.secret_masque) toast("Nous avons caché une information secrète dans votre commentaire.");
  if (r.statut_incident === "en_assistance") {
    fil.i = fil.res.suggestions.findIndex((x) => r.suggestions_restantes.includes(x.article_id));
    fil.etape = 0; fil.phase = "choix";
  } else {
    fil.ticket = r.ticket; fil.phase = "fin";
    if (r.ticket) fil.histo.push(["", "Ces étapes n'ont pas suffi. Nous avons envoyé votre demande à un technicien, avec ce que vous avez déjà essayé."]);
  }
  dessinerFil();
}

/* ---------- Tickets ---------- */
const carteTicket = (t) => !estSupport() ? `<div class="carte item" tabindex="0" role="button" data-t="${t.id}">
  <div class="ligne espace"><b>${esc(t.description)}</b>${statutUser(t.statut)}</div>
  <div class="doux petit">Demande ${esc(t.numero)} · ${date(t.cree_le)} · ${esc(motif(t))}</div></div>` : `<div class="carte item" tabindex="0" role="button" data-t="${t.id}">
  <div class="ligne espace"><b>${esc(t.numero)}</b><div class="ligne">${badge(t.priorite)}${badge(t.statut)}</div></div>
  <p style="margin:.4rem 0">${esc(t.description)}</p>
  <div class="doux petit">${esc(t.categorie_libelle)} · ${esc(t.motif_libelle)} · ${date(t.cree_le)}${t.assigne_a ? " · Suivi par " + esc(t.assigne_a) : ""}</div></div>`;
function lierClic(racine, attr, fn) {
  $$(`[${attr}]`, racine).forEach((el) => {
    el.onclick = () => agir(null, () => fn(el.getAttribute(attr)));
    el.onkeydown = (e) => { if (e.key === "Enter") el.click(); };
  });
}
async function voirTicket(id) {
  const t = await api(`/tickets/${id}`);
  const gestion = estSupport();
  if (!gestion) {
    ouvrir(`<h2>Demande ${esc(t.numero)}</h2><div class="ligne mb">${statutUser(t.statut)}</div>
    <dl><dt>Votre problème</dt><dd>${esc(t.description)}</dd>
    ${t.message_erreur ? `<dt>Message d'erreur</dt><dd>${esc(t.message_erreur)}</dd>` : ""}
    <dt>Appareil</dt><dd>${materiel(t)}</dd>
    <dt>Pourquoi un technicien ?</dt><dd>${esc(motif(t))}</dd>
    <dt>Niveau d'urgence</dt><dd>${urgence(t.priorite)}</dd>
    ${t.commentaire ? `<dt>Commentaire</dt><dd>${esc(t.commentaire)}</dd>` : ""}
    <dt>Envoyée le</dt><dd>${date(t.cree_le)}</dd><dt>Mise à jour le</dt><dd>${date(t.modifie_le)}</dd></dl>
    ${t.essais.length ? `<h3>Solutions essayées</h3><ul>${t.essais.map((e) => `<li>${esc(e.titre)}</li>`).join("")}</ul>` : ""}
    ${t.resolution ? `<div class="alerte info"><b>Réponse du technicien :</b> ${esc(t.resolution)}</div>` : `<p class="doux">Le technicien vous répondra ici.</p>`}`);
    return;
  }
  ouvrir(`<h2>Ticket ${esc(t.numero)}</h2><div class="ligne mb">${badge(t.priorite)}${badge(t.statut)}</div>
  <dl><dt>Description</dt><dd>${esc(t.description)}</dd>
  ${t.message_erreur ? `<dt>Message d'erreur</dt><dd>${esc(t.message_erreur)}</dd>` : ""}
  <dt>Matériel</dt><dd>${EQUIPEMENTS[t.equipement]} · ${SYSTEMES[t.systeme]}</dd>
  <dt>Catégorie</dt><dd>${esc(t.categorie_libelle)}</dd>
  <dt>Motif</dt><dd>${esc(t.motif_libelle)}${gestion && t.confiance != null ? ` (confiance ${pct(t.confiance)})` : ""}</dd>
  ${t.commentaire ? `<dt>Commentaire</dt><dd>${esc(t.commentaire)}</dd>` : ""}
  <dt>Créé le</dt><dd>${date(t.cree_le)}</dd><dt>Mis à jour le</dt><dd>${date(t.modifie_le)}</dd>
  <dt>Technicien</dt><dd>${esc(t.assigne_a || "Pas encore assigné")}</dd></dl>
  ${t.essais.length ? `<h3>Procédures essayées</h3><ul>${t.essais.map((e) => `<li>${esc(e.reference)} · ${esc(e.titre)} ${e.note ? `(${e.note}/5)` : ""} ${e.obsolete ? badge("att", "Signalée obsolète") : ""}${e.commentaire ? `<br><span class="doux petit">${esc(e.commentaire)}</span>` : ""}</li>`).join("")}</ul>` : ""}
  ${gestion ? `<form><div class="grille"><label>Statut<select name="statut">${options({ ouvert: "Ouvert", en_cours: "En cours", resolu: "Résolu" }, t.statut === "ouvert" ? "en_cours" : t.statut)}</select></label>
    <label>Priorité<select name="priorite">${options(PRIORITES, t.priorite)}</select></label></div>
    <label>Résolution <span class="aide">(visible par l'utilisateur)</span><textarea name="resolution" maxlength="2000">${esc(t.resolution)}</textarea></label>
    <div class="ligne"><button class="btn prim" type="submit">Enregistrer</button><button class="btn" type="button" id="vers-art">Créer un article à partir de ce ticket</button></div></form>`
    : t.resolution ? `<div class="alerte info"><b>Réponse du support :</b> ${esc(t.resolution)}</div>` : `<p class="doux">Le support vous répondra ici.</p>`}`);
  if (gestion) {
    soumettre($("form", modale), async (d) => { await api(`/tickets/${id}`, { methode: "PATCH", corps: d }); modale.close(); toast("Ticket mis à jour"); router(); });
    $("#vers-art").onclick = () => agir(null, () => editerArticle({ titre: t.description.slice(0, 150), categorie: t.categorie, resume: t.description, etapes: $("[name=resolution]", modale).value.split("\n").filter((x) => x.trim()) }));
  }
}

async function pageTickets(_, actif) {
  const [tickets, incidents] = await Promise.all([api("/tickets"), api("/incidents")]);
  if (!actif()) return;
  const autres = incidents.filter((i) => !i.ticket);
  app.innerHTML = `<h1>Mes demandes</h1><p class="sous">Suivez ici vos demandes et lisez les réponses des techniciens.</p>
  <h2>Demandes envoyées à un technicien</h2><div id="lt">${tickets.map(carteTicket).join("") || `<div class="carte vide">Vous n'avez envoyé aucune demande à un technicien.<br><a class="btn prim mt" href="#/assistant">Obtenir de l'aide</a></div>`}</div>
  ${autres.length ? `<h2 class="mt">Demandes traitées avec l'assistant</h2><div class="carte tableau"><table><tr><th>Date</th><th>Problème</th><th>Type</th><th>État</th><th></th></tr>
  ${autres.map((i) => `<tr><td>${date(i.cree_le)}</td><td>${esc(i.description)}</td><td>${i.categorie === "indeterminee" ? "À préciser" : esc(i.categorie_libelle)}</td><td>${statutUser(i.statut)}</td><td>${i.statut !== "resolu" ? `<button class="btn sm" data-r="${i.id}">Reprendre</button>` : ""}</td></tr>`).join("")}</table></div>` : ""}`;
  lierClic($("#lt"), "data-t", voirTicket);
  $$("[data-r]").forEach((b) => (b.onclick = () => agir(b, async () => {
    const inc = autres.find((i) => i.id === +b.dataset.r);
    demarrerFil(inc, await api("/assistance/rechercher", { methode: "POST", corps: { incident_id: inc.id } }));
  })));
}

/* ---------- Espace technicien ---------- */
const onglets = (base, o, cur) => `<div class="onglets">${Object.entries(o).map(([k, v]) => `<a href="#/${base}/${k}" class="${k === cur ? "actif" : ""}">${v}</a>`).join("")}</div>`;

async function pageSupport(sous = "tickets", actif) {
  app.innerHTML = `<h1 class="mb">Espace technicien</h1>${onglets("support", { tickets: "Tickets", articles: "Articles", recurrences: "Problèmes récurrents" }, sous)}<div id="zone"><p class="chargement">Chargement…</p></div>
  <p class="doux petit mt"><a href="/docs" target="_blank" rel="noopener">Documentation de l'API</a> · Dernier appel : <code id="trace">${esc(dernierAppel)}</code></p>`;
  const z = $("#zone");
  if (sous === "articles") return listeArticles(z);
  if (sous === "recurrences") return recurrences(z);
  const tickets = await api("/tickets");
  if (!actif()) return;
  const nb = (s) => tickets.filter((t) => t.statut === s).length;
  z.innerHTML = `<div class="filtres"><input id="q" type="search" placeholder="Rechercher un ticket…" aria-label="Rechercher"><select id="fs" aria-label="Statut">${options({ actifs: `À traiter (${nb("ouvert") + nb("en_cours")})`, ouvert: `Ouverts (${nb("ouvert")})`, en_cours: `En cours (${nb("en_cours")})`, resolu: `Résolus (${nb("resolu")})`, tous: "Tous" }, "actifs")}</select></div><div id="lt"></div>`;
  const afficher = () => {
    const q = $("#q").value.toLowerCase(), s = $("#fs").value;
    const l = tickets.filter((t) => (s === "tous" || t.statut === s || (s === "actifs" && t.statut !== "resolu")) && `${t.numero} ${t.description} ${t.categorie_libelle}`.toLowerCase().includes(q));
    $("#lt").innerHTML = l.map(carteTicket).join("") || `<div class="carte vide">Aucun ticket dans cette vue.</div>`;
    lierClic($("#lt"), "data-t", voirTicket);
  };
  $("#q").oninput = afficher; $("#fs").onchange = afficher; afficher();
}

async function recurrences(z, jours = 30, minimum = 3) {
  const r = await api(`/statistiques/recurrences?jours=${jours}&minimum=${minimum}`);
  const tend = { hausse: badge("ko", "↗ En hausse"), baisse: badge("ok", "↘ En baisse"), stable: badge("x", "→ Stable") };
  z.innerHTML = `<form class="filtres"><select name="jours" aria-label="Période">${options({ 7: "7 derniers jours", 30: "30 derniers jours", 90: "90 derniers jours" }, String(jours))}</select>
    <select name="minimum" aria-label="Minimum">${options({ 2: "Au moins 2 tickets", 3: "Au moins 3 tickets", 5: "Au moins 5 tickets" }, String(minimum))}</select><button class="btn" type="submit">Analyser</button></form>
    <p class="doux">${r.tickets_analyses} tickets analysés, ${r.groupes.length} problème(s) récurrent(s) détecté(s) par regroupement sémantique.</p>
    <div class="cartes">${r.groupes.map((g) => `<div class="carte"><div class="ligne espace"><h3>${esc(g.article_lie?.titre || g.probleme)}</h3><div class="ligne">${badge("haute", g.occurrences + " tickets")}${tend[g.tendance]}</div></div>
    <p class="doux petit">${esc(g.categorie)} · ${g.ouverts} encore ouvert(s) · Dernier le ${date(g.derniere)} · Cohésion ${g.cohesion}</p>
    <ul class="petit">${g.exemples.map((e) => `<li>« ${esc(e)} »</li>`).join("")}</ul>
    <div class="alerte info" style="margin:0">${esc(g.recommandation)} ${g.article_lie ? `<button class="lien" data-source="${g.article_lie.id}">Voir l'article</button>` : ""}</div></div>`).join("") || `<div class="carte vide">Aucun problème récurrent sur cette période.</div>`}</div>`;
  soumettre($("form", z), (d) => recurrences(z, +d.jours, +d.minimum));
}

/* ---------- Statistiques ---------- */
async function pageStats(_, actif) {
  const s = await api("/statistiques");
  if (!actif()) return;
  const kpi = (v, l) => `<div class="kpi"><b>${v}</b><span>${l}</span></div>`;
  const maxC = Math.max(1, ...s.par_categorie.map((c) => c.total)), maxJ = Math.max(1, ...s.evolution.map((j) => j.total));
  const maxF = Math.max(1, ...s.incidents_frequents.map((f) => f.occurrences));
  const t = s.tickets_par_statut;
  app.innerHTML = `<h1>Statistiques</h1><p class="sous">Activité du support et efficacité de l'assistance automatique.</p>
  <div class="grille kpis mb">${kpi(s.total_incidents, "Incidents déclarés")}${kpi(pct(s.taux_resolution_assistee), "Taux de résolution assistée")}${kpi(s.resolus_par_assistant, "Résolus par l'assistant")}${kpi(s.escalades, "Escaladés au support")}${kpi(s.note_moyenne ? s.note_moyenne + "/5" : "–", "Utilité moyenne")}${kpi(s.signalements_obsoletes, "Signalements d'obsolescence")}</div>
  <div class="grille2 stats">
    <div class="carte barres"><h2>Incidents par catégorie</h2><p class="legende petit doux"><i style="background:var(--prim);margin-left:0"></i>Résolus par l'assistant<i style="background:#f0c98a"></i>Autres</p>
    ${s.par_categorie.map((c) => `<div class="l"><div class="ligne espace petit"><span>${esc(c.libelle)}</span><span><b>${c.total}</b> · ${pct(c.taux_resolution)} résolus</span></div><div class="piste" style="width:${(c.total / maxC) * 100}%"><i style="width:${(c.resolus / c.total) * 100}%"></i></div></div>`).join("") || '<p class="doux">Aucune donnée.</p>'}</div>
    <div class="carte barres"><h2>Incidents les plus fréquents</h2>
    ${s.incidents_frequents.map((f) => `<div class="l"><div class="ligne espace petit"><button class="lien" data-source="${f.id}">${esc(f.titre)}</button><b>${f.occurrences}</b></div><div class="piste neutre"><i style="width:${(f.occurrences / maxF) * 100}%"></i></div></div>`).join("") || '<p class="doux">Aucune donnée.</p>'}</div>
    <div class="carte"><h2>14 derniers jours</h2><div class="histo">${s.evolution.map((j) => `<div title="${j.jour} : ${j.total} incident(s), ${j.resolus} résolu(s)" style="height:${(j.total / maxJ) * 100}%"><i style="height:${j.total ? (j.resolus / j.total) * 100 : 0}%"></i></div>`).join("")}</div>
    <div class="ligne espace petit doux"><span>${new Date(s.evolution[0].jour).toLocaleDateString("fr-FR")}</span><span>Aujourd'hui</span></div></div>
    <div class="carte"><h2>Tickets et priorités</h2><div class="ligne mb">${["ouvert", "en_cours", "resolu"].map((k) => badge(k, `${STATUTS[k]} : ${t[k] || 0}`)).join("")}</div>
    <div class="ligne mb">${Object.keys(PRIORITES).map((k) => badge(k, `${PRIORITES[k]} : ${s.par_priorite[k] || 0}`)).join("")}</div>
    <h3>Motifs d'escalade</h3><table>${s.tickets_par_motif.map((m) => `<tr><td>${esc(m.motif)}</td><td><b>${m.total}</b></td></tr>`).join("")}</table>
    ${s.erreurs_modele ? `<p class="petit doux mt">Erreurs du modèle : ${s.erreurs_modele}</p>` : ""}</div>
  </div>`;
}

/* ---------- Administration ---------- */
async function pageAdmin(sous = "categories", actif) {
  app.innerHTML = `<h1 class="mb">Administration</h1>${onglets("admin", { categories: "Catégories", comptes: "Comptes", articles: "Contenus", journal: "Journal des appels" }, sous)}<div id="zone"></div>`;
  const z = $("#zone");
  if (sous === "articles") return listeArticles(z);
  if (sous === "categories") await gestionCategories(z, actif);
  else if (sous === "comptes") await gestionComptes(z, actif);
  else {
    z.innerHTML = `<form class="filtres"><input name="rid" placeholder="Identifiant de requête (X-Request-ID)" aria-label="Identifiant de requête"><button class="btn" type="submit">Rechercher</button></form><div id="lj" class="carte tableau plein"></div>`;
    const charger = async (rid = "") => {
      const l = await api("/journal" + (rid ? `?requete_id=${encodeURIComponent(rid.trim())}` : ""));
      $("#lj").innerHTML = l.length ? `<table><tr><th>Date</th><th>Requête</th><th>Appel</th><th>Statut</th><th>Durée</th><th>Acteur</th></tr>${l.map((x) => `<tr><td>${date(x.horodatage)}</td><td><code>${esc(x.requete_id)}</code></td><td>${esc(x.methode)} ${esc(x.chemin)}</td><td>${badge(x.statut < 400 ? "ok" : "ko", x.statut)}</td><td>${x.duree_ms} ms</td><td>${esc(x.acteur)}<br><span class="doux petit">${esc(x.role)}</span></td></tr>`).join("")}</table>` : `<p class="vide">Aucun appel trouvé.</p>`;
    };
    soumettre($("form", z), (d) => charger(d.rid));
    await charger();
  }
}

/* ---------- Démarrage ---------- */
document.addEventListener("DOMContentLoaded", async () => {
  try { if (!invite) await ouvrirSession(); router(); }
  catch (e) { app.innerHTML = `<div class="alerte err" role="alert">${esc(e.message)}</div><button class="btn" id="reessayer">Réessayer</button>`; $("#reessayer").onclick = () => location.reload(); }
});
