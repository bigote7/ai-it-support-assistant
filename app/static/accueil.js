"use strict";
/* Page d'accueil « Obtenir de l'aide ». */

const SUJETS = [
  { nom: "Wi-Fi", cat: "reseau", equipement: "ordinateur", texte: "Impossible de me connecter au Wi-Fi du bureau depuis ce matin." },
  { nom: "Imprimante", cat: "impression", equipement: "imprimante", texte: "Une feuille est coincée dans l'imprimante." },
  { nom: "E-mails", cat: "messagerie", equipement: "ordinateur", texte: "Je n'arrive plus à envoyer d'e-mails, ils restent dans la boîte d'envoi." },
  { nom: "Écran bleu", cat: "systeme", equipement: "ordinateur", systeme: "windows", texte: "Mon ordinateur a affiché un écran bleu, puis il a redémarré." },
  { nom: "Autre problème", cat: "", equipement: "ordinateur", texte: "" },
];
const SYSTEMES_PAR_APPAREIL = { ordinateur: ["windows", "macos", "linux"], smartphone: ["android", "ios"] };
const NOMS_SYSTEMES = { ...SYSTEMES, macos: "macOS (Mac)", ios: "iOS (iPhone, iPad)" };
const APPAREILS = { ...EQUIPEMENTS, peripherique: "Écran, clavier…" };
const MARCHE = [
  ["crayon", "Décrivez", "Expliquez avec vos mots ce qui ne marche pas."],
  ["liste", "Suivez les étapes", "Nous vous proposons une solution, une étape à la fois."],
  ["casque", "Un technicien prend le relais", "Si le problème continue, un technicien s'en occupe."],
];

function pageAccueil() {
  app.innerHTML = `<div class="ui flex w-full flex-1 flex-col">
  <section class="relative overflow-hidden rounded-2xl bg-linear-to-br from-foret-950 via-foret-800 to-brand-800 px-5 pt-4 pb-11 text-center text-white sm:px-8 sm:pt-5 sm:pb-12">
    <div class="fond-grille pointer-events-none absolute inset-0"></div>
    <div class="pointer-events-none absolute -top-24 -right-16 size-64 rounded-full bg-brand-400/25 blur-3xl"></div>
    <h1 class="relative text-[clamp(1.4rem,1rem+1.4vw,2.25rem)] leading-tight font-bold tracking-tight text-balance">Comment pouvons-nous vous aider ?</h1>
    <p class="relative mx-auto mt-1.5 max-w-xl text-brand-50/90">Dites-nous ce qui ne va pas. Nous vous aidons étape par étape.</p>
  </section>

  <form id="f-inc" novalidate class="relative mx-2 -mt-8 flex flex-1 flex-col rounded-2xl border border-slate-200/80 bg-white p-4 shadow-flottant sm:mx-5 sm:p-6">
   <div class="grid flex-1 gap-5 lg:grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)] lg:gap-8">
    <div class="flex min-w-0 flex-col">
      <label for="description" class="mb-2 block text-lg font-bold text-slate-900">Quel est votre problème ?</label>
      <textarea id="description" name="description" rows="3" maxlength="2000" required aria-describedby="aide-secret e-description"
        placeholder="Par exemple : mon ordinateur est très lent depuis ce matin." class="ui-champ min-h-28 flex-1 p-4 text-lg leading-relaxed lg:resize-none"></textarea>
      <p class="mt-1.5 text-base font-medium text-rose-700 empty:hidden" id="e-description" role="alert"></p>
      <p id="aide-secret" class="mt-1.5 flex items-start gap-2 text-slate-600">${ico("cadenas", "mt-1 size-4")}<span>N'écrivez jamais votre mot de passe ni vos codes secrets.</span></p>

      <p id="t-sujets" class="mt-4 mb-2 font-semibold text-slate-800">Ou choisissez un exemple :</p>
      <div class="grid grid-cols-2 gap-2 sm:grid-cols-5" role="group" aria-labelledby="t-sujets">
        ${SUJETS.map((s, i) => `<button type="button" data-ex="${i}" aria-pressed="false" class="group flex min-h-11 items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-2 py-2 text-center leading-tight font-semibold last:col-span-2 sm:flex-col sm:last:col-span-1 text-slate-800 shadow-xs transition duration-200 hover:border-brand-400 hover:shadow-carte aria-pressed:border-brand-600 aria-pressed:bg-brand-50 aria-pressed:ring-1 aria-pressed:ring-brand-600">
          <span class="grid size-8 place-items-center rounded-lg ring-1 ring-inset ${theme(s.cat)[1]}">${ico(s.cat ? theme(s.cat)[0] : "aide", "size-4.5")}</span>${s.nom}</button>`).join("")}
      </div>
    </div>

    <div class="flex min-w-0 flex-col justify-between gap-4 border-t border-slate-100 pt-5 lg:border-t-0 lg:border-l lg:pt-0 lg:pl-8">
      <fieldset><legend class="mb-2 text-lg font-bold text-slate-900">Quel appareil utilisez-vous ?</legend>
        <div class="grid grid-cols-1 gap-2 min-[420px]:grid-cols-2 xl:grid-cols-3">${Object.entries(APPAREILS).map(([k, v]) => choix("radio", "equipement", k, k === "ordinateur", `${ico(ICO_EQUIP[k], "size-4.5")}<span>${v}</span>`, "px-3 py-1.5 last:odd:col-span-full xl:last:odd:col-span-2")).join("")}</div></fieldset>
      <fieldset><legend class="text-lg font-bold text-slate-900">Quel système ?</legend>
        <p id="aide-sys" class="mb-2 text-slate-600"></p>
        <div id="systemes" class="grid grid-cols-[repeat(auto-fit,minmax(8.5rem,1fr))] gap-2"></div></fieldset>
      <div class="rounded-xl border border-slate-200 bg-slate-50/70">
        <button type="button" id="ouvrir-err" aria-expanded="false" aria-controls="zone-err" class="group flex min-h-11 w-full items-center gap-2.5 rounded-xl px-3.5 text-left font-semibold text-slate-800 transition hover:bg-slate-100">
          <span class="text-amber-700">${ico("alerte")}</span><span class="flex-1">J'ai un message d'erreur</span>${ico("bas", "size-5 transition duration-200 group-aria-expanded:rotate-180")}</button>
        <div id="zone-err" hidden class="animate-monte px-3.5 pb-3.5">
          <label for="message_erreur" class="mb-1.5 block text-slate-700">Recopiez le message affiché à l'écran</label>
          <input id="message_erreur" name="message_erreur" maxlength="500" autocomplete="off" placeholder="Par exemple : Accès refusé" class="ui-champ">
        </div>
      </div>
      <div>
        <div id="err-inc" role="alert" hidden class="mb-3 rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-rose-800"></div>
        <button type="submit" class="ui-btn ui-btn-prim min-h-12 w-full text-lg">${ico("loupe")}<span>Trouver une solution</span></button>
      </div>
    </div>
   </div>
  </form>

  <section class="mt-4" aria-labelledby="t-marche">
    <h2 id="t-marche" class="mb-3 text-center text-xl font-bold tracking-tight text-slate-900">Comment ça marche</h2>
    <ol class="grid gap-3 md:grid-cols-3">${MARCHE.map(([i, t, d], n) => `<li class="ui-carte flex items-start gap-3 p-4">
      <span class="grid size-10 shrink-0 place-items-center rounded-xl bg-linear-to-br from-brand-600 to-foret-800 text-white shadow-md shadow-brand-900/20">${ico(i)}</span>
      <div class="min-w-0"><h3 class="font-bold text-slate-900"><span class="text-brand-700">${n + 1}.</span> ${t}</h3><p class="text-slate-600">${d}</p></div></li>`).join("")}</ol>
  </section></div>`;

  const f = $("#f-inc"), desc = f.elements.description, err = f.elements.message_erreur;
  const eDesc = $("#e-description"), errGen = $("#err-inc"), bascule = $("#ouvrir-err"), zoneErr = $("#zone-err");
  const btn = $("[type=submit]", f), libBtn = btn.innerHTML;

  const majSystemes = (voulu) => {
    const eq = f.elements.equipement.value, admis = SYSTEMES_PAR_APPAREIL[eq] || Object.keys(SYSTEMES).filter((k) => k !== "autre");
    const choisi = admis.includes(voulu) ? voulu : "autre";
    $("#aide-sys").textContent = eq === "imprimante" || eq === "peripherique" ? "Indiquez le système de l'appareil auquel il est relié." : "En cas de doute, gardez « Je ne sais pas ».";
    $("#systemes").innerHTML = ["autre", ...admis].map((k) => choix("radio", "systeme", k, k === choisi, NOMS_SYSTEMES[k], "justify-center px-2 py-1.5 text-center")).join("");
  };
  const ouvrirErr = (oui) => { bascule.setAttribute("aria-expanded", oui); zoneErr.hidden = !oui; };
  const marquer = (msg) => { eDesc.textContent = msg; msg ? desc.setAttribute("aria-invalid", "true") : desc.removeAttribute("aria-invalid"); };
  const selection = (i) => $$("[data-ex]", f).forEach((b) => b.setAttribute("aria-pressed", +b.dataset.ex === i));

  majSystemes("autre");
  f.addEventListener("change", (e) => { if (e.target.name === "equipement") majSystemes(f.elements.systeme.value); });
  bascule.onclick = () => { ouvrirErr(zoneErr.hidden); if (!zoneErr.hidden) err.focus(); };
  desc.oninput = () => { marquer(""); selection(-1); };
  $$("[data-ex]", f).forEach((b) => (b.onclick = () => {
    const i = +b.dataset.ex, s = SUJETS[i];
    selection(i); marquer("");
    if (s.texte || SUJETS.some((x) => x.texte === desc.value)) desc.value = s.texte;
    if (s.texte) { f.elements.equipement.value = s.equipement; majSystemes(s.systeme || f.elements.systeme.value); }
    desc.focus(); desc.setSelectionRange(desc.value.length, desc.value.length);
  }));

  f.onsubmit = async (e) => {
    e.preventDefault();
    if (btn.disabled) return;
    const d = donnees(f);
    d.description = d.description.trim();
    d.message_erreur = zoneErr.hidden ? "" : d.message_erreur.trim();
    errGen.hidden = true;
    if (d.description.length < 5 || (d.description.match(/\p{L}/gu) || []).length < 3) {
      marquer(d.description ? "Votre description est trop courte. Écrivez quelques mots sur votre problème." : "Vous n'avez rien écrit. Décrivez votre problème ou choisissez un exemple.");
      desc.focus(); return;
    }
    btn.disabled = true; f.setAttribute("aria-busy", "true");
    btn.innerHTML = `${ico("charge", "size-5 animate-spin")}<span>Recherche en cours…</span>`;
    try {
      const inc = await api("/incidents", { methode: "POST", corps: d });
      const res = await api("/assistance/rechercher", { methode: "POST", corps: { incident_id: inc.id } });
      demarrerFil(inc, res);
    } catch (x) {
      errGen.textContent = x.message; errGen.hidden = false;
      btn.disabled = false; f.removeAttribute("aria-busy"); btn.innerHTML = libBtn;
    }
  };
}
