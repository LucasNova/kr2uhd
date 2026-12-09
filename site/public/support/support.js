// The support page the game opens. The lists and the addresses are those of the landing page
// (data/site.json: plans, links), so they are written once.

import { liveGlow } from "../glow.js?v=3.2";

function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text != null) node.textContent = text;
  return node;
}

// A plan ending in "(?)" is not decided yet: the mark becomes a quiet tag at the right.
const MAYBE = /\s*\(\?\)$/;

async function main() {
  // the gas colour of the nebula behind the logo, as on the landing page
  liveGlow([255, 96, 175]);
  const site = await fetch("../data/site.json", { cache: "no-cache" }).then((r) => r.json());
  const plans = document.getElementById("plans");
  for (const p of site.plans || []) {
    plans.append(el("h2", "rows__head", p.when));
    for (const line of p.items) {
      const row = el("div", "row");
      row.append(el("span", "row__text", line.replace(MAYBE, "")), el("span", "row__tag", MAYBE.test(line) ? "зависит от поддержки" : ""));
      plans.append(row);
    }
  }
  for (const a of document.querySelectorAll("[data-link]")) {
    const url = site.links[a.dataset.link];
    if (typeof url === "string" && /^https:\/\//.test(url)) a.href = url;
    else {
      a.dataset.soon = "";
      a.addEventListener("click", (e) => e.preventDefault());
    }
  }
}

main().catch((err) => console.error(err));
