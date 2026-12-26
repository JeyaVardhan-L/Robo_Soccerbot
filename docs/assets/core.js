"use strict";
/* Shared by every page: theme, header, footer and the display face from the Callsign design. */
const $ = (s) => document.querySelector(s);
const $$ = (s) => [...document.querySelectorAll(s)];

const go = (...p) => ({ z: false, p }), gz = (...p) => ({ z: true, p });
const O = gz([15,15],[85,15],[85,185],[15,185]);
const P = go([15,200],[15,15,0],[85,15],[85,108],[15,108,0]);
const G = {
  A:{w:100,l:[go([15,200],[15,15],[85,15],[85,200]),go([15,108],[85,108])]},
  B:{w:100,l:[go([15,100,0],[79,100],[79,15],[15,15,0],[15,185,0],[85,185],[85,100],[15,100,0])]},
  C:{w:100,l:[go([85,64],[85,15],[15,15],[15,185],[85,185],[85,136])]},
  D:{w:100,l:[gz([15,15,0],[85,15],[85,185],[15,185,0])]},
  E:{w:96,l:[go([96,15],[15,15,0],[15,185,0],[96,185]),go([15,100],[84,100])]},
  F:{w:94,l:[go([94,15],[15,15,0],[15,200]),go([15,104],[82,104])]},
  G:{w:100,l:[go([85,64],[85,15],[15,15],[15,185],[85,185],[85,104,0],[50,104])]},
  H:{w:100,l:[go([15,0],[15,200]),go([85,0],[85,200]),go([15,100],[85,100])]},
  I:{w:30,l:[go([15,0],[15,200])]},
  K:{w:100,l:[go([15,0],[15,200]),go([96,-6],[26,104,0],[96,206])]},
  L:{w:92,l:[go([15,0],[15,185,0],[92,185])]},
  M:{w:126,l:[go([15,200],[15,15,0],[63,118,0],[111,15,0],[111,200])]},
  N:{w:104,l:[go([15,0],[15,200]),go([89,0],[89,200]),go([8,-12],[96,212])]},
  O:{w:100,l:[O]}, P:{w:100,l:[P]},
  R:{w:100,l:[P,go([44,108],[92,208])]},
  S:{w:100,l:[go([100,15],[15,15],[15,100],[85,100],[85,185],[0,185])]},
  T:{w:100,l:[go([0,15],[100,15]),go([50,15],[50,200])]},
  U:{w:100,l:[go([15,0],[15,185],[85,185],[85,0])]},
  V:{w:104,l:[go([6,-14],[52,196,0],[98,-14])]},
  W:{w:126,l:[go([15,0],[15,185,0],[63,96,0],[111,185,0],[111,0])]},
  Y:{w:104,l:[go([4,-14],[52,96,0],[100,-14]),go([52,96],[52,200])]},
  "0":{w:100,l:[O]},
  "1":{w:60,l:[go([0,15],[36,15,0],[36,200])]},
  "2":{w:100,l:[go([0,15],[85,15],[85,100],[15,100],[15,185,0],[100,185])]},
  "3":{w:100,l:[go([0,15],[85,15],[85,185],[0,185]),go([30,100],[85,100])]},
  "4":{w:100,l:[go([70,4,0],[14,124,0],[100,124]),go([70,0],[70,200])]},
  "5":{w:100,l:[go([100,15],[15,15,0],[15,100],[85,100],[85,185],[0,185])]},
  "6":{w:100,l:[go([92,15],[15,15],[15,185],[85,185],[85,100],[15,100,0])]},
  "7":{w:96,l:[go([0,15],[81,15,0],[34,212,0])]},
  "8":{w:100,l:[O,go([15,100],[85,100])]},
  "9":{w:100,l:[go([8,185],[85,185],[85,15],[15,15],[15,100],[85,100,0])]},
  " ":{w:44,l:[]},
};
function corner(v,p,q){
  const r = v.length > 2 ? v[2] : 22, l1 = Math.hypot(v[0]-p[0],v[1]-p[1]), l2 = Math.hypot(q[0]-v[0],q[1]-v[1]);
  const c = Math.min(r,l1/2,l2/2);
  if (!(c > 0)) return `L${v[0]} ${v[1]}`;
  return `L${v[0]+(p[0]-v[0])/l1*c} ${v[1]+(p[1]-v[1])/l1*c}Q${v[0]} ${v[1]} ${v[0]+(q[0]-v[0])/l2*c} ${v[1]+(q[1]-v[1])/l2*c}`;
}
function linePath({z,p}){
  const n = p.length;
  if (z) return `M${(p[n-1][0]+p[0][0])/2} ${(p[n-1][1]+p[0][1])/2}` + p.map((v,i)=>corner(v,p[(i+n-1)%n],p[(i+1)%n])).join("") + "Z";
  let d = `M${p[0][0]} ${p[0][1]}`;
  for (let i = 1; i < n-1; i++) d += corner(p[i],p[i-1],p[i+1]);
  return d + `L${p[n-1][0]} ${p[n-1][1]}`;
}
let uid = 0;
/** Text in the face. seg: cut into meter segments. redFrom: letters lit in the accent. */
function word(text, { seg = false, redFrom = 99, vertical = false, label = true } = {}) {
  let x = 0, body = "";
  [...text.toUpperCase()].forEach((ch, i) => {
    const g = G[ch] || G[" "], id = "g" + ++uid;
    let gaps = "";
    if (seg) {
      const n = Math.max(1, Math.round((g.w + 6) / 28)), w = (g.w - (n-1)*6) / n;
      for (let k = 1; k < n; k++) gaps += `<rect x="${k*(w+6)-6}" y="-2" width="6" height="204" fill="var(--ground)"/>`;
      gaps += `<rect y="99" width="${g.w}" height="2" fill="var(--ground)"/>`;
    }
    body += `<g transform="translate(${x} 0)"><clipPath id="${id}"><rect x="-.5" width="${g.w+1}" height="200"/></clipPath>` +
      `<path clip-path="url(#${id})" d="${g.l.map(linePath).join("")}" fill="none" stroke="${i >= redFrom ? "var(--tally)" : "currentColor"}" stroke-width="30" stroke-miterlimit="8"/>${gaps}</g>`;
    x += g.w + 14;
  });
  const W = x - 14;
  const a = label ? `role="img" aria-label="${text}"` : `aria-hidden="true"`;
  return vertical
    ? `<svg ${a} viewBox="0 0 200 ${W}" preserveAspectRatio="xMidYMax meet"><g transform="translate(0 ${W}) rotate(-90)">${body}</g></svg>`
    : `<svg ${a} viewBox="0 0 ${W} 200" preserveAspectRatio="xMinYMid meet">${body}</svg>`;
}

/* ---------- theme ---------- */
const store = { get: () => { try { return localStorage.getItem("bot-theme"); } catch { return null; } },
                set: (v) => { try { localStorage.setItem("bot-theme", v); } catch { /* private window */ } } };
document.documentElement.dataset.theme = store.get() || (matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark");

/* ---------- header, titles, footer ---------- */
const PAGES = [["index.html", "Home"], ["viewer.html", "3D viewer"], ["layout.html", "Layout"], ["hooks.html", "Hooks"], ["files.html", "Files"],
  ["plan.html", "Build plan"], ["history.html", "History"], ["sources.html", "Sources"]];
(function () {
  const here = document.body.dataset.page;
  const head = document.createElement("header");
  head.className = "nav";
  head.innerHTML = `<a class="brand" href="index.html">Soccer Bot <span class="mono">V3</span></a>
    <nav aria-label="Pages"><ul class="links">${PAGES.map(([h, t]) => `<li><a href="${h}"${h === here ? ' aria-current="page"' : ""}>${t}</a></li>`).join("")}</ul></nav>
    <button class="theme" type="button"></button>`;
  document.body.prepend(head);

  const nav = head.querySelector("nav"), current = nav.querySelector("[aria-current]");   // keep it in view on phones
  if (current) nav.scrollLeft = current.offsetLeft + current.offsetWidth / 2 - nav.clientWidth / 2;
  const btn = head.querySelector(".theme");
  const paint = () => { btn.textContent = document.documentElement.dataset.theme === "dark" ? "Light" : "Dark"; };
  btn.addEventListener("click", () => {
    const t = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = t; store.set(t); paint();
    dispatchEvent(new Event("themechange"));
  });
  paint();
  head.querySelector("[aria-current]")?.scrollIntoView({ block: "nearest", inline: "nearest" });
  $$("[data-g]").forEach((h) => { h.innerHTML = word(h.dataset.g); });
})();

/* ---------- part names ---------- */
const PARTS = {
  base_plate: ["Base plate", "Every mounting hole, battery strap slots and the four holes for the front hook."],
  motor_clamp: ["Motor clamp", "An L bracket on the motor's 31 mm hole circle. Feet and gussets sit beside the gearbox."],
  saddle: ["Saddle", "Cradle under the back of the motor, 65 mm from the face."],
  saddle_cap: ["Saddle cap", "Closes over the motor and bolts through the saddle and plate."],
  top_deck: ["Top deck", "Carries the drivers, Arduino, receiver and the body posts."],
  frame_channel: ["Frame channel", "Ties the plate to the deck between the front and rear motors on each side."],
  outrigger: ["Outrigger", "Reaches from under the plate to the hoop, between the two wheels."],
  bumper_hoop: ["Bumper hoop", "One flat bar bent round the sides and back, with short returns over the front corners."],
  front_bracket: ["Front bracket R", "Holds the right front return of the hoop."],
  front_bracket_left: ["Front bracket L", "Holds the left front return of the hoop."],
  rear_bracket: ["Rear bracket R", "Holds the back of the hoop."],
  rear_bracket_left: ["Rear bracket L", "Holds the back of the hoop."],
  body_top: ["Body centre", "One GI strip folded into the tail, roof and sloped nose."],
  body_side: ["Body side R", "Sloped GI side of the centre body, riveted along the roof edge."],
  body_side_left: ["Body side L", "Same blank as the right side, folded the other way."],
  fender_face: ["Fender face", "Side panel with open wheel arches. Two M3 screws into the hoop."],
  fender_cap: ["Fender top", "One GI strip folded to follow the top of the fender face."],
  brace_rear: ["Rear strap R", "Ties the fender to the centre body."],
  brace_rear_left: ["Rear strap L", "Ties the fender to the centre body."],
  brace_front: ["Front strap R", "Ties the fender to the centre body."],
  brace_front_left: ["Front strap L", "Ties the fender to the centre body."],
  body_shell: ["Body shell", "One bent sheet over the wheels and electronics, open front and back."],
};

/* ---------- top view, shared by the home tile and the layout page ---------- */
function topView({ facts, holes }, full) {
  const rect = (x, y, w, h, extra) => `<rect x="${x - w/2}" y="${-y - h/2}" width="${w}" height="${h}" ${extra}/>`;
  const out = 'fill="none" stroke="currentColor"';
  let s = `<path d="M-75 -134H-137Q-147 -134 -147 -124V124Q-147 134 -137 134H137Q147 134 147 124V-124Q147 -134 137 -134H75" fill="none" stroke="currentColor" stroke-width="4"/>`;
  s += rect(0, 0, 206, 250, `rx="12" ${out} stroke-width="1.5"`);
  s += rect(0, 125 + facts.hook / 2, 140, facts.hook, 'fill="none" stroke="var(--tally)" stroke-dasharray="6 4"');
  for (const sx of [-1, 1]) for (const sy of [-1, 1]) {
    s += rect(sx * 121, sy * 75, 30, 100, `rx="6" ${out} opacity=".45"`);
    s += rect(sx * 57.5, sy * 75, 81, 37, `${out} opacity=".45"`);
  }
  s += rect(0, 0, 135, 45, `${out} stroke-dasharray="4 3"`);
  s += holes.map((h) => `<circle cx="${h.x}" cy="${-h.y}" r="${h.d/2}" fill="${h.for === "front hook" ? "var(--tally)" : "currentColor"}"/>`).join("");
  if (full) s += `<text y="4" text-anchor="middle">battery</text><text y="-142" text-anchor="middle" fill="var(--tally)">hook zone</text>` +
    `<path d="M-147 158H147M-147 152v12M147 152v12" ${out}/><text y="175" text-anchor="middle">${facts.width}</text>`;
  return `<svg viewBox="-160 -180 320 ${full ? 364 : 340}" role="img" aria-label="Top view with hoop, motors, wheels, battery, holes and hook zone" style="color:var(--ink)">${s}</svg>`;
}
