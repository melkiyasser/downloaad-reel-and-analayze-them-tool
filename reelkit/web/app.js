/* ReelKit front end: plain JavaScript, no build step. */
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const enc = encodeURIComponent;

async function api(path, { method = "GET", body } = {}) {
  const r = await fetch(path, {
    method, headers: { "Content-Type": "application/json", "X-ReelKit": "1" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  let data = {};
  try { data = await r.json(); } catch { /* empty reply */ }
  if (!r.ok) throw Object.assign(new Error(data.error || `Something went wrong (${r.status}).`), { kind: data.kind, browser: data.browser });
  return data;
}

const fmtDur = s => {
  if (!s && s !== 0) return "";
  s = Math.round(s);
  const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), sec = s % 60;
  return (h ? h + ":" + String(m).padStart(2, "0") : m) + ":" + String(sec).padStart(2, "0");
};
const fmtNum = n => n == null ? "" : n >= 1e6 ? (n / 1e6).toFixed(1).replace(/\.0$/, "") + "M" : n >= 1e3 ? (n / 1e3).toFixed(1).replace(/\.0$/, "") + "K" : String(n);
const fmtSize = n => n >= 1 << 30 ? (n / (1 << 30)).toFixed(1) + " GB" : n >= 1 << 20 ? (n / (1 << 20)).toFixed(1) + " MB" : Math.max(1, Math.round(n / 1024)) + " KB";
const media = (item, file, save) => `/media/${enc(item)}/${enc(file)}${save ? "?save=1" : ""}`;


/* ---------- the strips: kinds of video you can make ---------- */
const STRIP_A = [
  ["YouTube in 4K", "video", { quality: "2160" }], ["Instagram Reels", "video"], ["TikToks", "video"],
  ["X / Twitter clips", "video"], ["Facebook videos", "video"], ["Vimeo films", "video"], ["Twitch clips", "video"],
  ["Reddit videos", "video"], ["SoundCloud tracks", "audio"], ["Dailymotion", "video"], ["Bandcamp albums", "audio"],
  ["1,800+ more sites", "video"],
];
const STRIP_B = [
  ["Podcasts", "audio", { audio_format: "mp3" }, "→ MP3"], ["Songs", "audio", { audio_format: "m4a" }, "→ M4A"],
  ["Tutorials", "video", { quality: "1080" }, "→ offline"], ["Recipes", "video", {}, "→ saved forever"],
  ["Voice clips", "audio", { audio_format: "wav" }, "→ WAV"], ["Playlists", "audio", {}, "→ one paste"],
  ["Lectures", "video", { quality: "720" }, "→ small MP4"], ["B-roll", "video", { quality: "2160" }, "→ 4K for your edit"],
  ["Live replays", "video", {}, "→ keep a copy"], ["Courses", "video", {}, "→ watch on the plane"],
];
const CLASSIFIEDS = [
  ["Save the recipe before it disappears", "Any reel, TikTok or short, kept as an MP4 that plays on every phone and computer.", "Video", "video", {}],
  ["Watch it on the plane", "Tutorials, courses and talks in 1080p, ready to play with no connection at all.", "Video · 1080p", "video", { quality: "1080" }],
  ["Footage for your next edit", "The sharpest version the site has, up to 4K, in a format CapCut, Premiere and DaVinci open.", "Video · 4K", "video", { quality: "2160" }],
  ["The podcast for your commute", "Just the sound, as an MP3 for your phone, your car or the gym.", "Audio · MP3", "audio", { audio_format: "mp3" }],
  ["A sound for your project", "Uncompressed WAV, ready to drop into GarageBand, Audacity or any editor.", "Audio · WAV", "audio", { audio_format: "wav" }],
  ["A whole playlist, one paste", "Paste a playlist, or fifty links one per line. They download one after another while you do something else.", "Batch", "audio", {}],
];

function stripButtons(list) {
  const one = list.map(([t, mode, extra = {}, small = ""]) =>
    `<button type="button" data-mode="${mode}" data-extra='${esc(JSON.stringify(extra))}'>${esc(t)}${small ? ` <small>${esc(small)}</small>` : ""}</button>`).join("");
  return one + one.replace(/<button /g, '<button tabindex="-1" aria-hidden="true" ');  // second copy makes the loop seamless
}
$("#strip-a").innerHTML = stripButtons(STRIP_A);
$("#strip-b").innerHTML = stripButtons(STRIP_B);
$("#cl-grid").innerHTML = CLASSIFIEDS.map(([h, p, chip, mode, extra], i) => `
  <button type="button" class="cl" data-mode="${mode}" data-extra='${esc(JSON.stringify(extra))}'>
    <span class="no">No. ${String(i + 1).padStart(2, "0")}</span><h4>${esc(h)}</h4><p>${esc(p)}</p>
    <span class="chip">${esc(chip)}</span><span class="try">Set it up →</span>
  </button>`).join("");

function applyPreset(mode, extra) {
  $(`input[name=mode][value=${mode}]`).checked = true;
  if (extra.quality) $("#quality").value = extra.quality;
  if (extra.audio_format) $("#audio_format").value = extra.audio_format;
  syncOptions();
  go("front");
  window.scrollTo({ top: $(".lead").offsetTop - 12, behavior: "smooth" });
  setTimeout(() => $("#links").focus({ preventScroll: true }), 350);
}
document.addEventListener("click", e => {
  const b = e.target.closest("[data-mode]");
  if (b && !b.matches("input")) applyPreset(b.dataset.mode, JSON.parse(b.dataset.extra || "{}"));
  const nav = e.target.closest("[data-go]");
  if (nav) { e.preventDefault(); go(nav.dataset.go); }
});

/* ---------- sections ---------- */
function go(name) {
  $$(".page").forEach(p => p.hidden = p.id !== name);
  $$(".sections button").forEach(b => b.classList.toggle("on", b.dataset.go === name));
  if (name === "library") loadLibrary();
  if (name === "desk") loadDesk(true);
  if (location.hash.slice(1) !== name) history.replaceState(null, "", "#" + name);
}

/* ---------- toast ---------- */
let toastTimer;
function toast(msg, action) {
  const t = $("#toast");
  t.innerHTML = `<span>${esc(msg)}</span>` + (action ? `<button type="button">${esc(action.label)}</button>` : "");
  if (action) $("button", t).onclick = () => { t.hidden = true; action.run(); };
  t.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.hidden = true, action ? 7000 : 3500);
}

/* ---------- the paste box ---------- */
const links = $("#links");
let probed = null, probeSeq = 0;

const urlsIn = text => [...new Set(text.split(/[\s,]+/).map(s => s.trim()).filter(s => /^https?:\/\/\S+\.\S+/i.test(s)))];

function grow() { links.style.height = "auto"; links.style.height = Math.min(links.scrollHeight, 220) + "px"; }

let probeTimer;
links.addEventListener("input", () => { grow(); clearTimeout(probeTimer); probeTimer = setTimeout(readLinks, 450); });
links.addEventListener("paste", () => setTimeout(() => { grow(); readLinks(); }, 0));
links.addEventListener("keydown", e => { if (e.key === "Enter" && !e.shiftKey && urlsIn(links.value).length <= 1) { e.preventDefault(); if (!$("#go").disabled) start(); } });
$("#paste-btn").onclick = async () => {
  try { links.value = await navigator.clipboard.readText(); grow(); readLinks(); }
  catch { links.focus(); toast("Press Ctrl+V (or ⌘V on a Mac) to paste."); }
};

async function readLinks() {
  const urls = urlsIn(links.value);
  const pv = $("#preview");
  $("#grab-error").hidden = true;
  const seq = ++probeSeq;
  probed = null;
  if (!urls.length) { pv.hidden = true; setGo(); return; }
  if (urls.length > 1) {
    probed = { urls };
    pv.className = "preview";
    pv.innerHTML = `<div class="ph" style="display:grid;place-items:center;font:700 34px var(--serif)">${urls.length}</div>
      <div><b>${urls.length} links ready</b><small>They download one after another</small></div>
      <ol class="list">${urls.map(u => `<li>${esc(u)}</li>`).join("")}</ol>`;
    pv.hidden = false; setGo(); return;
  }
  pv.className = "preview loading";
  pv.innerHTML = `<div class="ph"></div><div><div class="line" style="width:80%"></div><div class="line" style="width:50%"></div><small>Reading the link…</small></div>`;
  pv.hidden = false; setGo(true);
  try {
    const d = await api("/api/probe", { method: "POST", body: { url: urls[0] } });
    if (seq !== probeSeq) return;
    if (d.playlist) {
      probed = { urls: d.urls, playlist: d };
      pv.className = "preview";
      pv.innerHTML = `<div class="ph" style="display:grid;place-items:center;font:700 34px var(--serif)">${d.count}</div>
        <div><b>${esc(d.title || "Playlist")}</b><small>Playlist · ${d.count} videos${d.site ? " · " + esc(d.site) : ""}</small></div>`;
    } else {
      probed = { urls: [d.url || urls[0]], info: d };
      pv.className = "preview";
      const bits = [d.uploader, fmtDur(d.duration), d.site, d.views ? fmtNum(d.views) + " views" : ""].filter(Boolean);
      pv.innerHTML = `${d.thumbnail ? `<img src="${esc(d.thumbnail)}" alt="" referrerpolicy="no-referrer" onerror="this.replaceWith(Object.assign(document.createElement('div'),{className:'ph'}))">` : `<div class="ph"></div>`}
        <div><b>${esc(d.title)}</b><small>${bits.map(esc).join(" · ")}</small></div>`;
      fillQualities(d);
      if (!d.has_video && checkedMode() === "video") applyMode("audio");
    }
  } catch (err) {
    if (seq !== probeSeq) return;
    pv.hidden = true;
    showError(err.message, err.kind);
  }
  setGo();
}

function fillQualities(d) {
  const sel = $("#quality"), keep = sel.value;
  const hs = d.heights?.length ? d.heights : [2160, 1080, 720, 480, 360];
  const label = h => h >= 2160 ? "4K" : h >= 1440 ? `${h}p (2K)` : h >= 1080 ? `${h}p Full HD` : h >= 720 ? `${h}p HD` : `${h}p`;
  sel.innerHTML = `<option value="best">Best available${d.heights?.length ? ` (${label(d.heights[0])})` : ""}</option>` +
    hs.map(h => `<option value="${h}">${label(h)}</option>`).join("");
  sel.value = [...sel.options].some(o => o.value === keep) ? keep : "best";
}

const checkedMode = () => $("input[name=mode]:checked").value;
function applyMode(m) { $(`input[name=mode][value=${m}]`).checked = true; syncOptions(); }
function syncOptions() {
  const m = checkedMode();
  $$(".opts [data-for]").forEach(el => el.hidden = !el.dataset.for.split(" ").includes(m));
  setGo();
}
$$("input[name=mode]").forEach(r => r.addEventListener("change", syncOptions));

function setGo(loading) {
  const b = $("#go"), t = $("#go-text");
  const n = probed?.urls?.length || 0;
  const m = checkedMode();
  if (loading) { b.disabled = true; t.textContent = "Reading the link…"; return; }
  if (!n) {
    b.disabled = true;
    t.textContent = !urlsIn(links.value).length ? "Paste a link to start" : $("#grab-error .fix") && !$("#grab-error").hidden ? "Pick a login below" : "Fix the link to start";
    return;
  }
  b.disabled = false;
  t.textContent = n > 1 ? `Get all ${n} as ${m}` : m === "audio" ? "Download the audio" : "Download the video";
}

function showError(msg, kind) {
  const e = $("#grab-error");
  e.innerHTML = esc(msg) + loginHelp(kind);
  e.hidden = false;
}

/* ---------- when a site asks for a login ---------- */
// YouTube sometimes asks a whole internet connection to prove it isn't a robot.
// The way past it is the login cookies of a browser on this computer: one click here, no Desk visit.
const BROWSER_NAMES = { chrome: "Chrome", firefox: "Firefox", safari: "Safari", edge: "Edge", brave: "Brave", opera: "Opera", chromium: "Chromium" };
let browsers = { browsers: [], current: "", platform: "" };
api("/api/browsers").then(b => browsers = b).catch(() => {});

function loginHelp(kind, retry = "probe") {
  if (!["youtube_bot", "login", "cookie_read"].includes(kind)) return "";
  const list = browsers.browsers.filter(b => b !== browsers.current || kind !== "cookie_read");
  if (!list.length) return `<div class="fix"><small>Install Firefox or Chrome, log in to the site there, then try again.</small></div>`;
  const hint = browsers.platform === "mac"
    ? "Your Mac may ask to let ReelKit use the browser's saved data: click <b>Always Allow</b>. Safari also needs Full Disk Access for Terminal."
    : browsers.platform === "windows" ? "Close the browser first if it's Chrome, Edge or Brave. Firefox works while open." : "";
  return `<div class="fix"><span>Use the login from:</span>
    ${list.map(b => `<button type="button" class="ghost small" data-login="${b}" data-retry="${esc(retry)}">${BROWSER_NAMES[b] || b}</button>`).join("")}
    <small>Be logged in to the site in that browser (for YouTube, any Google account). ReelKit reads it on this computer only and sends it nowhere else. ${hint}</small></div>`;
}

document.addEventListener("click", async e => {
  const b = e.target.closest("[data-login]");
  if (!b) return;
  b.disabled = true;
  await api("/api/settings", { method: "POST", body: { cookies_browser: b.dataset.login } });
  browsers.current = b.dataset.login;
  toast(`Using your ${BROWSER_NAMES[b.dataset.login] || b.dataset.login} login. Trying again…`);
  const retry = b.dataset.retry;
  if (retry === "probe") readLinks();
  else {
    const j = jobsById[retry];
    if (j) { await api("/api/jobs", { method: "POST", body: { urls: [j.url], ...j.options } }); pollJobs(true); }
  }
  loadDesk(false);
});

$("#go").onclick = start;
async function start() {
  if (!probed?.urls?.length) return;
  const body = {
    urls: probed.urls, mode: checkedMode(), quality: $("#quality").value, audio_format: $("#audio_format").value,
  };
  $("#go").disabled = true;
  try {
    const { ids } = await api("/api/jobs", { method: "POST", body });
    toast(ids.length > 1 ? `${ids.length} downloads added to the press` : "On the press. You can paste the next link.");
    links.value = ""; grow(); probed = null; $("#preview").hidden = true; setGo();
    pollJobs(true);
    if (innerWidth <= 900) $(".pressroom").scrollIntoView({ behavior: "smooth" });
  } catch (err) { showError(err.message); setGo(); }
}

/* ---------- the press (job queue) ---------- */
let jobTimer, jobsSeen = false, knownDone = new Set();
async function pollJobs(soon) {
  clearTimeout(jobTimer);
  let list = [];
  try { list = await api("/api/jobs"); } catch { jobTimer = setTimeout(pollJobs, 4000); return; }
  if (!jobsSeen) { list.forEach(j => j.status === "done" && knownDone.add(j.id)); jobsSeen = true; }  // no toasts for old news
  renderJobs(list);
  const active = list.some(j => !["done", "error", "cancelled"].includes(j.status));
  jobTimer = setTimeout(pollJobs, active || soon ? 900 : 5000);
}

let jobsById = {};
function renderJobs(list) {
  jobsById = Object.fromEntries(list.map(j => [j.id, j]));
  $("#jobs-empty").hidden = list.length > 0;
  $("#clear-jobs").hidden = !list.some(j => ["done", "error", "cancelled"].includes(j.status));
  $("#jobs").innerHTML = list.map(j => {
    const finished = ["done", "error", "cancelled"].includes(j.status);
    const thumb = j.item ? `<img class="thumb" src="${media(j.item, "thumbnail.jpg")}" alt="" onerror="this.outerHTML='<div class=thumb>${j.options.mode === "audio" ? "♪" : "▶"}</div>'">`
      : `<div class="thumb">${j.options.mode === "audio" ? "♪" : "▶"}</div>`;
    const pct = j.percent != null ? Math.round(j.percent) + "%" : "";
    return `<li class="job ${j.status}">${thumb}
      <div style="min-width:0"><b title="${esc(j.title || j.url)}">${esc(j.title || j.url.replace(/^https?:\/\/(www\.)?/, ""))}</b>
        <div class="st"><em>${esc(j.label)}</em>${pct && !finished ? " · " + pct : ""}${j.detail ? " · " + esc(j.detail) : ""}</div>
        ${finished ? "" : `<div class="bar ${j.percent == null ? "indet" : ""}"><i style="width:${j.percent ?? 0}%"></i></div>`}
        ${j.error ? `<div class="err">${esc(j.error)}${loginHelp(j.kind, j.id)}</div>` : ""}</div>
      ${j.status === "done" && j.item ? `<button type="button" class="ghost small open" data-open="${esc(j.item)}">Open</button>`
        : finished ? "" : `<button type="button" class="x" data-cancel="${j.id}" title="Cancel">✕</button>`}
    </li>`;
  }).join("");
  for (const j of list) {
    if (j.status === "done" && !knownDone.has(j.id)) {
      knownDone.add(j.id);
      refreshCount();
      if (j.item) toast(`Saved: ${j.title || "your video"}`, { label: "Open", run: () => openItem(j.item) });
    }
  }
}
$("#jobs").addEventListener("click", async e => {
  const c = e.target.closest("[data-cancel]"), o = e.target.closest("[data-open]");
  if (c) { await api(`/api/jobs/${c.dataset.cancel}/cancel`, { method: "POST" }); pollJobs(true); }
  if (o) openItem(o.dataset.open);
});
$("#clear-jobs").onclick = async () => { await api("/api/jobs/clear", { method: "POST" }); pollJobs(); };

/* ---------- library ---------- */
let libItems = [];
async function refreshCount() {
  try {
    const d = await api("/api/library");
    libItems = d.items;
    $("#lib-count").textContent = d.items.length || "";
    $("#lib-folder").textContent = d.folder;
    if (!$("#library").hidden) renderLibrary();
  } catch { /* offline for a moment */ }
}
async function loadLibrary() { await refreshCount(); renderLibrary(); }

function renderLibrary() {
  const q = $("#lib-search").value.trim().toLowerCase();
  const items = libItems.filter(i => !q || [i.title, i.uploader, i.site].join(" ").toLowerCase().includes(q));
  $("#lib-empty").hidden = libItems.length > 0;
  $("#lib-grid").innerHTML = items.map(i => {
    const f = i.files, badges = [];
    if (f.video) badges.push(f.video.split(".").pop().toUpperCase());
    if (f.audio) badges.push(f.audio.split(".").pop().toUpperCase());
    return `<button type="button" class="clip" data-item="${esc(i.name)}">
      <div class="pic">${f.thumbnail ? `<img src="${media(i.name, f.thumbnail)}" alt="" loading="lazy">` : `<div class="noimg">${f.audio && !f.video ? "♪" : "▶"}</div>`}
        ${i.duration ? `<span class="dur">${fmtDur(i.duration)}</span>` : ""}</div>
      <small>${esc([i.site, i.uploader].filter(Boolean).join(" · "))}</small>
      <b>${esc(i.title)}</b>
      <div class="badges">${badges.map((b, n) => `<span class="badge ${n === 0 ? "hot" : ""}">${b}</span>`).join("")}</div>
    </button>`;
  }).join("") || (libItems.length ? `<p class="muted">Nothing matches “${esc(q)}”.</p>` : "");
}
$("#lib-search").addEventListener("input", renderLibrary);
$("#lib-grid").addEventListener("click", e => { const c = e.target.closest("[data-item]"); if (c) openItem(c.dataset.item); });
$("#lib-folder").onclick = () => api("/api/open-library", { method: "POST" });

/* ---------- one item ---------- */
const dlg = $("#item");
dlg.addEventListener("click", e => { if (e.target === dlg) dlg.close(); });
dlg.addEventListener("close", () => { $$("video,audio", dlg).forEach(m => m.pause()); });

async function openItem(name) {
  let d;
  try { d = await api(`/api/library/${enc(name)}`); } catch (err) { toast(err.message); return; }
  const f = d.files, info = d.info || {};
  const mediaHtml = f.video ? `<video controls preload="metadata" playsinline ${f.thumbnail ? `poster="${media(name, f.thumbnail)}"` : ""} src="${media(name, f.video)}"></video>`
    : f.audio ? `<div class="audio-wrap">${f.thumbnail ? `<img src="${media(name, f.thumbnail)}" alt="">` : ""}<audio controls preload="metadata" src="${media(name, f.audio)}"></audio></div>`
    : f.thumbnail ? `<img src="${media(name, f.thumbnail)}" alt="">` : "";
  const meta = [info.site, info.uploader, fmtDur(info.duration), info.upload_date ? info.upload_date.replace(/(\d{4})(\d\d)(\d\d)/, "$3.$2.$1") : ""].filter(Boolean);
  const stats = [[info.views, "views"], [info.likes, "likes"], [info.comments, "comments"]].filter(([v]) => v != null);
  const label = x => {
    const ext = x.split(".").pop().toUpperCase();
    return x === f.video ? `Video ${ext}` : x === f.audio ? `Audio ${ext}` : x === "thumbnail.jpg" ? "Cover image" : ext;
  };
  const files = f.all.map(x => `<a class="ghost small" href="${media(name, x.name, true)}" download title="${esc(x.name)}">↓ ${esc(label(x.name))} <small style="opacity:.6">${fmtSize(x.size)}</small></a>`).join("");

  $("#item-body").innerHTML = `
    <button type="button" class="close" aria-label="Close" onclick="this.closest('dialog').close()">✕</button>
    <div class="item-media">${mediaHtml}</div>
    <div class="item-side">
      <p class="kicker">From the archive</p>
      <h2>${esc(d.title)}</h2>
      <div class="meta">${meta.map(esc).join(" · ")}</div>
      ${stats.length ? `<div class="stats">${stats.map(([v, l]) => `<div class="stat"><b>${esc(fmtNum(v))}</b><span>${esc(l)}</span></div>`).join("")}</div>` : ""}
      <div class="actions">${files}</div>
      <div class="actions">
        <button type="button" class="ghost small" data-reveal>Show in folder</button>
        ${info.url ? `<a class="ghost small" href="${esc(info.url)}" target="_blank" rel="noopener noreferrer">Original ↗</a>` : ""}
        <button type="button" class="danger small" data-delete>Move to trash</button>
      </div>
      ${info.music ? `<p><b>Music:</b> ${esc(info.music)}</p>` : ""}
      ${info.description ? `<div class="tabs"><button type="button" class="on">About</button></div><p class="desc">${esc(info.description)}</p>` : ""}
    </div>`;

  const body = $("#item-body");
  $("[data-reveal]", body).onclick = () => api(`/api/library/${enc(name)}/reveal`, { method: "POST" });
  $("[data-delete]", body).onclick = async () => {
    if (!confirm(`Move “${d.title}” to the trash?\n\nYou can still get it back from the trash.`)) return;
    try { await api(`/api/library/${enc(name)}`, { method: "DELETE" }); dlg.close(); toast("Moved to the trash."); loadLibrary(); }
    catch (err) { toast(err.message); }
  };
  dlg.showModal();
}

/* ---------- desk ---------- */
let sys = null;
async function loadDesk(online) {
  try { sys = await api("/api/system"); } catch { return; }
  const s = sys.settings;
  $("#yt-installed").textContent = sys.ytdlp_version || "missing";
  $("#app-installed").textContent = sys.app_version;
  $("#foot-version").textContent = `ReelKit ${sys.app_version} · yt-dlp ${sys.ytdlp_version}`;
  $("#edition").textContent = `Vol. 1 · Edition ${sys.app_version}`;
  $("#ffmpeg").textContent = sys.ffmpeg ? `Ready (${sys.ffmpeg})` : "Missing: restart ReelKit";
  $("#deno").textContent = sys.deno ? "Ready" : "Missing: some YouTube videos may fail";
  $("#dev-note").hidden = !sys.dev_copy;
  $("#library-path").value = sys.library;
  $("#cookies").value = s.cookies_browser || "";
  if (online) checkUpdates();
}
async function checkUpdates() {
  const eng = $("#engine"), txt = $("#engine-text");
  $("#yt-latest").textContent = $("#app-latest").textContent = "checking…";
  try {
    const u = await api("/api/system/check");
    $("#yt-latest").textContent = u.ytdlp_latest || "couldn't check";
    $("#app-latest").textContent = u.app_latest || "couldn't check";
    $("#yt-update").hidden = !u.ytdlp_update;
    $("#app-update").hidden = !u.app_update || u.dev_copy;
    eng.className = "engine " + (u.ytdlp_update ? "warn" : u.ytdlp_latest ? "ok" : "");
    txt.textContent = u.ytdlp_update ? `Engine update ready · ${u.ytdlp_latest}` : u.ytdlp_latest ? `Engine ${u.ytdlp_version} · up to date` : `Engine ${u.ytdlp_version} · offline`;
    if (u.app_update && !u.dev_copy) toast(`ReelKit ${u.app_latest} is out.`, { label: "Update", run: () => updateThing("app") });
  } catch {
    txt.textContent = "Engine · couldn't check";
  }
}
async function updateThing(what) {
  const btn = what === "app" ? $("#app-update") : $("#yt-update");
  btn.disabled = true; btn.textContent = "Updating…";
  try {
    await api(`/api/system/update-${what === "app" ? "app" : "ytdlp"}`, { method: "POST" });
    restarting();
  } catch (err) { toast(err.message); btn.disabled = false; btn.textContent = "Try again"; }
}
function restarting() {
  $("#curtain").hidden = false;
  const tick = async () => {
    try { await api("/api/ping"); location.reload(); } catch { setTimeout(tick, 1200); }
  };
  setTimeout(tick, 2500);
}
$("#check-updates").onclick = () => checkUpdates();
$("#yt-update").onclick = () => updateThing("ytdlp");
$("#app-update").onclick = () => updateThing("app");
$("#cookies").onchange = e => saveSetting({ cookies_browser: e.target.value }, e.target.value ? `Using the login from ${e.target.selectedOptions[0].text}.` : "Logins turned off.");
$("#library-save").onclick = () => saveSetting({ library: $("#library-path").value }, "Library folder saved.").then(refreshCount);
$("#library-open").onclick = () => api("/api/open-library", { method: "POST" });
$("#quit").onclick = async () => {
  if (!confirm("Quit ReelKit? Downloads in progress will stop.")) return;
  try { await api("/api/quit", { method: "POST" }); } catch { /* it is already gone */ }
  document.body.innerHTML = `<div class="curtain"><div><p class="big">ReelKit is closed.</p><p>Start it again any time from the ReelKit folder.</p></div></div>`;
};
async function saveSetting(change, msg) {
  try { await api("/api/settings", { method: "POST", body: change }); toast(msg); loadDesk(false); }
  catch (err) { toast(err.message); }
}

/* ---------- start ---------- */
$("#dateline").textContent = new Date().toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long", year: "numeric" });
syncOptions();
addEventListener("hashchange", () => { const h = location.hash.slice(1); if (["front", "library", "desk"].includes(h)) go(h); });
go(["front", "library", "desk"].includes(location.hash.slice(1)) ? location.hash.slice(1) : "front");
loadDesk(true);
refreshCount();
pollJobs();
links.focus({ preventScroll: true });
