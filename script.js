// Team: [name, title, LinkedIn, GitHub]. Photos load from img/<name-in-lowercase-with-hyphens>.jpg
const S = "GIS Specialist", D = "Senior Geo-Developer", M = "Member", li = "https://www.linkedin.com/in/", gh = "https://github.com/";
const team = [
  ["Francis Otia", "Project Manager", "francis-otia-8652bb181/", "FrancisOtia"],
  ["Oyinloye Florence Olufemi", D, "florence-oyinloye-6018a534b", "Florence-Femi"],
  ["Daniela Sunday", D, "https://bit.ly/4AndYAn", "sundaydaniela04-alt"],
  ["Taiwo Ade-Onojobi", "GIS Specialist and Graphics Designer", "taiwoade-onojobi", "tadeonojobi-bit/Forest-Fire-Risk-Environmental-Monitoring-System-for-Yankari-Game-Reserve-Bauchi-State-Nigeria"],
  ["Jeremiah Salem", S, "salem-jeremiah-a07040261?", "JeremiahSalem"],
  ["Yakubu Enoch", S, "climateguide-ai-57587a40b", "enoch-20"],
  ["Abdulkareem Balikis", S, "abdulkareem-balikis-373627396", "Bal-kis"],
  ["Toluwalase Odunjo", S, "toluwalase-odunjo-639a3637a", "T-Odunjo/geodev-lab-project"],
  ["Olarinre Olanike", S, "olarinre-olanike-4a2777288/", "Abosedaynike1"],
  ["Ganiyu Kowiy", M, "kowiy-ganiyu-568a52296", "ganiyu-kowiy"],
  ["Onyekere Olachi Precious", M, "olachiprecious042", "onyekereolachi1-a11y"],
  ["Oloruntoba Christopher Eyitayo", M, "oloruntoba-christopher-eyitayo-08685016a", "christopheroloruntoba/geodev.lab-project"]
];

const slug = name => name.toLowerCase().replace(/\s+/g, "-");

document.getElementById("team-list").innerHTML = team.map(([name, title, l, g]) => `
  <li><div class="photo" data-name="${slug(name)}">${name.split(" ").slice(0, 2).map(w => w[0]).join("")}</div>
  <h3>${name}</h3><p>${title}, Pod 3</p>
  <a href="${l.startsWith("http") ? l : li + l}" target="_blank" rel="noopener" aria-label="${name} on LinkedIn">LinkedIn</a>
  <a href="${gh + g}" target="_blank" rel="noopener" aria-label="${name} on GitHub">GitHub</a></li>`).join("");

// Show initials until a photo is found (.jpg first, then .jpeg)
document.querySelectorAll(".photo").forEach(box => {
  const img = new Image();
  img.alt = box.dataset.name.replace(/-/g, " ");
  img.onload = () => box.replaceChildren(img);
  img.onerror = () => { if (img.src.endsWith(".jpg")) img.src = `img/${box.dataset.name}.jpeg`; };
  img.src = `img/${box.dataset.name}.jpg`;
});

document.querySelectorAll(".code button").forEach(button => {
  button.onclick = async () => {
    try {
      await navigator.clipboard.writeText(button.nextElementSibling.textContent);
      button.textContent = "Copied";
    } catch {
      button.textContent = "Select and copy";
    }
    setTimeout(() => button.textContent = "Copy", 2000);
  };
});

// Progress bar, active menu link and the indices sidecar
// Band hints: [name in the formula, Landsat 8/9 band, Sentinel-2 band]
const BANDS = [["Blue", "2", "02"], ["Green", "3", "03"], ["Red", "4", "04"], ["NIR", "5", "08"], ["SWIR1", "6", "11"], ["SWIR2", "7", "12"]];
const hint = formula => {
  const used = BANDS.filter(b => new RegExp(`\\b${b[0]}\\b`).test(formula));
  const list = (title, i, prefix) => `<div><h5>${title}</h5>${used.map(b => `<p>Band ${prefix}${b[i]} = ${b[0]}</p>`).join("")}</div>`;
  return list("For Landsat 8/9 imagery", 1, "") + list("For Sentinel-2 imagery", 2, "");
};
document.querySelectorAll(".mobile-formula").forEach(p =>
  p.insertAdjacentHTML("afterend", `<div class="bands mobile-bands">${hint(p.textContent)}</div>`));

const links = [...document.querySelectorAll("nav a")];
const steps = [...document.querySelectorAll(".step")];
function onScroll() {
  const max = document.documentElement.scrollHeight - innerHeight;
  document.getElementById("progress").style.width = `${(scrollY / max) * 100}%`;
  const current = links.filter(a => document.querySelector(a.hash).getBoundingClientRect().top < innerHeight / 3).pop();
  links.forEach(a => a.classList.toggle("active", a === current));
  const step = steps.filter(s => s.getBoundingClientRect().top < innerHeight / 2).pop() || steps[0];
  document.getElementById("stage-name").textContent = step.dataset.n;
  document.getElementById("stage-formula").textContent = step.dataset.f;
  document.getElementById("stage-bands").innerHTML = hint(step.dataset.f);
}
addEventListener("scroll", onScroll, { passive: true });
onScroll();
