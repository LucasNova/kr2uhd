// Landing page of the "Сияние" mod. All content comes from data/site.json and
// data/changelog.json; nothing is loaded from other hosts.

import { liveGlow } from "./glow.js?v=3.2";

const $ = (id) => document.getElementById(id);

function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text != null) node.textContent = text;
  return node;
}

// Text of the data files: a word with a hyphen ("3D-моделирование") is kept on one line.
function prose(tag, cls, text) {
  const node = el(tag, cls);
  for (const part of String(text || "").split(/(\S+-\S+)/)) {
    if (!part) continue;
    node.append(/^\S+-\S+$/.test(part) ? el("span", "nb", part) : part);
  }
  return node;
}

function formatDate(iso) {
  const d = new Date(iso + "T00:00:00");
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("ru-RU", { day: "numeric", month: "long", year: "numeric" });
}

function isHttp(url) {
  return typeof url === "string" && /^https:\/\//.test(url);
}

// Support and download buttons: one place for the addresses (site.json → links).
function wireLinks(links) {
  for (const a of document.querySelectorAll("[data-link]")) {
    const url = links[a.dataset.link];
    if (isHttp(url)) {
      a.href = url;
      if (a.dataset.link !== "download") {
        a.target = "_blank";
        a.rel = "noopener";
      }
    } else {
      a.dataset.soon = "";
    }
  }
}

// Carousel of comparisons. The slanted line between the original and the mod walks by itself; holding
// the mouse button (or a finger) takes it over, and three seconds after release it walks again.
const SLIDE_MS = 5000;
const REST_MS = 3000;

function renderCompare(items) {
  const frame = $("car-frame");
  const slides = $("car-slides");
  const nav = $("car-nav");
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;

  const media = (item, tag) => {
    if (item.video) {
      const v = el("video", "slide__media");
      v.muted = true;
      v.loop = true;
      v.playsInline = true;
      v.preload = "auto";
      v.poster = item[tag];
      v.src = item.video[tag];
      return v;
    }
    const im = el("img", "slide__media");
    im.src = item[tag];
    im.alt = (tag === "before" ? item.beforeLabel : item.afterLabel) + ": " + item.tab;
    im.decoding = "async";
    return im;
  };

  const parts = items.map((item, i) => {
    const slide = el("div", "slide");
    if (item.pan) slide.classList.add("slide--pan");
    const before = el("div", "slide__layer");
    const after = el("div", "slide__layer slide__layer--after");
    before.append(media(item, "before"));
    after.append(media(item, "after"));
    slide.append(before, after);
    slides.append(slide);

    const seg = el("button", "car__seg");
    seg.type = "button";
    seg.role = "tab";
    seg.append(el("i"), el("span", null, item.tab));
    seg.addEventListener("click", () => show(i));
    seg.addEventListener("keydown", (e) => {
      const step = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
      if (!step) return;
      e.preventDefault();
      show(cur + step);
      parts[cur].seg.focus();
    });
    nav.append(seg);
    return { item, slide, seg, videos: [...slide.querySelectorAll("video")] };
  });
  if (!parts.length) return;

  // The line runs like "\\" and travels from beyond one corner to beyond the other, so every part of
  // the picture is seen both ways. REACH: how far past the frame its middle goes, in % of the width.
  const REACH = (9 / 16 / 2) * 100;
  const WALK_MS = SLIDE_MS * 2;
  let cur = -1, elapsed = 0, walk = WALK_MS / 4, pan = 0, pos = 100 + REACH;
  let hold = false, released = -1e9, visible = false, last = 0;

  function show(i) {
    cur = (i + parts.length) % parts.length;
    elapsed = 0;
    parts.forEach((p, k) => {
      const on = k === cur;
      p.slide.classList.toggle("is-on", on);
      p.seg.setAttribute("aria-selected", String(on));
      p.seg.style.setProperty("--p", 0);
      for (const v of p.videos) {
        if (on) {
          v.currentTime = 0;
          v.play().catch(() => {});
        } else v.pause();
      }
    });
    const { item } = parts[cur];
    $("car-title").textContent = item.tab;
    $("car-before").textContent = item.beforeLabel;
    $("car-after").textContent = item.afterLabel;
    frame.style.setProperty("--zoom", item.pan || 1);
  }

  // Puts the line at pos. Its knob rides the frame's other diagonal at an even pace: in the top right
  // corner when the line is there, in the bottom left corner when the line is there.
  const place = () => {
    const h = frame.clientHeight;
    const t = (pos + REACH) / (100 + 2 * REACH);
    frame.style.setProperty("--pos", pos.toFixed(3) + "%");
    frame.style.setProperty("--knob", ((0.5 - t) * h * Math.SQRT2).toFixed(1) + "px");
  };

  // The line leans 45 degrees, so the place under the pointer depends on its height too.
  const grab = (e) => {
    const r = frame.getBoundingClientRect();
    const x = e.clientX - r.left - (e.clientY - r.top) + r.height / 2;
    pos = Math.max(-REACH, Math.min(100 + REACH, (x / r.width) * 100));
    place();
  };
  frame.addEventListener("pointerdown", (e) => {
    if (e.button !== 0) return;
    hold = true;
    frame.classList.add("is-used");
    frame.setPointerCapture(e.pointerId);
    grab(e);
  });
  frame.addEventListener("pointermove", (e) => { if (hold) grab(e); });
  const drop = () => {
    if (!hold) return;
    hold = false;
    released = performance.now();
  };
  frame.addEventListener("pointerup", drop);
  frame.addEventListener("pointercancel", drop);

  function tick(now) {
    const dt = Math.min(100, now - last);
    last = now;
    if (visible && !document.hidden) {
      const p = parts[cur];
      // Both videos of a slide stay on the same frame.
      if (p.videos.length === 2 && Math.abs(p.videos[1].currentTime - p.videos[0].currentTime) > 0.07) {
        p.videos[1].currentTime = p.videos[0].currentTime;
      }
      if (p.item.pan) {
        pan += dt;
        const reach = ((1 - 1 / p.item.pan) / 2) * 100;
        frame.style.setProperty("--px", (reach * 0.9 * Math.sin(pan / 6500)).toFixed(3) + "%");
        frame.style.setProperty("--py", (reach * 0.7 * Math.sin(pan / 9000 + 1)).toFixed(3) + "%");
      }
      if (!hold && now - released > REST_MS && !still) {
        elapsed += dt;
        walk += dt;
        const target = 50 + (50 + REACH) * Math.sin((walk / WALK_MS) * Math.PI * 2);
        pos += (target - pos) * Math.min(1, dt / 350);
        place();
        if (elapsed >= SLIDE_MS) show(cur + 1);
        else p.seg.style.setProperty("--p", (elapsed / SLIDE_MS).toFixed(4));
      }
    }
    requestAnimationFrame(tick);
  }

  show(0);
  new IntersectionObserver((entries) => { visible = entries.some((e) => e.isIntersecting); }, { threshold: 0.3 }).observe(frame);
  requestAnimationFrame((now) => { last = now; tick(now); });
}

// One row per change: what, how it was made, a short note. Rows of one group ("group" in the data)
// go under its heading.
function renderFeatures(features) {
  const list = $("features-list");
  let group = null;
  for (const f of features) {
    if (f.group && f.group !== group) {
      group = f.group;
      list.append(el("h3", "rows__head", group));
    }
    const row = el("div", "row");
    row.append(el("b", null, f.title), prose("span", "row__text", f.text), el("span", "row__tag", f.tag || ""));
    list.append(row);
  }
}

// The version on the page is that of the last release of the mod on GitHub (its tag, "v0.1.3", and its
// date). It is asked once per visit; without an answer the page keeps the version written in site.json.
const RELEASES = "https://api.github.com/repos/LucasNova/kr2uhd/releases/latest";

async function latestRelease() {
  try {
    const kept = sessionStorage.getItem("release");
    if (kept) return JSON.parse(kept);
    const r = await fetch(RELEASES, { headers: { Accept: "application/vnd.github+json" }, signal: AbortSignal.timeout(4000) });
    if (!r.ok) return null;
    const data = await r.json();
    const version = String(data.tag_name || "").replace(/^v/, "");
    if (!/^\d+(\.\d+)*$/.test(version)) return null;
    const last = { version, date: String(data.published_at || "").slice(0, 10) };
    sessionStorage.setItem("release", JSON.stringify(last));
    return last;
  } catch {
    return null;
  }
}

function renderRelease(release) {
  const card = $("release-card");
  const ver = el("div", "release__ver");
  const num = el("b", null, release.version);
  const when = el("span", "release__date");
  ver.append(el("span", null, "Текущая версия"), num, when);
  latestRelease().then((last) => {
    if (!last) return;
    num.textContent = last.version;
    when.textContent = formatDate(last.date);
  });
  const meta = el("ul", "release__meta");
  for (const [name, value] of [["Нужна игра", release.game]]) {
    const li = el("li");
    li.append(el("span", null, name), document.createTextNode(value));
    meta.append(li);
  }
  const btn = el("a", "btn btn--main");
  btn.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10 2h4v9h4.5L12 18.5 5.500 11H10zM4 20h16v2.500H4z"/></svg>';
  btn.append("Скачать");
  btn.dataset.link = "download";
  btn.href = "#release";
  card.append(ver, meta, btn);
}

function renderPlans(plans) {
  $("plans-box").hidden = !plans.length;
  for (const p of plans) {
    const dd = el("dd");
    for (const line of p.items) dd.append(prose("span", null, line));
    $("plans").append(el("dt", null, p.when), dd);
  }
}

function renderAi(ai) {
  const head = el("h3", null, ai.title);
  $("ai").append(head);
  for (const line of ai.text) $("ai").append(prose("p", null, line));
}

// The first release is the whole page above; the history appears with the second entry.
function renderChangelog(log) {
  if (log.length < 2) return;
  const box = $("changelog");
  for (const entry of log) {
    const d = el("details", "log");
    const s = el("summary");
    const t = el("time", null, formatDate(entry.date));
    t.dateTime = entry.date;
    s.append(el("span", null, entry.version), t);
    const ul = el("ul");
    for (const item of entry.items) ul.append(prose("li", null, item));
    d.append(s, ul);
    if (entry.note) d.append(el("p", "log__note", entry.note));
    box.append(d);
  }
}

// The sky behind the page: scrolling carries its layers (--sp), the pointer shifts them a little.
function skyMotion() {
  const sky = $("sky");
  const layers = [...sky.children];
  const set = (name, value) => { for (const l of layers) l.style.setProperty(name, value); };
  const scrolled = () => {
    const room = document.documentElement.scrollHeight - innerHeight;
    set("--sp", room > 0 ? Math.min(1, Math.max(0, scrollY / room)).toFixed(4) : 0);
    sky.style.setProperty("--dim", Math.min(1, scrollY / innerHeight).toFixed(3));
  };
  addEventListener("scroll", scrolled, { passive: true });
  addEventListener("resize", scrolled);
  new ResizeObserver(scrolled).observe(document.body);
  scrolled();

  if (matchMedia("(prefers-reduced-motion: reduce)").matches || !matchMedia("(pointer: fine)").matches) return;
  let tx = 0, ty = 0, x = 0, y = 0, running = false;
  const step = () => {
    x += (tx - x) * 0.06;
    y += (ty - y) * 0.06;
    set("--mx", x.toFixed(4));
    set("--my", y.toFixed(4));
    running = Math.abs(tx - x) + Math.abs(ty - y) > 0.001;
    if (running) requestAnimationFrame(step);
  };
  addEventListener("pointermove", (e) => {
    tx = (e.clientX / innerWidth) * 2 - 1;
    ty = (e.clientY / innerHeight) * 2 - 1;
    if (!running) {
      running = true;
      requestAnimationFrame(step);
    }
  });
}

async function main() {
  skyMotion();
  // the gas colour of the nebula behind the logo (bg13 in UHD\skies.txt of the mod)
  const TONE = [255, 96, 175];
  liveGlow(TONE);
  const [site, log] = await Promise.all([
    fetch("data/site.json", { cache: "no-cache" }).then((r) => r.json()),
    fetch("data/changelog.json", { cache: "no-cache" }).then((r) => r.json()),
  ]);
  renderCompare(site.comparisons);
  renderFeatures(site.features);
  renderRelease(site.release);
  renderPlans(site.plans || []);
  renderAi(site.ai);
  renderChangelog(log);
  wireLinks(site.links);
}

main().catch((err) => console.error(err));
