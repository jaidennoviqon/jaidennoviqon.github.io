// 1. The frog notices the cursor. This only works out three numbers (how far the
//    head tilts, and where the eye looks, from -1 to 1). Each design's CSS decides
//    how much to move, so some frogs barely do.
const frog = document.querySelector(".sky, .frog");
const eye = frog.querySelector(".pupil") || frog;
const above = "above" in frog.dataset; // drawn from above, nose up
const calm = matchMedia("(prefers-reduced-motion: reduce)");
let goal = { tilt: 0, x: 0, y: 0 };
let now = { tilt: 0, x: 0, y: 0 };
let moving = false;

function look(event) {
  if (calm.matches) return;
  const box = eye.getBoundingClientRect();
  if (box.bottom < -200) return; // scrolled away, nobody can see it
  const dx = event.clientX - (box.left + box.width / 2);
  const dy = event.clientY - (box.top + box.height / 2);
  const far = Math.hypot(dx, dy) || 1;
  if (above) {
    // Nose up: it turns left when you are on its left, right when you are on its right.
    goal = { tilt: (dx / (Math.abs(dx) + 160)) * 30, x: 0, y: 0 };
    if (!moving) { moving = true; requestAnimationFrame(step); }
    return;
  }
  // The painted frog faces left, so nose-down is a negative turn. The neck has limits.
  const angle = -Math.atan2(dy, Math.abs(dx) + 60) * (180 / Math.PI) * 0.45;
  goal = { tilt: Math.max(-24, Math.min(18, angle)), x: dx / far, y: dy / far };
  if (!moving) { moving = true; requestAnimationFrame(step); }
}

function step() {
  let left = 0;
  for (const key in now) {
    now[key] += (goal[key] - now[key]) * 0.1; // ease toward the goal
    left += Math.abs(goal[key] - now[key]);
    frog.style.setProperty("--" + key, now[key].toFixed(3));
  }
  moving = left > 0.01;
  if (moving) requestAnimationFrame(step);
}

addEventListener("pointermove", look, { passive: true });
addEventListener("pointerdown", look, { passive: true });

// 2. On an essay, light the section being read in the list of contents.
const links = [...document.querySelectorAll(".contents a")];
const sections = links.map((a) => document.getElementById(decodeURIComponent(a.hash.slice(1))));
function mark() {
  let current = -1;
  sections.forEach((s, i) => { if (s.getBoundingClientRect().top < innerHeight * 0.4) current = i; });
  links.forEach((a, i) => a.classList.toggle("here", i === current));
}
if (links.length) { mark(); addEventListener("scroll", mark, { passive: true }); }

// 3. On the almanac's home page, mark tonight's moon in the arch over the frog.
const arc = document.querySelector(".arc");
if (arc) {
  const days = (Date.now() - Date.UTC(2000, 0, 6, 18, 14)) / 86400000; // since a known new moon
  const month = (days / 29.530588) % 1;
  arc.children[Math.round(month * 8)].classList.add("tonight");
}
