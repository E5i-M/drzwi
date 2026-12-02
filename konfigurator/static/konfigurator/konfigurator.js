import { ScenaDrzwi, miniaturaSVG } from "./scena.js";

const K = JSON.parse(document.getElementById("katalog").textContent);
const form = document.getElementById("konfiguracja");
const csrf = document.querySelector("[name=csrfmiddlewaretoken]").value;
const po = (lista) => Object.fromEntries(lista.map((x) => [x.kod, x]));
const M = {
  modele: po(K.modele), kolory: po(K.kolory), przeszklenia: po(K.przeszklenia), szkla: po(K.szkla),
  uchwyty: po(K.uchwyty), wyposazenie: po(K.wyposazenie), okucia: po(K.okucia),
};
const RAL = Object.fromEntries(K.ral.flatMap((g) => g.kolory).map((k) => [k.kod, k]));
const BEZ_PANELI = new Set(K.wzory_bez_paneli);

// Kolor z oferty, z palety RAL ("ral-7016") albo indywidualny ("hex-a1b2c3")
function kolor(kod) {
  if (!kod) return null;
  if (M.kolory[kod]) return { ...M.kolory[kod], krotko: M.kolory[kod].nazwa };
  if (RAL[kod]) return { kod, hex: RAL[kod].hex, faktura: "gladka", nazwa: `RAL ${RAL[kod].nr} ${RAL[kod].nazwa}`, krotko: `RAL ${RAL[kod].nr}` };
  if (/^hex-[0-9a-f]{6}$/.test(kod)) {
    const hex = `#${kod.slice(4)}`;
    return { kod, hex, faktura: "gladka", nazwa: `Kolor indywidualny ${hex.toUpperCase()}`, krotko: hex.toUpperCase() };
  }
  return null;
}

// Otoczenie podglądu: gotowe warianty albo kolor z palety (wtedy tynk / farba w tym kolorze)
const POLA_OTOCZENIA = ["elewacja", "sciany_wew", "podloga"];
function otoczenie(pole, kod) {
  const gotowy = K.otoczenie[pole].find((o) => o.kod === kod);
  if (gotowy) return { ...gotowy, krotko: gotowy.nazwa };
  const k = kolor(kod);
  if (k && !M.kolory[kod]) return { kod, hex: k.hex, typ: pole === "elewacja" ? "tynk" : "farba", nazwa: k.nazwa, krotko: k.krotko };
  return otoczenie(pole, K.otoczenie_domyslne[pole]);
}

const zl = new Intl.NumberFormat("pl-PL", { style: "currency", currency: "PLN", maximumFractionDigits: 0, useGrouping: "always" });

document.querySelectorAll(".miniatura[data-wzor]").forEach((el) => (el.innerHTML = miniaturaSVG(el.dataset.wzor)));

const scena = new ScenaDrzwi(document.getElementById("scena"));

// ---------- statystyki (anonimowe) ----------

function zdarzenie(typ, pole = "", wartosc = "") {
  fetch(K.adresy.zdarzenie, {
    method: "POST", keepalive: true,
    headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
    body: JSON.stringify({ typ, pole, wartosc }),
  }).catch(() => {});
}
let wystartowano = false;
function start() { if (!wystartowano) { wystartowano = true; zdarzenie("start"); } }

// ---------- stan formularza ----------

function odczytaj() {
  const f = new FormData(form);
  const kody = {
    model: f.get("model"), kolor: f.get("kolor"),
    kolor_wew: f.get("taki_sam") ? f.get("kolor") : f.get("kolor_wew"),
    przeszklenie: f.get("przeszklenie"), szklo: f.get("szklo") || "",
    uchwyt: f.get("uchwyt"), okucia: f.get("okucia"),
    szerokosc: Number(f.get("szerokosc")), kierunek: f.get("kierunek"),
    dodatki: f.getAll("dodatki"), numer: (f.get("numer") || "").trim().toUpperCase(),
    kolor_paneli: f.get("kolor_paneli") || "",
    elewacja: f.get("elewacja"), sciany_wew: f.get("sciany_wew"), podloga: f.get("podloga"),
  };
  if (BEZ_PANELI.has(M.modele[kody.model]?.wzor) || kody.kolor_paneli === kody.kolor) kody.kolor_paneli = "";
  if (M.przeszklenia[kody.przeszklenie]?.uklad === "brak") kody.szklo = "";
  if (!kody.dodatki.some((d) => M.wyposazenie[d]?.efekt === "numer")) kody.numer = "";
  return kody;
}

// Pokazuje w grupie próbek dodatkową próbkę z kolorem spoza wzornika i ją zaznacza
function ustawNiestandardowy(nazwa, kod) {
  const k = kolor(kod);
  const grupa = form.querySelector(`.probki[data-grupa="${nazwa}"]`);
  if (!k || !grupa) return null;
  const etykieta = grupa.querySelector(".niestandardowa");
  const pole = etykieta.querySelector("input");
  pole.value = kod;
  pole.checked = true;
  etykieta.hidden = false;
  etykieta.title = k.nazwa;
  etykieta.querySelector(".kropka").style.setProperty("--k", k.hex);
  etykieta.querySelector(".podpis").textContent = k.krotko;
  return pole;
}

function ustaw(nazwa, wartosc) {
  if (/^(ral|hex)-/.test(String(wartosc)) && !form.querySelector(`[name="${nazwa}"][value="${wartosc}"]:not(.niestandardowa input)`)) {
    ustawNiestandardowy(nazwa, String(wartosc));
    return;
  }
  const pola = form.querySelectorAll(`[name="${nazwa}"]`);
  pola.forEach((p) => {
    if (p.type === "radio") p.checked = p.value === String(wartosc);
    else if (p.type === "checkbox") p.checked = Array.isArray(wartosc) ? wartosc.includes(p.value) : !!wartosc;
    else p.value = wartosc ?? "";
  });
}

// Startowa konfiguracja (gdy wchodzimy bez linku); nieistniejące kody są pomijane
const DOMYSLNE = { model: "horyzont", przeszklenie: "pas-boczny", uchwyt: "pochwyt-80" };

function zUrl() {
  const q = new URLSearchParams(location.search);
  if (![...q.keys()].length) {
    for (const [pole, kod] of Object.entries(DOMYSLNE)) if (form.querySelector(`[name="${pole}"][value="${kod}"]`)) ustaw(pole, kod);
    return;
  }
  const kody = {};
  for (const [pole, klucz] of Object.entries(K.klucze_url)) if (q.has(klucz)) kody[pole] = q.get(klucz);
  for (const pole of ["model", "kolor", "przeszklenie", "szklo", "uchwyt", "okucia", "szerokosc", "kierunek", "numer", "kolor_paneli", ...POLA_OTOCZENIA]) {
    if (kody[pole]) ustaw(pole, kody[pole]);
  }
  if (kody.kolor_wew && kody.kolor_wew !== kody.kolor) { ustaw("taki_sam", false); ustaw("kolor_wew", kody.kolor_wew); }
  if (kody.dodatki !== undefined) ustaw("dodatki", kody.dodatki.split(",").filter(Boolean));
}

function doUrl(kody) {
  const q = new URLSearchParams();
  for (const [pole, klucz] of Object.entries(K.klucze_url)) {
    let v = kody[pole];
    if (pole === "dodatki") v = v.join(",");
    if (pole === "kolor_wew" && v === kody.kolor) continue;
    if (POLA_OTOCZENIA.includes(pole) && v === K.otoczenie_domyslne[pole]) continue;
    if (v !== "" && v !== undefined && v !== null) q.set(klucz, v);
  }
  history.replaceState(null, "", `${location.pathname}?${q}`);
}

// ---------- reguły zależności ----------

function regulyUI() {
  let kody = odczytaj();
  const model = M.modele[kody.model];
  // przeszklenia niedostępne dla modelu
  form.querySelectorAll('[name="przeszklenie"]').forEach((p) => {
    const ok = model.przeszklenia.includes(p.value);
    p.disabled = !ok;
    p.closest(".opcja").classList.toggle("niedostepna", !ok);
  });
  if (!model.przeszklenia.includes(kody.przeszklenie)) {
    ustaw("przeszklenie", model.przeszklenia.includes("brak") ? "brak" : model.przeszklenia[0]);
    pokazInfo(`Model ${model.nazwa} nie występuje z poprzednim przeszkleniem, więc je zmieniliśmy.`);
  }
  kody = odczytaj();
  const zSzyba = M.przeszklenia[kody.przeszklenie].uklad !== "brak";
  document.getElementById("grupa-szkla").hidden = !zSzyba;
  if (zSzyba && !kody.szklo) ustaw("szklo", K.szkla[0]?.kod);
  document.getElementById("grupa-koloru-wew").hidden = form.taki_sam.checked;
  const bezPaneli = BEZ_PANELI.has(model.wzor);
  document.getElementById("grupa-paneli").hidden = bezPaneli;
  const brakPaneli = document.getElementById("brak-paneli");
  brakPaneli.hidden = !bezPaneli;
  brakPaneli.textContent = `Model ${model.nazwa} ma gładkie skrzydło bez paneli i zdobień. Wybierz inny model, aby ustawić ich kolor.`;
  if (!form.querySelector('[name="kolor_wew"]:checked')) form.querySelector('[name="kolor_wew"]').checked = true;
  const zNumerem = kody.dodatki.some((d) => M.wyposazenie[d]?.efekt === "numer");
  document.getElementById("pole-numeru").hidden = !zNumerem;
  if (zNumerem && !form.numer.value) form.numer.value = "12";
  return odczytaj();
}

// ---------- odświeżanie ----------

let ostatniaWycena = null;
let timerWyceny;

function nazwyWNaglowkach(k) {
  const t = (id, tekst) => { const el = document.querySelector(`[data-wybrane="${id}"]`); if (el) el.textContent = tekst; };
  t("model", M.modele[k.model].nazwa);
  const kz = kolor(k.kolor)?.krotko, kw = kolor(k.kolor_wew)?.krotko, kp = kolor(k.kolor_paneli)?.krotko;
  t("kolor", [k.kolor === k.kolor_wew ? kz : `${kz} / ${kw}`, kp && `panele ${kp}`].filter(Boolean).join(", "));
  t("przeszklenie", M.przeszklenia[k.przeszklenie].nazwa + (k.szklo ? `, ${M.szkla[k.szklo].nazwa.toLowerCase()}` : ""));
  t("uchwyt", `${M.uchwyty[k.uchwyt].nazwa}, ${M.okucia[k.okucia].nazwa.toLowerCase()}`);
  t("wymiar", `${k.szerokosc} cm, ${k.kierunek}`);
  const zmienione = POLA_OTOCZENIA.filter((p) => k[p] !== K.otoczenie_domyslne[p]);
  t("otoczenie", zmienione.length ? zmienione.map((p) => otoczenie(p, k[p]).krotko).join(", ") : "domyślne");
  t("dodatki", k.dodatki.length ? `${k.dodatki.length} wybrane` : "brak");
}

function odswiez() {
  const k = regulyUI();
  scena.ustawOtoczenie({
    elewacja: otoczenie("elewacja", k.elewacja), sciany: otoczenie("sciany_wew", k.sciany_wew), podloga: otoczenie("podloga", k.podloga),
  });
  scena.aktualizuj({
    model: M.modele[k.model], kolor: kolor(k.kolor), kolorWew: kolor(k.kolor_wew), kolorPaneli: kolor(k.kolor_paneli),
    przeszklenie: M.przeszklenia[k.przeszklenie], szklo: M.szkla[k.szklo] || null,
    uchwyt: M.uchwyty[k.uchwyt], okucia: M.okucia[k.okucia], szerokosc: k.szerokosc, kierunek: k.kierunek,
    dodatki: k.dodatki.map((d) => M.wyposazenie[d]), numer: k.numer,
  });
  const uwagi = document.getElementById("uwagi-sceny");
  uwagi.textContent = scena.ostrzezenia.join(" ");
  uwagi.hidden = !scena.ostrzezenia.length;
  nazwyWNaglowkach(k);
  doUrl(k);
  clearTimeout(timerWyceny);
  document.getElementById("cena").classList.add("liczy");
  timerWyceny = setTimeout(() => wycen(k), 120);
}

async function wycen(kody) {
  const odp = await fetch(K.adresy.wycena, {
    method: "POST", headers: { "Content-Type": "application/json", "X-CSRFToken": csrf }, body: JSON.stringify(kody),
  });
  const dane = await odp.json();
  const cena = document.getElementById("cena");
  cena.classList.remove("liczy");
  if (!odp.ok) {
    ostatniaWycena = null;
    cena.textContent = "—";
    document.getElementById("rozbicie").innerHTML = `<li class="blad">${Object.values(dane.bledy).join(" ")}</li>`;
    return;
  }
  ostatniaWycena = dane;
  cena.textContent = zl.format(Number(dane.suma));
  document.getElementById("rozbicie").innerHTML = dane.pozycje.map((p) => `
    <li><span>${p.etykieta}<small>${p.wartosc}</small></span><b>${Number(p.kwota) ? (p.etykieta === "Model" ? "" : "+") + zl.format(Number(p.kwota)) : "w cenie"}</b></li>`).join("");
}

let infoTimer;
function pokazInfo(tekst) {
  const el = document.getElementById("info");
  el.textContent = tekst;
  el.classList.add("widoczne");
  clearTimeout(infoTimer);
  infoTimer = setTimeout(() => el.classList.remove("widoczne"), 3600);
}

form.addEventListener("change", odswiez);
form.addEventListener("change", (e) => {
  const pole = e.target.name;
  if (!K.pola_statystyk.includes(pole)) return;
  start();
  if (e.target.type === "checkbox" && !e.target.checked) return;
  if (!e.target.value) return;
  zdarzenie("wybor", pole, e.target.value);
});
form.numer.addEventListener("input", () => {
  form.numer.value = form.numer.value.toUpperCase().replace(/[^0-9A-ZĄĆĘŁŃÓŚŹŻ/-]/g, "").slice(0, K.maks_numer);
  odswiez();
});

// ---------- przyciski na scenie ----------

document.querySelectorAll("[data-widok]").forEach((b) => b.addEventListener("click", () => {
  scena.pokaz(b.dataset.widok);
  if (b.dataset.widok === "wewnatrz") { start(); zdarzenie("widok_wnetrza"); }
  document.querySelectorAll("[data-widok]").forEach((x) => x.setAttribute("aria-pressed", x === b));
}));
document.getElementById("btn-otworz").addEventListener("click", (e) => {
  const otwarte = scena.przelaczOtwarcie();
  if (otwarte) { start(); zdarzenie("otwarcie_drzwi"); }
  e.currentTarget.querySelector("span").textContent = otwarte ? "Zamknij drzwi" : "Otwórz drzwi";
});
document.getElementById("btn-link").addEventListener("click", async () => {
  zdarzenie("kopiuj_link");
  try { await navigator.clipboard.writeText(location.href); pokazInfo("Link do tej konfiguracji jest w schowku."); }
  catch { pokazInfo("Skopiuj adres z paska przeglądarki."); }
});
document.getElementById("btn-rozbicie").addEventListener("click", (e) => {
  const el = document.getElementById("rozbicie");
  el.hidden = !el.hidden;
  e.currentTarget.setAttribute("aria-expanded", !el.hidden);
});

// ---------- zapytanie ----------

const dialog = document.getElementById("dialog-zapytania");
const formZap = document.getElementById("form-zapytania");
let podglad = null;

document.getElementById("btn-zapytanie").addEventListener("click", () => {
  if (!ostatniaWycena) { pokazInfo("Uzupełnij konfigurację, aby wysłać zapytanie."); return; }
  podglad = scena.zrzut();
  document.getElementById("podglad-zapytania").src = podglad;
  document.getElementById("podsumowanie-zapytania").innerHTML = ostatniaWycena.pozycje
    .filter((p) => p.etykieta !== "Kierunek")
    .map((p) => `<li><span>${p.etykieta}</span>${p.wartosc}</li>`).join("");
  document.getElementById("suma-zapytania").textContent = zl.format(Number(ostatniaWycena.suma));
  formZap.querySelectorAll(".blad").forEach((b) => (b.textContent = ""));
  dialog.showModal();
  start();
  zdarzenie("formularz", "model", odczytaj().model);
});
dialog.querySelector("[data-zamknij]").addEventListener("click", () => dialog.close());
dialog.addEventListener("click", (e) => { if (e.target === dialog) dialog.close(); });

formZap.addEventListener("submit", async (e) => {
  e.preventDefault();
  const przycisk = formZap.querySelector("[type=submit]");
  przycisk.disabled = true;
  przycisk.textContent = "Wysyłanie…";
  const f = new FormData(formZap);
  const kontakt = Object.fromEntries([...f.entries()].filter(([k]) => k !== "csrfmiddlewaretoken"));
  kontakt.montaz = f.has("montaz");
  kontakt.zgoda = f.has("zgoda");
  formZap.querySelectorAll(".blad").forEach((b) => (b.textContent = ""));
  try {
    const odp = await fetch(K.adresy.zapytanie, {
      method: "POST", headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
      body: JSON.stringify({ konfiguracja: odczytaj(), kontakt, podglad }),
    });
    const dane = await odp.json();
    if (odp.ok) { location.href = dane.url; return; }
    for (const [pole, tekst] of Object.entries(dane.bledy)) {
      const el = formZap.querySelector(`.blad[data-pole="${pole}"]`) || formZap.querySelector('.blad[data-pole="__all__"]');
      el.textContent = tekst;
    }
  } catch {
    formZap.querySelector('.blad[data-pole="__all__"]').textContent = "Nie udało się wysłać. Sprawdź połączenie i spróbuj ponownie.";
  }
  przycisk.disabled = false;
  przycisk.textContent = "Wyślij zapytanie";
});


// ---------- pełna paleta kolorów ----------

const dialogPalety = document.getElementById("dialog-palety");
const hoverPalety = document.getElementById("paleta-hover");
const szukajRal = dialogPalety.querySelector(".szukaj-ral");
const wlasnyKolor = document.getElementById("wlasny-kolor");
const wlasnyHex = document.getElementById("wlasny-hex");
let celPalety = "kolor";

function zakladka(nazwa) {
  dialogPalety.querySelectorAll("[data-zakladka]").forEach((el) => (el.hidden = el.dataset.zakladka !== nazwa));
  dialogPalety.querySelector(`[name="zakladka_palety"][value="${nazwa}"]`).checked = true;
}
dialogPalety.querySelectorAll('[name="zakladka_palety"]').forEach((r) => r.addEventListener("change", () => zakladka(r.value)));

function ustawWlasny(hex) {
  wlasnyKolor.value = hex;
  wlasnyHex.value = hex.toUpperCase();
  document.getElementById("wlasny-probka").style.background = hex;
}

form.querySelectorAll(".paleta-btn").forEach((b) => b.addEventListener("click", () => {
  celPalety = b.dataset.paleta;
  const panele = celPalety === "kolor_paneli";
  const d = K.doplaty_kolorow;
  document.getElementById("tytul-palety").textContent = b.dataset.tytul;
  const tloPodgladu = POLA_OTOCZENIA.includes(celPalety);
  document.getElementById("cena-ral").textContent = tloPodgladu ? "bez dopłaty" : `+${panele ? d.panele.ral : d.ral} zł`;
  document.getElementById("cena-wlasny").textContent = tloPodgladu ? "bez dopłaty" : `+${panele ? d.panele.wlasny : d.wlasny} zł`;
  const obecny = form.querySelector(`[name="${celPalety}"]:checked`)?.value || "";
  dialogPalety.querySelectorAll(".ral").forEach((r) => r.setAttribute("aria-pressed", r.dataset.kod === obecny));
  if (obecny.startsWith("hex-")) { ustawWlasny(`#${obecny.slice(4)}`); zakladka("wlasny"); }
  else { ustawWlasny(wlasnyKolor.value); zakladka("ral"); }
  szukajRal.value = "";
  szukajRal.dispatchEvent(new Event("input"));
  dialogPalety.showModal();
  dialogPalety.querySelector(`.ral[aria-pressed="true"]`)?.scrollIntoView({ block: "center" });
  start();
}));

function zastosujKolor(kod) {
  const pole = ustawNiestandardowy(celPalety, kod);
  if (!pole) return;
  dialogPalety.close();
  pole.dispatchEvent(new Event("change", { bubbles: true }));
  pokazInfo(`Wybrano: ${kolor(kod).nazwa}`);
}

dialogPalety.querySelectorAll(".ral").forEach((b) => {
  b.addEventListener("click", () => zastosujKolor(b.dataset.kod));
  const opis = () => (hoverPalety.textContent = b.title);
  b.addEventListener("pointerenter", opis);
  b.addEventListener("focus", opis);
});

szukajRal.addEventListener("input", () => {
  const q = szukajRal.value.trim().toLowerCase().replace(/^ral\s*/, "");
  let widoczne = 0;
  dialogPalety.querySelectorAll(".grupa-ral").forEach((g) => {
    let wGrupie = 0;
    g.querySelectorAll(".ral").forEach((b) => {
      const ok = !q || b.dataset.szukaj.includes(q);
      b.hidden = !ok;
      wGrupie += ok;
    });
    g.hidden = !wGrupie;
    widoczne += wGrupie;
  });
  dialogPalety.querySelector(".brak-wynikow").hidden = widoczne > 0;
});

wlasnyKolor.addEventListener("input", () => ustawWlasny(wlasnyKolor.value));
wlasnyHex.addEventListener("input", () => {
  let v = wlasnyHex.value.trim();
  if (!v.startsWith("#")) v = `#${v}`;
  if (/^#[0-9a-fA-F]{6}$/.test(v)) { wlasnyKolor.value = v.toLowerCase(); document.getElementById("wlasny-probka").style.background = v; }
});
document.getElementById("wlasny-zastosuj").addEventListener("click", () => zastosujKolor(`hex-${wlasnyKolor.value.slice(1).toLowerCase()}`));
dialogPalety.querySelector("[data-zamknij]").addEventListener("click", () => dialogPalety.close());
dialogPalety.addEventListener("click", (e) => { if (e.target === dialogPalety) dialogPalety.close(); });

document.getElementById("btn-pokaz-wnetrze").addEventListener("click", () => {
  document.querySelector('[data-widok="wewnatrz"]').click();
  document.getElementById("scena").scrollIntoView({ behavior: "smooth", block: "nearest" });
});

zUrl();
odswiez();
