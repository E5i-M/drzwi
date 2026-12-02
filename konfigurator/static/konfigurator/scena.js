// Podgląd 3D drzwi zewnętrznych. Cała geometria jest proceduralna:
// skrzydło to wyciągnięty kształt z prawdziwymi otworami na szyby,
// zdobienia, okucia i doświetla dokładane są z parametrów konfiguracji.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

const H = 2.07;          // wysokość skrzydła [m]
const T = 0.072;         // grubość skrzydła
const FW = 0.085;        // szerokość profilu ościeżnicy
const FD = 0.11;         // głębokość ościeżnicy
const PANEL = 0.40;      // szerokość doświetla / wysokość naświetla
const ZLICO = -0.09;     // lico zewnętrzne skrzydła (ściana zaczyna się na z = 0)
const MUR = 0.38;        // grubość muru
const PODZIAL_MURU = ZLICO + 0.01 - FD;  // tylna krawędź ościeżnicy: tu kończy się elewacja w ościeżu

// ---------- tekstury proceduralne ----------

function teksturaDrewna(hex) {
  const c = document.createElement("canvas");
  c.width = 512; c.height = 1024;
  const g = c.getContext("2d");
  const baza = new THREE.Color(hex);
  g.fillStyle = `#${baza.getHexString()}`;
  g.fillRect(0, 0, c.width, c.height);
  let ziarno = 7;
  const los = () => ((ziarno = (ziarno * 16807) % 2147483647) / 2147483647);
  for (let i = 0; i < 260; i++) {
    const x0 = los() * c.width;
    const jasny = los() > 0.55;
    g.strokeStyle = jasny ? `rgba(255,236,200,${0.04 + los() * 0.07})` : `rgba(40,20,5,${0.06 + los() * 0.16})`;
    g.lineWidth = 0.6 + los() * 2.6;
    g.beginPath();
    const amp = 2 + los() * 7, okres = 140 + los() * 260, faza = los() * 6;
    for (let y = 0; y <= c.height; y += 16) {
      const x = x0 + Math.sin(y / okres + faza) * amp;
      y === 0 ? g.moveTo(x, y) : g.lineTo(x, y);
    }
    g.stroke();
  }
  // sęki / słoje łukowe
  for (let i = 0; i < 6; i++) {
    const x = los() * c.width, y = los() * c.height;
    for (let r = 4; r < 40; r += 5) {
      g.strokeStyle = `rgba(50,25,8,${0.05 + los() * 0.06})`;
      g.beginPath(); g.ellipse(x, y, r * 0.5, r * 2.4, 0, 0, Math.PI * 2); g.stroke();
    }
  }
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(1.4, 0.55);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}

function teksturaSzumu(rozmiar = 256, sila = 40, bazowa = 128) {
  const c = document.createElement("canvas");
  c.width = c.height = rozmiar;
  const g = c.getContext("2d");
  const img = g.createImageData(rozmiar, rozmiar);
  for (let i = 0; i < img.data.length; i += 4) {
    const v = bazowa + (Math.random() - 0.5) * sila;
    img.data[i] = img.data[i + 1] = img.data[i + 2] = v;
    img.data[i + 3] = 255;
  }
  g.putImageData(img, 0, 0);
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  return t;
}

function teksturaNumeru(tekst, hex) {
  const c = document.createElement("canvas");
  c.width = 512; c.height = 256;
  const g = c.getContext("2d");
  g.fillStyle = hex;
  g.font = "600 200px 'Instrument Sans', 'Helvetica Neue', Arial, sans-serif";
  g.textAlign = "center";
  g.textBaseline = "middle";
  g.fillText(tekst, 256, 138, 500);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}

// ---------- tekstury otoczenia (1 kafel tekstury = 1 m × 1 m) ----------

function plotno(rozmiar = 512) {
  const c = document.createElement("canvas");
  c.width = c.height = rozmiar;
  return [c, c.getContext("2d")];
}

function ziarnoLosowe(start) {
  let z = start;
  return () => ((z = (z * 16807) % 2147483647) / 2147483647);
}

function odcien(hex, zmiana) {
  const k = new THREE.Color(hex);
  const hsl = k.getHSL({});
  k.setHSL(hsl.h, hsl.s, Math.min(1, Math.max(0, hsl.l + zmiana)));
  return `#${k.getHexString()}`;
}

function nakrap(g, rozmiar, los, ile, alfa) {
  for (let i = 0; i < ile; i++) {
    g.fillStyle = los() > 0.5 ? `rgba(255,255,255,${alfa * los()})` : `rgba(0,0,0,${alfa * los()})`;
    g.fillRect(los() * rozmiar, los() * rozmiar, 1 + los() * 2, 1 + los() * 2);
  }
}

function naTeksture(c) {
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}

function teksturaCegly(hex) {
  const N = 512, [c, g] = plotno(N), los = ziarnoLosowe(11);
  const rzedy = 14, h = N / rzedy, w = N / 4, spoina = 5;
  g.fillStyle = "#cfc8bb";
  g.fillRect(0, 0, N, N);
  for (let r = 0; r < rzedy; r++) {
    const przesun = r % 2 ? w / 2 : 0;
    for (let i = -1; i < 5; i++) {
      g.fillStyle = odcien(hex, (los() - 0.5) * 0.12);
      g.fillRect(i * w + przesun + spoina / 2, r * h + spoina / 2, w - spoina, h - spoina);
    }
  }
  nakrap(g, N, los, 9000, 0.12);
  return naTeksture(c);
}

function teksturaDesek(hex, rzedy, laczenia) {
  const N = 512, [c, g] = plotno(N), los = ziarnoLosowe(23);
  const h = N / rzedy;
  for (let r = 0; r < rzedy; r++) {
    g.fillStyle = odcien(hex, (los() - 0.5) * 0.1);
    g.fillRect(0, r * h, N, h);
    for (let i = 0; i < 14; i++) {  // słoje wzdłuż deski
      g.strokeStyle = los() > 0.5 ? `rgba(255,235,200,${0.05 + los() * 0.07})` : `rgba(40,20,5,${0.06 + los() * 0.12})`;
      g.lineWidth = 0.6 + los() * 1.8;
      g.beginPath();
      const y0 = r * h + los() * h, amp = 1 + los() * 3, okres = 60 + los() * 140;
      for (let x = 0; x <= N; x += 8) {
        const y = Math.min(r * h + h - 1, Math.max(r * h + 1, y0 + Math.sin(x / okres + r) * amp));
        x ? g.lineTo(x, y) : g.moveTo(x, y);
      }
      g.stroke();
    }
    g.fillStyle = "rgba(0,0,0,.45)";
    g.fillRect(0, r * h, N, 2);
    if (laczenia) g.fillRect(Math.floor(los() * N), r * h, 2, h);
  }
  return naTeksture(c);
}

function teksturaBetonu(hex) {
  const N = 512, [c, g] = plotno(N), los = ziarnoLosowe(5);
  g.fillStyle = hex;
  g.fillRect(0, 0, N, N);
  for (let i = 0; i < 40; i++) {  // przebarwienia
    const x = los() * N, y = los() * N, r = 30 + los() * 90;
    const gr = g.createRadialGradient(x, y, 0, x, y, r);
    gr.addColorStop(0, los() > 0.5 ? "rgba(255,255,255,.07)" : "rgba(0,0,0,.07)");
    gr.addColorStop(1, "rgba(0,0,0,0)");
    g.fillStyle = gr;
    g.fillRect(x - r, y - r, 2 * r, 2 * r);
  }
  nakrap(g, N, los, 6000, 0.15);
  g.fillStyle = "rgba(0,0,0,.35)";
  g.fillRect(0, 0, N, 2); g.fillRect(0, N / 2, N, 2); g.fillRect(0, 0, 2, N);
  for (const [x, y] of [[0.17, 0.12], [0.83, 0.12], [0.17, 0.38], [0.83, 0.38], [0.17, 0.62], [0.83, 0.62], [0.17, 0.88], [0.83, 0.88]]) {
    g.fillStyle = "rgba(0,0,0,.3)";
    g.beginPath(); g.arc(x * N, y * N, 5, 0, Math.PI * 2); g.fill();
  }
  return naTeksture(c);
}

function teksturaPlytek(hex) {
  const N = 512, [c, g] = plotno(N), los = ziarnoLosowe(3);
  g.fillStyle = "#77736c";
  g.fillRect(0, 0, N, N);
  const a = N / 2;
  for (let i = 0; i < 2; i++) for (let j = 0; j < 2; j++) {
    g.fillStyle = odcien(hex, (los() - 0.5) * 0.05);
    g.fillRect(i * a + 2, j * a + 2, a - 4, a - 4);
  }
  nakrap(g, N, los, 5000, 0.08);
  return naTeksture(c);
}

// UV w metrach według położenia w świecie, żeby wzór był ciągły między kawałkami muru
function uvWMetrach(geo) {
  const poz = geo.attributes.position, nor = geo.attributes.normal, uv = geo.attributes.uv;
  for (let i = 0; i < poz.count; i++) {
    const x = poz.getX(i), y = poz.getY(i), z = poz.getZ(i);
    if (Math.abs(nor.getX(i)) > 0.5) uv.setXY(i, z, y);
    else if (Math.abs(nor.getY(i)) > 0.5) uv.setXY(i, x, z);
    else uv.setXY(i, x, y);
  }
  uv.needsUpdate = true;
  return geo;
}

// ---------- geometria otworów i zdobień ----------

function otworyPrzeszklenia(uklad, W) {
  // zwraca listę otworów w układzie skrzydła (x od zawiasów, y od dołu)
  const pas = (x0, x1) => ({ typ: "rect", x0, x1, y0: 0.14 * H, y1: 0.88 * H });
  switch (uklad) {
    case "pas_boczny": return [pas(0.17 * W, 0.17 * W + 0.13)];
    case "pas_srodek": return [pas(W / 2 - 0.065, W / 2 + 0.065)];
    case "trzy_okienka": {
      const a = 0.2;
      return [0.42, 0.58, 0.74].map((f) => ({ typ: "rect", x0: W / 2 - a / 2, x1: W / 2 + a / 2, y0: f * H - a / 2, y1: f * H + a / 2 }));
    }
    case "bulaj": return [{ typ: "kolo", cx: W / 2, cy: 0.68 * H, r: 0.16 }];
    case "gorne": return [{ typ: "rect", x0: 0.15 * W, x1: 0.85 * W, y0: 0.775 * H, y1: 0.875 * H }];
    default: return [];
  }
}

function obrys(o, margines = 0) {
  if (o.typ === "kolo") return { x0: o.cx - o.r - margines, x1: o.cx + o.r + margines, y0: o.cy - o.r - margines, y1: o.cy + o.r + margines };
  return { x0: o.x0 - margines, x1: o.x1 + margines, y0: o.y0 - margines, y1: o.y1 + margines };
}

const nachodzi = (a, b) => a.x0 < b.x1 && a.x1 > b.x0 && a.y0 < b.y1 && a.y1 > b.y0;

// Dzieli pasek (poziomy lub pionowy) tak, by omijał otwory
function omijajOtwory(pasek, otwory, pionowy) {
  let odcinki = [pionowy ? [pasek.y0, pasek.y1] : [pasek.x0, pasek.x1]];
  for (const o of otwory) {
    const b = obrys(o, 0.045);
    if (!nachodzi(pasek, b)) continue;
    const [c0, c1] = pionowy ? [b.y0, b.y1] : [b.x0, b.x1];
    odcinki = odcinki.flatMap(([a0, a1]) => {
      const wynik = [];
      if (c0 > a0) wynik.push([a0, Math.min(a1, c0)]);
      if (c1 < a1) wynik.push([Math.max(a0, c1), a1]);
      return wynik;
    });
  }
  return odcinki
    .filter(([a0, a1]) => a1 - a0 > 0.06)
    .map(([a0, a1]) => (pionowy ? { ...pasek, y0: a0, y1: a1 } : { ...pasek, x0: a0, x1: a1 }));
}

function zdobienia(wzor, W, otwory) {
  // zwraca {frezy:[], metal:[], kasetony:[]} jako prostokąty na licu skrzydła
  const wynik = { frezy: [], metal: [], kasetony: [] };
  const sz = 0.008;
  if (wzor === "frezy_poziome") {
    for (let y = 0.2 * H; y < 0.9 * H; y += 0.15) {
      wynik.frezy.push(...omijajOtwory({ x0: 0.1 * W, x1: 0.9 * W, y0: y, y1: y + sz }, otwory, false));
    }
  } else if (wzor === "frezy_pionowe") {
    for (const f of [0.38, 0.5, 0.62]) {
      wynik.frezy.push(...omijajOtwory({ x0: f * W, x1: f * W + sz, y0: 0.1 * H, y1: 0.9 * H }, otwory, true));
    }
  } else if (wzor === "kasetony") {
    const kol = [[0.13, 0.47], [0.53, 0.87]];
    const wie = [[0.08, 0.36], [0.42, 0.66], [0.72, 0.9]];
    for (const [a, b] of kol) for (const [c, d] of wie) {
      const k = { x0: a * W, x1: b * W, y0: c * H, y1: d * H };
      if (!otwory.some((o) => nachodzi(k, obrys(o, 0.03)))) wynik.kasetony.push(k);
    }
  } else if (wzor === "ramka") {
    const m = 0.13, s = 0.012, y0 = 0.16 * H, y1 = 0.9 * H, x0 = m, x1 = W - m;
    wynik.metal.push(
      ...omijajOtwory({ x0, x1, y0, y1: y0 + s }, otwory, false),
      ...omijajOtwory({ x0, x1, y0: y1 - s, y1 }, otwory, false),
      ...omijajOtwory({ x0, x1: x0 + s, y0, y1 }, otwory, true),
      ...omijajOtwory({ x0: x1 - s, x1, y0, y1 }, otwory, true),
    );
  } else if (wzor === "listwa") {
    wynik.metal.push(...omijajOtwory({ x0: 0.08, x1: 0.15, y0: 0, y1: H }, otwory, true));
    for (const f of [0.47, 0.5, 0.53]) {
      wynik.metal.push(...omijajOtwory({ x0: 0.42 * W, x1: 0.7 * W, y0: f * H, y1: f * H + 0.008 }, otwory, false));
    }
  }
  return wynik;
}

// ---------- scena ----------

export class ScenaDrzwi {
  constructor(kontener) {
    this.kontener = kontener;
    this.renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.05;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    kontener.appendChild(this.renderer.domElement);

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color("#d9d5cd");
    this.scene.fog = new THREE.Fog("#d9d5cd", 9, 22);
    const pmrem = new THREE.PMREMGenerator(this.renderer);
    this.scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;

    this.camera = new THREE.PerspectiveCamera(32, 1, 0.05, 60);
    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.enableDamping = true;
    this.controls.enablePan = false;
    this.controls.minDistance = 1.6;
    this.controls.maxDistance = 6.5;
    this.controls.minPolarAngle = Math.PI * 0.3;
    this.controls.maxPolarAngle = Math.PI * 0.53;
    this.strona = "zewnatrz";
    this.ustawLimity();
    this.camera.position.set(1.3, 1.3, 5.6);
    this.controls.target.set(0, 1.12, 0);

    this.cache = new Map();
    this.szum = teksturaSzumu();
    this.budujOtoczenie();
    this.drzwi = new THREE.Group();
    this.scene.add(this.drzwi);

    this.otwarcie = 0; this.celOtwarcia = 0;
    this.lot = null;

    new ResizeObserver(() => this.dopasuj()).observe(kontener);
    this.dopasuj();
    this.renderer.setAnimationLoop((t) => this.klatka(t));
  }

  ustawLimity() {
    const zakres = 1.15;
    if (this.strona === "zewnatrz") {
      this.controls.minAzimuthAngle = -zakres;
      this.controls.maxAzimuthAngle = zakres;
    } else {
      this.controls.minAzimuthAngle = Math.PI - zakres;
      this.controls.maxAzimuthAngle = -Math.PI + zakres;
    }
  }

  dopasuj() {
    const { clientWidth: w, clientHeight: h } = this.kontener;
    if (!w || !h) return;
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    // na wąskich ekranach odsuń kamerę, żeby całe drzwi się mieściły
    this.camera.fov = w / h < 0.9 ? 44 : 32;
    this.camera.updateProjectionMatrix();
  }

  mat(klucz, fabryka) {
    if (!this.cache.has(klucz)) this.cache.set(klucz, fabryka());
    return this.cache.get(klucz);
  }

  budujOtoczenie() {
    const s = this.scene;
    s.add(new THREE.HemisphereLight("#f4f1ea", "#7a7468", 0.7));

    const slonce = new THREE.DirectionalLight("#fff4e2", 2.6);
    slonce.position.set(-3.5, 5.5, 4.5);
    slonce.castShadow = true;
    slonce.shadow.mapSize.set(2048, 2048);
    Object.assign(slonce.shadow.camera, { left: -3, right: 3, top: 3.5, bottom: -0.5, near: 1, far: 15 });
    slonce.shadow.bias = -0.0004;
    slonce.shadow.normalBias = 0.02;
    s.add(slonce);

    // ciepłe światło we wnętrzu, prześwituje przez szyby
    const wnetrze = new THREE.PointLight("#ffd9a8", 9, 9, 1.6);
    wnetrze.position.set(0.4, 2.3, -2.2);
    s.add(wnetrze);

    const tynk = this.szum.clone();
    tynk.repeat.set(3, 3);
    this.matTynk = new THREE.MeshStandardMaterial({ color: "#d9d2c6", roughness: 0.95, bumpMap: tynk, bumpScale: 0.6 });

    const kostka = teksturaSzumu(256, 70, 120);
    kostka.repeat.set(10, 10);
    const grunt = new THREE.Mesh(new THREE.PlaneGeometry(30, 14),
      new THREE.MeshStandardMaterial({ color: "#9d978c", roughness: 1, bumpMap: kostka, bumpScale: 1 }));
    grunt.rotation.x = -Math.PI / 2;
    grunt.position.set(0, -0.14, 7);
    grunt.receiveShadow = true;
    s.add(grunt);

    const podest = new THREE.Mesh(new THREE.BoxGeometry(3.4, 0.14, 1.1),
      new THREE.MeshStandardMaterial({ color: "#7f7a72", roughness: 0.85, bumpMap: this.szum, bumpScale: 0.4 }));
    podest.position.set(0, -0.07, 0.55);
    podest.receiveShadow = true; podest.castShadow = true;
    s.add(podest);

    // pomieszczenie za drzwiami
    // ściany pokoju bez przedniej (przednią jest mur z otworem)
    this.matScianWew = new THREE.MeshStandardMaterial({ color: "#efe7da", roughness: 0.9 });
    const matSufitu = new THREE.MeshStandardMaterial({ color: "#f4f1ec", roughness: 0.95 });
    const zPokoju = -MUR - 2.25;
    for (const [w, h, x, y, z, rx, ry] of [
      [7, 3, 0, 1.5, -MUR - 4.5, 0, 0],                  // tylna
      [4.5, 3, -3.5, 1.5, zPokoju, 0, Math.PI / 2],      // lewa
      [4.5, 3, 3.5, 1.5, zPokoju, 0, -Math.PI / 2],      // prawa
      [7, 4.5, 0, 3, zPokoju, Math.PI / 2, 0],           // sufit
    ]) {
      const p = new THREE.Mesh(new THREE.PlaneGeometry(w, h), rx ? matSufitu : this.matScianWew);
      if (!rx) (this.scianyPokoju ||= []).push(p);
      p.position.set(x, y, z);
      p.rotation.set(rx, ry, 0);
      p.receiveShadow = true;
      s.add(p);
    }
    const podloga = new THREE.Mesh(uvWMetrach(new THREE.PlaneGeometry(7, 4.5)), new THREE.MeshStandardMaterial({ color: "#a07650", roughness: 0.6 }));
    this.podloga = podloga;
    podloga.rotation.x = -Math.PI / 2;
    podloga.position.set(0, 0.002, -MUR - 2.25);
    podloga.receiveShadow = true;
    s.add(podloga);

    this.sciana = new THREE.Group();
    s.add(this.sciana);
  }

  budujSciane(szer, wys) {
    for (const m of this.sciana.children) m.geometry.dispose();
    this.sciana.clear();
    const SW = 7, SH = 3.2;
    const kawalki = [
      [-SW / 2, -szer / 2, 0, SH],           // lewy
      [szer / 2, SW / 2, 0, SH],             // prawy
      [-szer / 2, szer / 2, wys, SH],        // nadproże
    ];
    for (const [x0, x1, y0, y1] of kawalki) {
      // Mur w dwóch warstwach: zewnętrzna (elewacja, także ościeże przed ościeżnicą)
      // i wewnętrzna (kolor ścian w środku, także ościeże za ościeżnicą)
      for (const [z0, z1, wnetrze] of [[0, PODZIAL_MURU, false], [PODZIAL_MURU, -MUR, true]]) {
        const geo = new THREE.BoxGeometry(x1 - x0, y1 - y0, z0 - z1).translate((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2);
        const m = new THREE.Mesh(uvWMetrach(geo), wnetrze ? this.matScianWew : this.matElewacji || this.matTynk);
        m.userData.wnetrze = wnetrze;
        m.castShadow = m.receiveShadow = true;
        this.sciana.add(m);
      }
    }
  }

  // ---------- otoczenie (elewacja, ściany i podłoga wnętrza) ----------

  ustawOtoczenie({ elewacja, sciany, podloga }) {
    this.matElewacji = this.mat(`elewacja:${elewacja.kod}`, () => {
      const tekstury = { cegla: teksturaCegly, deska: (h) => teksturaDesek(h, 8, false), beton: teksturaBetonu };
      if (tekstury[elewacja.typ]) {
        return new THREE.MeshStandardMaterial({ map: tekstury[elewacja.typ](elewacja.hex), roughness: 0.9, bumpMap: this.szum, bumpScale: 0.3 });
      }
      const tynk = this.szum.clone();
      tynk.repeat.set(2, 2);
      return new THREE.MeshStandardMaterial({ color: elewacja.hex, roughness: 0.95, bumpMap: tynk, bumpScale: 0.6 });
    });
    this.matScianWew.color.set(sciany.hex);
    this.podloga.material = this.mat(`podloga:${podloga.kod}`, () => {
      const mapa = podloga.typ === "plytki" ? teksturaPlytek(podloga.hex) : teksturaDesek(podloga.hex, 5, true);
      return new THREE.MeshStandardMaterial({ map: mapa, roughness: podloga.typ === "plytki" ? 0.35 : 0.6 });
    });
    for (const m of this.sciana.children) m.material = m.userData.wnetrze ? this.matScianWew : this.matElewacji;
  }

  // ---------- materiały ----------

  matKoloru(kolor) {
    return this.mat(`kolor:${kolor.kod}`, () => {
      if (kolor.faktura === "drewno") {
        return new THREE.MeshStandardMaterial({ map: teksturaDrewna(kolor.hex), roughness: 0.55, bumpMap: this.szum, bumpScale: 0.15 });
      }
      const struktura = kolor.faktura === "struktura";
      return new THREE.MeshStandardMaterial({
        color: kolor.hex, roughness: struktura ? 0.72 : 0.42, metalness: 0.05,
        bumpMap: struktura ? this.szum : null, bumpScale: struktura ? 0.35 : 0,
      });
    });
  }

  matFrezu(kolor) {
    return this.mat(`frez:${kolor.kod}`, () => new THREE.MeshStandardMaterial({
      color: new THREE.Color(kolor.hex).multiplyScalar(0.32), roughness: 0.8,
    }));
  }

  matMetalu(okucia) {
    return this.mat(`metal:${okucia.kod}`, () => {
      const czarny = okucia.kod === "czarny";
      const tex = this.szum.clone();
      tex.repeat.set(1, 18);
      return new THREE.MeshStandardMaterial({
        color: okucia.hex, metalness: czarny ? 0.3 : 1, roughness: czarny ? 0.55 : 0.32,
        roughnessMap: czarny ? null : tex,
      });
    });
  }

  matSzkla(szklo) {
    const s = szklo || { kod: "domyslne", odcien: "#eef2f2", matowe: true };
    return this.mat(`szklo:${s.kod}`, () => {
      const ciemne = new THREE.Color(s.odcien).getHSL({}).l < 0.4;
      return new THREE.MeshPhysicalMaterial({
        color: s.odcien, metalness: 0, roughness: s.matowe ? 0.55 : 0.04,
        transmission: ciemne ? 0.55 : 0.92, thickness: 0.02, ior: 1.5,
        transparent: true, opacity: 1,
        bumpMap: s.kod === "ornament" ? this.szum : null, bumpScale: 1.2,
      });
    });
  }

  // ---------- budowa drzwi ----------

  aktualizuj(stan) {
    for (const o of this.drzwiDoUsuniecia || []) o.geometry?.dispose();
    this.drzwi.clear();
    const usun = [];
    const dodaj = (rodzic, geo, mat, x, y, z, cien = true) => {
      const m = new THREE.Mesh(geo, mat);
      m.position.set(x, y, z);
      m.castShadow = cien; m.receiveShadow = true;
      rodzic.add(m); usun.push(m);
      return m;
    };
    const box = (rodzic, mat, x0, x1, y0, y1, z0, z1, cien = true) =>
      dodaj(rodzic, new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0), mat, (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, cien);

    const W = stan.szerokosc / 100 + 0.08;
    const efekty = new Set(stan.dodatki.map((d) => d.efekt));
    const doswietle = efekty.has("doswietle"), naswietle = efekty.has("naswietle");
    const matZew = this.matKoloru(stan.kolor);
    const matWew = this.matKoloru(stan.kolorWew);
    const metal = this.matMetalu(stan.okucia);
    const szklo = this.matSzkla(stan.szklo);
    const ciemny = this.mat("uszczelka", () => new THREE.MeshStandardMaterial({ color: "#151515", roughness: 0.7 }));

    // Wszystko budujemy jak dla drzwi lewych; prawe to lustrzane odbicie grupy
    const zestaw = new THREE.Group();
    this.drzwi.add(zestaw);
    const szerOtworu = W + 2 * FW + (doswietle ? PANEL + FW : 0);
    const wysOtworu = H + FW + 0.012 + (naswietle ? PANEL + FW : 0);
    const xL = -szerOtworu / 2;
    const xSkrzydla = xL + FW + (doswietle ? PANEL + FW : 0);
    const zF0 = ZLICO + 0.01, zF1 = zF0 - FD;
    const yProg = 0.012;

    this.budujSciane(szerOtworu, wysOtworu);

    // ościeżnica (w kolorze zewnętrznym) + próg
    box(zestaw, matZew, xL, xL + FW, 0, wysOtworu, zF1, zF0);
    box(zestaw, matZew, -xL - FW, -xL, 0, wysOtworu, zF1, zF0);
    box(zestaw, matZew, xL, -xL, wysOtworu - FW, wysOtworu, zF1, zF0);
    box(zestaw, metal, xL + FW, -xL - FW, 0, yProg, zF1, zF0 + 0.02);
    if (doswietle) {
      box(zestaw, matZew, xSkrzydla - FW, xSkrzydla, 0, wysOtworu, zF1, zF0);
      box(zestaw, ciemny, xL + FW, xSkrzydla - FW, yProg, 0.1, zF1 + 0.02, zF0 - 0.02);
      box(zestaw, szklo, xL + FW, xSkrzydla - FW, 0.1, H + yProg, ZLICO - 0.045, ZLICO - 0.025, false);
    }
    if (naswietle) {
      const y0 = H + yProg;
      box(zestaw, matZew, xL + FW, -xL - FW, y0, y0 + FW, zF1, zF0);
      box(zestaw, szklo, xL + FW, -xL - FW, y0 + FW, wysOtworu - FW, ZLICO - 0.045, ZLICO - 0.025, false);
    }

    // skrzydło na zawiasie (pivot w osi zawiasów, od wewnątrz)
    const pivot = new THREE.Group();
    pivot.position.set(xSkrzydla, yProg + 0.004, ZLICO - T);
    zestaw.add(pivot);
    this.pivot = pivot;
    const skrzydlo = new THREE.Group();
    skrzydlo.position.z = T;   // lico zewnętrzne skrzydła w z = 0 grupy
    pivot.add(skrzydlo);

    const otwory = otworyPrzeszklenia(stan.przeszklenie.uklad, W);
    const ksztalt = new THREE.Shape();
    ksztalt.moveTo(0, 0); ksztalt.lineTo(W, 0); ksztalt.lineTo(W, H); ksztalt.lineTo(0, H); ksztalt.closePath();
    for (const o of otwory) {
      const p = new THREE.Path();
      if (o.typ === "kolo") p.absarc(o.cx, o.cy, o.r, 0, Math.PI * 2, true);
      else { p.moveTo(o.x0, o.y0); p.lineTo(o.x0, o.y1); p.lineTo(o.x1, o.y1); p.lineTo(o.x1, o.y0); p.closePath(); }
      ksztalt.holes.push(p);
    }
    const polowa = new THREE.ExtrudeGeometry(ksztalt, { depth: T / 2, bevelEnabled: false, curveSegments: 48 });
    dodaj(skrzydlo, polowa, matZew, 0, 0, -T / 2);
    dodaj(skrzydlo, polowa.clone(), matWew, 0, 0, -T);

    // szyby i listwy przyszybowe
    for (const o of otwory) {
      if (o.typ === "kolo") {
        dodaj(skrzydlo, new THREE.CylinderGeometry(o.r, o.r, 0.012, 48).rotateX(Math.PI / 2), szklo, o.cx, o.cy, -T / 2, false);
        dodaj(skrzydlo, new THREE.TorusGeometry(o.r + 0.004, 0.009, 12, 64), metal, o.cx, o.cy, 0.002);
        dodaj(skrzydlo, new THREE.TorusGeometry(o.r + 0.004, 0.009, 12, 64), metal, o.cx, o.cy, -T - 0.002);
      } else {
        box(skrzydlo, szklo, o.x0, o.x1, o.y0, o.y1, -T / 2 - 0.006, -T / 2 + 0.006, false);
        const s = 0.012;
        for (const z of [[0, 0.004], [-T - 0.004, -T]]) {
          box(skrzydlo, metal, o.x0 - s, o.x1 + s, o.y0 - s, o.y0, ...z);
          box(skrzydlo, metal, o.x0 - s, o.x1 + s, o.y1, o.y1 + s, ...z);
          box(skrzydlo, metal, o.x0 - s, o.x0, o.y0, o.y1, ...z);
          box(skrzydlo, metal, o.x1, o.x1 + s, o.y0, o.y1, ...z);
        }
      }
    }

    // zdobienia lica zewnętrznego
    // Kolor paneli: frezy dostają wkładki w tym kolorze, kasetony, ramka i listwa są nim malowane
    const z = zdobienia(stan.model.wzor, W, otwory);
    const matFrez = this.matFrezu(stan.kolor);
    const matPaneli = stan.kolorPaneli ? this.matKoloru(stan.kolorPaneli) : null;
    for (const r of z.frezy) {
      if (matPaneli) box(skrzydlo, matPaneli, r.x0 - 0.002, r.x1 + 0.002, r.y0 - 0.002, r.y1 + 0.002, -0.001, 0.0025, false);
      else box(skrzydlo, matFrez, r.x0, r.x1, r.y0, r.y1, -0.001, 0.0015, false);
    }
    for (const r of z.metal) box(skrzydlo, matPaneli || metal, r.x0, r.x1, r.y0, r.y1, 0, 0.004);
    for (const r of z.kasetony) {
      const sh = new THREE.Shape();
      const b = 0.022;
      sh.moveTo(r.x0 + b, r.y0 + b); sh.lineTo(r.x1 - b, r.y0 + b); sh.lineTo(r.x1 - b, r.y1 - b); sh.lineTo(r.x0 + b, r.y1 - b); sh.closePath();
      const geo = new THREE.ExtrudeGeometry(sh, { depth: 0.004, bevelEnabled: true, bevelThickness: 0.009, bevelSize: b, bevelSegments: 2 });
      dodaj(skrzydlo, geo, matPaneli || matZew, 0, 0, 0);
      box(skrzydlo, matFrez, r.x0 - 0.006, r.x1 + 0.006, r.y0 - 0.006, r.y0, -0.001, 0.001, false);
      box(skrzydlo, matFrez, r.x0 - 0.006, r.x1 + 0.006, r.y1, r.y1 + 0.006, -0.001, 0.001, false);
      box(skrzydlo, matFrez, r.x0 - 0.006, r.x0, r.y0, r.y1, -0.001, 0.001, false);
      box(skrzydlo, matFrez, r.x1, r.x1 + 0.006, r.y0, r.y1, -0.001, 0.001, false);
    }

    // okucia
    const xZamka = W - 0.075;
    const klamka = (zLica, kierunek) => {
      box(skrzydlo, metal, xZamka - 0.022, xZamka + 0.022, 0.86, 1.15, zLica, zLica + kierunek * 0.008);
      dodaj(skrzydlo, new THREE.CylinderGeometry(0.011, 0.011, 0.055, 20).rotateX(Math.PI / 2), metal, xZamka, 1.08, zLica + kierunek * 0.03);
      dodaj(skrzydlo, new THREE.CapsuleGeometry(0.0095, 0.12, 6, 16).rotateZ(Math.PI / 2), metal, xZamka - 0.06, 1.08, zLica + kierunek * 0.058);
      dodaj(skrzydlo, new THREE.CylinderGeometry(0.009, 0.009, 0.01, 16).rotateX(Math.PI / 2), ciemny, xZamka, 0.93, zLica + kierunek * 0.009, false);
    };
    klamka(-T, -1);
    if (stan.uchwyt.efekt === "klamka") {
      klamka(0, 1);
    } else {
      const [y0, y1] = stan.uchwyt.efekt === "pochwyt_dlugi" ? [0.3, 1.9] : [0.72, 1.52];
      const xp = W - 0.12;
      dodaj(skrzydlo, new THREE.CylinderGeometry(0.016, 0.016, y1 - y0, 24), metal, xp, (y0 + y1) / 2, 0.065);
      for (const y of [y0 + 0.1, y1 - 0.1]) {
        dodaj(skrzydlo, new THREE.CylinderGeometry(0.009, 0.009, 0.065, 16).rotateX(Math.PI / 2), metal, xp, y, 0.032);
      }
      box(skrzydlo, metal, xZamka - 0.014, xZamka + 0.014, 0.93, 1.03, 0, 0.006);
      dodaj(skrzydlo, new THREE.CylinderGeometry(0.008, 0.008, 0.004, 16).rotateX(Math.PI / 2), ciemny, xZamka, 0.97, 0.007, false);
    }

    // zawiasy (widoczne od środka)
    for (const y of [0.25, 1.05, 1.85]) {
      dodaj(skrzydlo, new THREE.CylinderGeometry(0.011, 0.011, 0.13, 16), metal, -0.004, y, -T - 0.004);
    }

    this.ostrzezenia = [];
    if (efekty.has("czytnik")) {
      const [xc, yc] = stan.uchwyt.efekt === "klamka" ? [xZamka, 1.32] : [W - 0.12, stan.uchwyt.efekt === "pochwyt_dlugi" ? 1.15 : 1.62];
      box(skrzydlo, ciemny, xc - 0.022, xc + 0.022, yc - 0.045, yc + 0.045, 0, 0.012);
      const led = this.mat("led", () => new THREE.MeshStandardMaterial({ color: "#59b7ff", emissive: "#3aa0ff", emissiveIntensity: 2.2 }));
      box(skrzydlo, led, xc - 0.012, xc + 0.012, yc - 0.035, yc - 0.03, 0.012, 0.0135, false);
      box(skrzydlo, this.mat("sensor", () => new THREE.MeshStandardMaterial({ color: "#2a2d33", roughness: 0.2, metalness: 0.4 })),
        xc - 0.011, xc + 0.011, yc - 0.012, yc + 0.02, 0.012, 0.0135, false);
    }
    if (efekty.has("wizjer")) {
      const punkt = { x0: W / 2, x1: W / 2, y0: 1.52, y1: 1.52 };
      if (otwory.some((o) => nachodzi(punkt, obrys(o, 0.04)))) {
        this.ostrzezenia.push("Wizjer nie mieści się przy tym przeszkleniu. Szyba i tak daje widok na zewnątrz.");
      } else {
        dodaj(skrzydlo, new THREE.CylinderGeometry(0.013, 0.013, 0.008, 24).rotateX(Math.PI / 2), metal, W / 2, 1.52, 0.004);
        dodaj(skrzydlo, new THREE.CylinderGeometry(0.006, 0.006, 0.003, 16).rotateX(Math.PI / 2), ciemny, W / 2, 1.52, 0.009, false);
      }
    }

    if (stan.kierunek === "prawe") zestaw.scale.x = -1;

    // numer domu na ścianie, po stronie zamka (poza lustrzaną grupą, żeby cyfry się nie odwracały)
    if (efekty.has("numer") && stan.numer) {
      const mapa = teksturaNumeru(stan.numer, stan.okucia.hex);
      const plansza = new THREE.Mesh(new THREE.PlaneGeometry(0.34, 0.17),
        new THREE.MeshStandardMaterial({ map: mapa, transparent: true, metalness: stan.okucia.kod === "czarny" ? 0.3 : 0.9, roughness: 0.35, alphaTest: 0.4 }));
      plansza.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: mapa, alphaTest: 0.4 });
      const strona = stan.kierunek === "prawe" ? -1 : 1;
      plansza.position.set(strona * (szerOtworu / 2 + 0.38), 1.78, 0.012);
      plansza.castShadow = true;
      this.drzwi.add(plansza); usun.push(plansza);
    }

    this.drzwiDoUsuniecia = usun;
    this.pivot.rotation.y = this.otwarcie;
  }

  // ---------- sterowanie ----------

  pokaz(strona) {
    this.strona = strona;
    const zew = strona === "zewnatrz";
    this.controls.minAzimuthAngle = -Infinity;
    this.controls.maxAzimuthAngle = Infinity;
    this.lot = {
      start: performance.now(), czas: 900,
      z: this.camera.position.clone(), do: new THREE.Vector3(zew ? 1.3 : -1.1, zew ? 1.3 : 1.45, zew ? 5.6 : -4.4),
      cz: this.controls.target.clone(), cdo: new THREE.Vector3(0, 1.12, zew ? 0 : -MUR),
    };
  }

  przelaczOtwarcie() {
    this.celOtwarcia = this.celOtwarcia ? 0 : 1.15;
    return this.celOtwarcia > 0;
  }

  zrzut(maks = 1280) {
    this.controls.update();
    this.renderer.render(this.scene, this.camera);
    const zrodlo = this.renderer.domElement;
    const skala = Math.min(1, maks / zrodlo.width);
    const c = document.createElement("canvas");
    c.width = Math.round(zrodlo.width * skala);
    c.height = Math.round(zrodlo.height * skala);
    c.getContext("2d").drawImage(zrodlo, 0, 0, c.width, c.height);
    return c.toDataURL("image/jpeg", 0.85);
  }

  klatka(t) {
    if (this.lot) {
      const p = Math.min(1, (t - this.lot.start) / this.lot.czas);
      const e = p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2;
      // przelot łukiem nad drzwiami, a nie przez ścianę
      const poz = this.lot.z.clone().lerp(this.lot.do, e);
      const luk = Math.sin(e * Math.PI);
      poz.x += luk * 2.6 * Math.sign(this.lot.z.x || 1);
      poz.y += luk * 1.4;
      this.camera.position.copy(poz);
      this.controls.target.copy(this.lot.cz.clone().lerp(this.lot.cdo, e));
      if (p >= 1) { this.lot = null; this.ustawLimity(); }
    }
    this.otwarcie += (this.celOtwarcia - this.otwarcie) * 0.08;
    if (this.pivot) this.pivot.rotation.y = this.otwarcie;
    this.controls.update();
    this.renderer.render(this.scene, this.camera);
  }
}

// Miniatura modelu w panelu (SVG)
export function miniaturaSVG(wzor) {
  const linie = [];
  const W = 40, Hs = 84, x0 = 10, y0 = 6;
  const r = (x, y, w, h, extra = "") => linie.push(`<rect x="${x0 + x}" y="${y0 + y}" width="${w}" height="${h}" ${extra}/>`);
  if (wzor === "frezy_poziome") for (let y = 18; y < 76; y += 12) r(4, y, 32, 1.2, 'class="l"');
  if (wzor === "frezy_pionowe") for (const x of [14, 19.5, 25]) r(x, 8, 1.2, 68, 'class="l"');
  if (wzor === "kasetony") for (const x of [5, 21.5]) for (const [y, h] of [[6, 22], [34, 20], [60, 15]]) r(x, y, 13.5, h, 'class="k"');
  if (wzor === "ramka") r(6, 13, 28, 62, 'class="m" fill="none"');
  if (wzor === "listwa") { r(4, 0, 3, Hs, 'class="mf"'); for (const y of [39, 42, 45]) r(17, y, 12, 0.9, 'class="mf"'); }
  return `<svg viewBox="0 0 60 96" aria-hidden="true"><rect class="d" x="${x0}" y="${y0}" width="${W}" height="${Hs}" rx="1"/>${linie.join("")}<circle class="h" cx="${x0 + W - 4}" cy="${y0 + 44}" r="1.6"/></svg>`;
}
