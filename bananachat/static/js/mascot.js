// The sunglasses easter egg (partials/mascot.html, css/mascot.css): the banana hops on every click, and enough
// clicks in a row put sunglasses on it, kept in this browser; as many again take them off. data-mascot-shades="0"
// switches the egg off. Key sequences such as the Konami code are banana-eggs.js's, not this script's.
//
// Ported from BananaWiki (bananawiki/core/mascot.py and bananawiki/core/static/mascot/ in that tree).
import { t, toast } from "./core.js";

const STORE_KEY = "bananachat.mascot.shades";
const SVG_NS = "http://www.w3.org/2000/svg";

function remembered() {
  try {
    return window.localStorage.getItem(STORE_KEY) === "1";
  } catch {
    return false;
  }
}

function remember(on) {
  try {
    if (on) window.localStorage.setItem(STORE_KEY, "1");
    else window.localStorage.removeItem(STORE_KEY);
  } catch {
    // Storage blocked: the sunglasses stay until the page is left.
  }
}

const on = (button, egg) => button.dataset[egg] !== "0"; // an easter egg is on for this page

function initMascot(button, sprite) {
  const needed = Math.max(1, Number.parseInt(button.dataset.mascotClicks, 10) || 0);
  const timers = {};
  let clicks = 0;

  const replay = (className, ms) => {
    clearTimeout(timers[className]); // a click mid-hop restarts it instead of cutting the next one short
    button.classList.remove(className);
    void button.offsetWidth; // restart the animation
    button.classList.add(className);
    timers[className] = setTimeout(() => button.classList.remove(className), ms);
  };

  const wear = (on) => {
    sprite.classList.toggle("mascot-sprite--shades", on);
    const label = t(on ? "mascot.label_shades" : "mascot.label");
    button.setAttribute("aria-label", label);
    button.setAttribute("title", label);
  };

  // The glint is one white art pixel wide and runs across both lenses once they have landed (mascot.css).
  const drop = () => {
    const shades = sprite.querySelector(".mascot__shades");
    if (shades && !shades.querySelector(".mascot__glint")) {
      const glint = document.createElementNS(SVG_NS, "rect");
      const attributes = { class: "mascot__glint", x: 4, y: 6, width: 1, height: 2, fill: "#ffffff" };
      for (const [name, value] of Object.entries(attributes)) glint.setAttribute(name, value);
      shades.append(glint);
    }
    replay("mascot--shades-drop", 950);
  };

  if (remembered() && on(button, "mascotShades")) wear(true);

  // Switched off live (customise page): the sunglasses come off and a half-done click count is forgotten.
  button.addEventListener("bananachat:eggs", () => {
    if (!on(button, "mascotShades") && sprite.classList.contains("mascot-sprite--shades")) wear(false);
    else if (on(button, "mascotShades") && remembered()) wear(true);
    clicks = 0;
    button.classList.remove("mascot--eager");
  });

  button.addEventListener("click", () => {
    if (!on(button, "mascotShades")) {
      replay("mascot--hop", 450);
      return;
    }
    clicks += 1;
    // Past half way, the hop gets higher.
    if (clicks * 2 >= needed) button.classList.add("mascot--eager");
    replay("mascot--hop", 450);
    if (clicks < needed) return;
    const wearing = !sprite.classList.contains("mascot-sprite--shades");
    remember(wearing);
    wear(wearing);
    if (wearing) drop();
    toast(t(wearing ? "mascot.unlocked" : "mascot.shades_off"), "success");
    clicks = 0;
    button.classList.remove("mascot--eager");
  });
}

const button = document.querySelector("[data-mascot]");
const sprite = button?.querySelector(".mascot-sprite");
if (sprite) initMascot(button, sprite);
