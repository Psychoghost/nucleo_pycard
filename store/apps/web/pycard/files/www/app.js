/* PyCard — app.js
   Tiny Python IDE for NucleoOS Cardputer.
   Runs real Python in the browser via Pyodide (WASM). Zero RAM on the ESP32-S3.
 */

const $ = (id) => document.getElementById(id);
const editor = $("editor");
const consoleEl = $("console");
const statusText = $("statusText");
const dot = $("dot");
const pyodideStatus = $("pyodideStatus");
const screenEmpty = $("screenEmpty");
const screenImg = $("screenImg");

let pyodide = null;
let pyodideReady = false;

/* ---------- tiny lessons (editable, runnable) ---------- */
const LESSONS = [
  {
    label: "1 · Hello",
    code: `print("Hello, Cardputer!")
print("Python is running in your browser.")`,
  },
  {
    label: "2 · Math",
    code: `# A beginner-friendly calculator
a = 7
b = 3
print(a, "+", b, "=", a + b)
print(a, "*", b, "=", a * b)
print("2**10 =", 2 ** 10)`,
  },
  {
    label: "3 · Loop",
    code: `for i in range(1, 6):
    print("count:", i)`,
  },
  {
    label: "4 · Function",
    code: `def greet(name):
    return "Hello, " + name + "!"

print(greet("Cardputer"))
print(greet("you"))`,
  },
  {
    label: "5 · List",
    code: `colors = ["red", "green", "blue"]
for c in colors:
    print(c, "is a color")`,
  },
];

function buildLessons() {
  const box = $("examples");
  box.innerHTML = "";
  for (const les of LESSONS) {
    const b = document.createElement("button");
    b.className = "btn small secondary";
    b.textContent = les.label;
    b.title = "Load example: " + les.label;
    b.onclick = () => { editor.value = les.code; consoleClear(); };
    box.appendChild(b);
  }
}

/* ---------- console ---------- */
function consoleClear() {
  consoleEl.textContent = "";
}
function consoleWrite(text, cls = "") {
  const lines = String(text).split("\n");
  for (const line of lines) {
    const div = document.createElement("div");
    div.className = "line " + cls;
    div.textContent = line;
    consoleEl.appendChild(div);
  }
  consoleEl.scrollTop = consoleEl.scrollHeight;
}

/* ---------- status ---------- */
function setStatus(text, ok = false) {
  statusText.textContent = text;
  dot.className = "dot " + (ok ? "ok" : "");
}

/* ---------- Pyodide ---------- */
// Load Pyodide from a CDN. First load downloads it (~ a few MB) and the browser caches it.
// For fully offline use, vendor pyodide into www/vendor/ and point indexURL at it.
const PYODIDE_VERSION = "0.27.0";
const PYODIDE_URL = `https://cdn.jsdelivr.net/pyodide/v${PYODIDE_VERSION}/full/pyodide.mjs`;

async function loadPyodideModule() {
  const mod = await import(PYODIDE_URL);
  return mod.loadPyodide || mod.default;
}

async function initPython() {
  if (pyodideReady) return pyodide;
  setStatus("Loading Python (Pyodide)… first time may take a minute", false);
  pyodideStatus.textContent = "Pyodide: loading…";
  try {
    const loadPyodide = await loadPyodideModule();
    pyodide = await loadPyodide({
      indexURL: `https://cdn.jsdelivr.net/pyodide/v${PYODIDE_VERSION}/full/`,
    });
    pyodideReady = true;
    setStatus("Python ready", true);
    pyodideStatus.textContent = "Pyodide: ready";
    return pyodide;
  } catch (e) {
    setStatus("Pyodide failed: " + e.message, false);
    pyodideStatus.textContent = "Pyodide: failed";
    consoleWrite("Could not load Pyodide. Are you online? " + e.message, "err");
    throw e;
  }
}

// Capture Python stdout/stderr into the console.
// Each flushed chunk is appended directly so multi-line output (loops, lessons)
// shows completely.
function attachStdio() {
  pyodide.setStdout({
    batched: (msg) => consoleWrite(msg),
  });
  pyodide.setStderr({
    batched: (msg) => consoleWrite("ERROR: " + msg, "err"),
  });
}

/* ---------- run code ---------- */
async function runCode() {
  const code = editor.value.trim();
  if (!code) return;
  try {
    await initPython();
    attachStdio();
    consoleWrite(">>> " + code.split("\n")[0] + (code.includes("\n") ? " …" : ""), "in");
    await pyodide.runPythonAsync(code);
  } catch (e) {
    consoleWrite(e.message, "err");
  }
}

/* ---------- save / load (browser localStorage) ---------- */
function saveCode() {
  try {
    localStorage.setItem("pycard:code", editor.value);
    setStatus("Saved to browser", true);
    setTimeout(() => setStatus("Python ready", true), 1200);
  } catch (e) {
    setStatus("Save failed", false);
  }
}
function loadCode() {
  try {
    const saved = localStorage.getItem("pycard:code");
    if (saved) { editor.value = saved; setStatus("Loaded", true); }
    else setStatus("Nothing saved", false);
  } catch (e) { setStatus("Load failed", false); }
}

/* ---------- Cardputer screen preview ---------- */
// When this page is opened from the Cardputer's own IP, /api/screen streams the
// physical 240x135 panel as a BMP. Poll it so you can see the device while coding.
async function startScreenPreview() {
  const panel = $("previewPanel");
  panel.style.display = "block";
  let failures = 0;
  async function tick() {
    try {
      const t = Date.now();
      const resp = await fetch("/api/screen?t=" + t, { cache: "no-store" });
      if (!resp.ok) throw new Error("screen " + resp.status);
      const blob = await resp.blob();
      screenImg.src = URL.createObjectURL(blob);
      screenEmpty.style.display = "none";
      screenImg.style.display = "block";
      failures = 0;
    } catch (e) {
      failures++;
      if (failures <= 3) {
        screenEmpty.style.display = "block";
        screenImg.style.display = "none";
      }
    }
    setTimeout(tick, 1500);
  }
  tick();
}

/* ---------- wiring ---------- */
document.addEventListener("DOMContentLoaded", () => {
  buildLessons();
  $("btnRun").onclick = runCode;
  $("btnClear").onclick = consoleClear;
  $("btnSave").onclick = saveCode;
  $("btnLoad").onclick = loadCode;

  // Enter with Ctrl runs (convenience on keyboards)
  editor.addEventListener("keydown", (e) => {
    if (e.ctrlKey && e.key === "Enter") { e.preventDefault(); runCode(); }
  });

  // Try to show the Cardputer screen (works when opened from the device IP).
  startScreenPreview();

  setStatus("Python ready", true);
});
