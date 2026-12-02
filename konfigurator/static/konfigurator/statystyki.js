// Wykresy dashboardu: proste SVG bez bibliotek, z podpowiedzią po najechaniu.
(() => {
  const dane = JSON.parse(document.getElementById("dane-wykresow").textContent);
  const dymek = document.getElementById("st-dymek");
  const NS = "http://www.w3.org/2000/svg";
  const liczba = new Intl.NumberFormat("pl-PL", { maximumFractionDigits: 0, useGrouping: "always" });
  const data = (iso, rok = false) => new Date(iso + "T12:00").toLocaleDateString("pl-PL", rok ? { day: "numeric", month: "short", year: "numeric" } : { day: "numeric", month: "short" });
  const RAMPA = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"];

  const el = (tag, attrs = {}, rodzic) => {
    const e = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    rodzic?.appendChild(e);
    return e;
  };

  function pokazDymek(x, y, html) {
    dymek.innerHTML = html;
    dymek.hidden = false;
    const r = dymek.getBoundingClientRect();
    dymek.style.left = `${Math.min(window.innerWidth - r.width - 8, Math.max(8, x - r.width / 2))}px`;
    dymek.style.top = `${y - r.height - 12 < 8 ? y + 16 : y - r.height - 12}px`;
  }
  const schowajDymek = () => (dymek.hidden = true);

  // Maksimum osi = 4 równe, "okrągłe" podziałki
  function ladnyMaks(v) {
    if (v <= 0) return 4;
    const krok = v / 4, p = 10 ** Math.floor(Math.log10(krok));
    for (const k of [1, 1.5, 2, 2.5, 3, 4, 5, 6, 7.5, 8, 10]) if (k * p >= krok) return Math.max(4, k * p * 4);
    return 40 * p;
  }

  // Przy długich okresach słupki sumujemy tygodniowo, żeby były czytelne
  function tygodniowo(punkty) {
    const wynik = [];
    for (let i = 0; i < punkty.length; i += 7) {
      const kawalek = punkty.slice(i, i + 7);
      wynik.push({ x: kawalek[0].x, do: kawalek[kawalek.length - 1].x, y: kawalek.reduce((s, p) => s + p.y, 0) });
    }
    return wynik;
  }

  function osie(svg, w, h, m, maks, punkty, formatY) {
    const g = el("g", { class: "os" }, svg);
    for (let i = 0; i <= 4; i++) {
      const y = m.t + (h - m.t - m.b) * (1 - i / 4);
      el("line", { x1: m.l, x2: w - m.r, y1: y, y2: y }, g);
      el("text", { x: m.l - 8, y: y + 4, "text-anchor": "end" }, g).textContent = formatY((maks * i) / 4);
    }
    const n = punkty.length, krok = Math.max(1, Math.ceil(n / 6));
    const szer = (w - m.l - m.r) / n;
    for (let i = 0; i < n; i += krok) {
      el("text", { x: m.l + szer * (i + 0.5), y: h - 6, "text-anchor": "middle" }, g).textContent = data(punkty[i].x);
    }
  }

  function rysuj(kontener) {
    kontener.innerHTML = "";
    const typ = kontener.dataset.wykres;
    const w = kontener.clientWidth, h = kontener.clientHeight;
    const svg = el("svg", { viewBox: `0 0 ${w} ${h}`, role: "img" }, kontener);
    const jednostka = kontener.dataset.jednostka || "";
    const waluta = !!kontener.dataset.waluta;
    const fmt = (v) => (waluta && v >= 10000 ? `${liczba.format(v / 1000)} tys.` : liczba.format(v));

    if (typ === "heatmapa") return heatmapa(svg, w, h, dane[kontener.dataset.seria]);

    let punkty = dane[kontener.dataset.seria];
    const tydzien = typ === "slupki" && punkty.length > 60;
    if (tydzien) punkty = tygodniowo(punkty);
    const suma = punkty.reduce((s, p) => s + p.y, 0);
    const m = { t: 10, r: 6, b: 24, l: waluta ? 58 : 40 };
    const maks = ladnyMaks(Math.max(...punkty.map((p) => p.y)));
    osie(svg, w, h, m, maks, punkty, fmt);
    svg.setAttribute("aria-label", `${kontener.closest("figure")?.querySelector("h2")?.textContent}: łącznie ${liczba.format(suma)} ${jednostka}`);
    if (!suma) {
      el("text", { x: w / 2, y: h / 2, "text-anchor": "middle", class: "pusto" }, svg).textContent = "Brak danych w tym okresie";
      return;
    }
    const szer = (w - m.l - m.r) / punkty.length;
    const X = (i) => m.l + szer * (i + 0.5);
    const Y = (v) => m.t + (h - m.t - m.b) * (1 - v / maks);
    const opis = (p) => `<b>${waluta ? liczba.format(p.y) + " zł" : liczba.format(p.y) + " " + jednostka}</b>${tydzien ? `${data(p.x)} – ${data(p.do)}` : data(p.x, true)}`;

    if (typ === "linia") {
      const d = punkty.map((p, i) => `${i ? "L" : "M"}${X(i).toFixed(1)},${Y(p.y).toFixed(1)}`).join("");
      el("path", { class: "pole", d: `${d}L${X(punkty.length - 1)},${Y(0)}L${X(0)},${Y(0)}Z` }, svg);
      el("path", { class: "linia", d }, svg);
      const celownik = el("line", { class: "celownik", y1: m.t, y2: h - m.b, visibility: "hidden" }, svg);
      const punkt = el("circle", { class: "punkt", r: 4.5, visibility: "hidden" }, svg);
      const strefa = el("rect", { x: m.l, y: 0, width: w - m.l - m.r, height: h, fill: "transparent" }, svg);
      strefa.addEventListener("pointermove", (e) => {
        const r = svg.getBoundingClientRect();
        const i = Math.max(0, Math.min(punkty.length - 1, Math.floor(((e.clientX - r.left) * (w / r.width) - m.l) / szer)));
        for (const [k, v] of [["x1", X(i)], ["x2", X(i)]]) celownik.setAttribute(k, v);
        punkt.setAttribute("cx", X(i)); punkt.setAttribute("cy", Y(punkty[i].y));
        celownik.setAttribute("visibility", "visible"); punkt.setAttribute("visibility", "visible");
        pokazDymek(r.left + X(i) * (r.width / w), r.top + Y(punkty[i].y) * (r.height / h), opis(punkty[i]));
      });
      strefa.addEventListener("pointerleave", () => { celownik.setAttribute("visibility", "hidden"); punkt.setAttribute("visibility", "hidden"); schowajDymek(); });
      return;
    }

    // słupki: zaokrąglony koniec u góry, płaska podstawa, 2px odstępu
    const szerSlupka = Math.max(1, szer - 2);
    punkty.forEach((p, i) => {
      const y = Y(p.y), x = X(i) - szerSlupka / 2, wys = Y(0) - y;
      const r = Math.min(4, szerSlupka / 2, wys);
      const sciezka = p.y
        ? el("path", { class: "slupek", d: `M${x},${Y(0)}V${y + r}Q${x},${y} ${x + r},${y}H${x + szerSlupka - r}Q${x + szerSlupka},${y} ${x + szerSlupka},${y + r}V${Y(0)}Z` }, svg)
        : null;
      const traf = el("rect", { x: X(i) - szer / 2, y: m.t, width: szer, height: h - m.t - m.b, fill: "transparent" }, svg);
      traf.addEventListener("pointerenter", () => {
        sciezka?.classList.add("aktywny");
        const rr = svg.getBoundingClientRect();
        pokazDymek(rr.left + X(i) * (rr.width / w), rr.top + y * (rr.height / h), opis(p));
      });
      traf.addEventListener("pointerleave", () => { sciezka?.classList.remove("aktywny"); schowajDymek(); });
    });
  }

  function heatmapa(svg, w, h, { dni, wartosci }) {
    const m = { t: 4, r: 4, b: 20, l: 28 };
    const kw = (w - m.l - m.r) / 24, kh = (h - m.t - m.b) / 7;
    const maks = Math.max(1, ...wartosci.flat());
    const g = el("g", { class: "os" }, svg);
    dni.forEach((d, i) => (el("text", { x: m.l - 8, y: m.t + kh * (i + 0.6), "text-anchor": "end" }, g).textContent = d));
    for (let godz = 0; godz < 24; godz += 3) el("text", { x: m.l + kw * (godz + 0.5), y: h - 4, "text-anchor": "middle" }, g).textContent = `${godz}:00`;
    svg.setAttribute("aria-label", "Mapa aktywności: odsłony według dnia tygodnia i godziny");
    wartosci.forEach((wiersz, d) => wiersz.forEach((v, godz) => {
      const kolor = v ? RAMPA[Math.min(RAMPA.length - 1, Math.floor((v / maks) * RAMPA.length))] : "transparent";
      const kom = el("rect", {
        class: "kom", x: m.l + kw * godz + 1, y: m.t + kh * d + 1, width: kw - 2, height: kh - 2, rx: 3,
        fill: kolor, stroke: v ? "none" : "currentColor", "stroke-opacity": 0.08,
      }, svg);
      kom.addEventListener("pointerenter", (e) => {
        kom.classList.add("aktywny");
        pokazDymek(e.clientX, e.clientY, `<b>${liczba.format(v)} odsłon</b>${dni[d]}, ${godz}:00–${godz + 1}:00`);
      });
      kom.addEventListener("pointerleave", () => { kom.classList.remove("aktywny"); schowajDymek(); });
    }));
    const legenda = document.createElement("div");
    legenda.className = "st-legenda";
    legenda.innerHTML = `mniej <i></i> więcej (maks. ${liczba.format(maks)})`;
    svg.parentElement.after(legenda);
  }

  const wykresy = [...document.querySelectorAll("[data-wykres]")];
  const wszystkie = () => { document.querySelectorAll(".st-legenda").forEach((l) => l.remove()); wykresy.forEach(rysuj); };
  wszystkie();
  let t;
  new ResizeObserver(() => { clearTimeout(t); t = setTimeout(wszystkie, 120); }).observe(document.querySelector(".st"));
})();
