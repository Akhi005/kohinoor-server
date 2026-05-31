// Kohinoor frontend — vanilla JS, no build step.
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const state = { token: localStorage.getItem("kohinoor_token") || "", profile: null, history: [] };

function authHeaders() {
  const h = { "Content-Type": "application/json" };
  if (state.token) h["X-Auth-Token"] = state.token;
  return h;
}
async function api(path, body) {
  const opt = body
    ? { method: "POST", headers: authHeaders(), body: JSON.stringify(body) }
    : { headers: authHeaders() };
  const r = await fetch(path, opt);
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.error || `HTTP ${r.status}`);
  return data;
}
function esc(s) { return s.replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c])); }
function mdLite(s) { // **bold** + newlines + links
  return esc(s)
    .replace(/\*\*(.+?)\*\*/g, "<b>$1</b>")
    .replace(/_(.+?)_/g, "<i>$1</i>")
    .replace(/(https?:\/\/[^\s]+)/g, '<a href="$1" target="_blank">$1</a>');
}

/* ---------- Views ---------- */
function showView(name) {
  $$(".view").forEach(v => v.classList.remove("active"));
  $("#view-" + name).classList.add("active");
  $$(".nav-btn").forEach(b => b.classList.toggle("active", b.dataset.view === name));
  if (name === "about") renderAbout();
  if (name === "files") fsOpen("");
  if (name === "tasks") loadTasks();
  if (name === "profile") loadProfileEditor();
}
$$(".nav-btn").forEach(b => b.onclick = () => showView(b.dataset.view));

/* ---------- Status / boot ---------- */
async function boot() {
  const s = await api("/api/status");
  $("#botName").textContent = s.bot_name;
  $("#provDot").className = "dot " + (s.provider === "offline" ? "offline" : "live");
  $("#provLabel").textContent = s.provider === "offline"
    ? "offline mode (profile answers)"
    : `connected · ${s.provider}`;
  setOwner(s.owner);
  state.profile = await api("/api/profile");
  fillOwnerCard();
  renderSuggestions();
}
function setOwner(isOwner) {
  $$(".owner-only").forEach(e => e.classList.toggle("hidden", !isOwner));
  $("#ownerBtn").textContent = isOwner ? "🔓 Owner unlocked" : "🔒 Owner mode";
}
function fillOwnerCard() {
  const p = state.profile;
  $("#ownerName").textContent = p.name || "—";
  $("#ownerTagline").textContent = p.tagline || "";
  $("#aboutName").textContent = (p.name || "").split(" ")[0];
  if (p.avatar_emoji) { $("#ownerAvatar").textContent = p.avatar_emoji; $("#brandOrb").textContent = p.avatar_emoji; }
}

/* ---------- Chat ---------- */
const scroll = $("#chatScroll");
function addMsg(role, text) {
  const el = document.createElement("div");
  el.className = "msg " + role;
  el.innerHTML = role === "bot" ? mdLite(text) : esc(text);
  scroll.appendChild(el);
  scroll.scrollTop = scroll.scrollHeight;
  return el;
}
function typing() {
  const el = document.createElement("div");
  el.className = "msg bot typing";
  el.innerHTML = "<span></span><span></span><span></span>";
  scroll.appendChild(el);
  scroll.scrollTop = scroll.scrollHeight;
  return el;
}
function renderSuggestions() {
  const first = (state.profile?.name || "").split(" ")[0] || "you";
  const ideas = [`Who is ${first}?`, "What are your skills?", "Show me your projects", "How can I contact you?", "Give me a coding tip"];
  $("#suggestions").innerHTML = ideas.map(t => `<button class="chip">${esc(t)}</button>`).join("");
  $$("#suggestions .chip").forEach(c => c.onclick = () => { $("#input").value = c.textContent; send(); });
}
async function send() {
  const input = $("#input");
  const msg = input.value.trim();
  if (!msg) return;
  $("#suggestions")?.remove();
  input.value = ""; input.style.height = "auto";
  addMsg("user", msg);
  state.history.push({ role: "user", content: msg });
  const t = typing();
  $("#sendBtn").disabled = true;
  try {
    const r = await api("/api/chat", { message: msg, history: state.history.slice(0, -1) });
    t.remove();
    addMsg("bot", r.reply);
    state.history.push({ role: "assistant", content: r.reply });
  } catch (e) {
    t.remove(); addMsg("bot", "⚠️ " + e.message);
  } finally { $("#sendBtn").disabled = false; input.focus(); }
}
$("#composer").onsubmit = e => { e.preventDefault(); send(); };
$("#input").addEventListener("input", e => {
  e.target.style.height = "auto"; e.target.style.height = Math.min(e.target.scrollHeight, 140) + "px";
});
$("#input").addEventListener("keydown", e => {
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); }
});

/* ---------- About ---------- */
function renderAbout() {
  const p = state.profile; if (!p) return;
  const links = Object.entries(p.links || {}).filter(([, v]) => v)
    .map(([k, v]) => `<a href="${esc(v)}" target="_blank">${esc(k)}</a>`).join(" · ") || "<span class='muted'>none added</span>";
  const projects = (p.projects || []).map(pr =>
    `<div class="proj"><strong>${esc(pr.name)}</strong> <small>${esc(pr.description || "")}</small>` +
    (pr.link ? ` <a href="${esc(pr.link)}" target="_blank">↗</a>` : "") + `</div>`).join("");
  $("#aboutGrid").innerHTML = `
    <div class="card" style="grid-column:1/-1"><h3>Bio</h3><p>${mdLite(p.bio || "")}</p></div>
    <div class="card"><h3>Skills</h3><div class="tags">${(p.skills || []).map(s => `<span class="tag">${esc(s)}</span>`).join("")}</div></div>
    <div class="card"><h3>Contact</h3><p>📧 <a href="mailto:${esc(p.email || "")}">${esc(p.email || "")}</a><br>📍 ${esc(p.location || "")}</p><p style="margin-top:8px">${links}</p></div>
    <div class="card"><h3>Open to</h3><p>${esc(p.open_to || "")}</p></div>
    <div class="card" style="grid-column:1/-1"><h3>Projects</h3>${projects || "<p class='muted'>none</p>"}</div>
    <div class="card" style="grid-column:1/-1"><h3>Fun fact</h3><p>${esc(p.fun_fact || "")}</p></div>`;
}

/* ---------- Owner login ---------- */
$("#ownerBtn").onclick = async () => {
  if (state.token) { // logout
    state.token = ""; localStorage.removeItem("kohinoor_token"); setOwner(false); showView("chat"); return;
  }
  const s = await api("/api/status");
  $("#loginHint").textContent = s.pin_set ? "Enter your PIN to unlock device tools." : "No PIN set yet — run `python3 set_pin.py` in the project folder.";
  $("#loginModal").classList.remove("hidden"); $("#pinInput").focus();
};
$("#loginCancel").onclick = () => $("#loginModal").classList.add("hidden");
$("#loginSubmit").onclick = doLogin;
$("#pinInput").addEventListener("keydown", e => { if (e.key === "Enter") doLogin(); });
async function doLogin() {
  try {
    const r = await api("/api/login", { pin: $("#pinInput").value });
    state.token = r.token; localStorage.setItem("kohinoor_token", r.token);
    $("#loginModal").classList.add("hidden"); $("#pinInput").value = ""; $("#loginErr").textContent = "";
    setOwner(true);
  } catch (e) { $("#loginErr").textContent = e.message; }
}

/* ---------- Files ---------- */
async function fsOpen(path) {
  try {
    const r = await api("/api/fs/list", { path });
    $("#fsPath").value = path;
    $("#fsList").innerHTML = r.items.map(it =>
      `<li data-name="${esc(it.name)}" data-type="${it.type}">${it.type === "dir" ? "📁" : "📄"} ${esc(it.name)}<small>${it.size != null ? fmtSize(it.size) : ""}</small></li>`
    ).join("") || "<li class='muted'>empty folder</li>";
    $$("#fsList li").forEach(li => li.onclick = () => {
      const name = li.dataset.name, np = path ? path + "/" + name : name;
      if (li.dataset.type === "dir") fsOpen(np); else fsView(np);
    });
  } catch (e) { $("#fsList").innerHTML = `<li class="muted">${e.message}</li>`; }
}
function fmtSize(b) { return b < 1024 ? b + "B" : b < 1048576 ? (b / 1024).toFixed(0) + "K" : (b / 1048576).toFixed(1) + "M"; }
async function fsView(path) {
  try {
    const r = await api("/api/fs/read", { path });
    $("#fsViewer").innerHTML = `
      <div class="row" style="margin:0"><strong style="flex:1">${esc(path)}</strong>
        <button class="btn small" id="fsSave">💾 Save</button>
        <button class="btn small danger" id="fsDel">🗑 Delete</button></div>
      <textarea id="fsContent"></textarea>`;
    $("#fsContent").value = r.content;
    $("#fsSave").onclick = async () => { await api("/api/fs/write", { path, content: $("#fsContent").value }); flash("#fsSave", "✓ Saved"); };
    $("#fsDel").onclick = async () => { if (confirm("Delete " + path + "?")) { await api("/api/fs/delete", { path }); fsOpen($("#fsPath").value); $("#fsViewer").innerHTML = "<div class='muted'>Deleted.</div>"; } };
  } catch (e) { $("#fsViewer").innerHTML = `<div class="err">${e.message}</div>`; }
}
$("#fsGo").onclick = () => fsOpen($("#fsPath").value.trim());

/* ---------- Tasks ---------- */
async function loadTasks() {
  const { tasks } = await api("/api/tasks");
  $("#taskList").innerHTML = tasks.map(t => `
    <li><div class="t-meta"><strong>${esc(t.description)}</strong>
      <code>${t.commands.map(esc).join(" ; ")}</code>
      <small class="muted"> · ${t.schedule_type}${t.last_status ? " · last: " + t.last_status : ""}</small></div>
      <div class="task-actions">
        <button class="btn small" data-run="${t.id}">▶ Run</button>
        <button class="btn small danger" data-del="${t.id}">✕</button></div></li>`).join("")
    || "<li class='muted'>No tasks yet.</li>";
  $$("[data-run]").forEach(b => b.onclick = async () => {
    b.textContent = "…"; try { const r = await api("/api/tasks/run", { id: +b.dataset.run }); alert(r.ok ? "✅ Done" : "⚠️ Finished with errors:\n" + r.results.map(x => x.cmd + " → " + (x.err || x.out)).join("\n")); } catch (e) { alert(e.message); } b.textContent = "▶ Run";
  });
  $$("[data-del]").forEach(b => b.onclick = async () => { await api("/api/tasks/delete", { id: +b.dataset.del }); loadTasks(); });
}
$("#taskForm").onsubmit = async e => {
  e.preventDefault();
  const cmds = $("#taskCmds").value.split(";").map(s => s.trim()).filter(Boolean);
  await api("/api/tasks/add", { description: $("#taskDesc").value, commands: cmds, schedule_type: "once" });
  $("#taskDesc").value = ""; $("#taskCmds").value = ""; loadTasks();
};

/* ---------- Profile editor ---------- */
async function loadProfileEditor() {
  const p = await api("/api/profile");
  $("#profileJson").value = JSON.stringify(p, null, 2);
  $("#profileMsg").textContent = "";
}
$("#saveProfile").onclick = async () => {
  try {
    const obj = JSON.parse($("#profileJson").value);
    await api("/api/profile", obj);
    state.profile = obj; fillOwnerCard(); renderSuggestions();
    $("#profileMsg").textContent = "✓ Saved — the bot now knows the new details.";
  } catch (e) { $("#profileMsg").textContent = "⚠️ " + (e.message.includes("JSON") ? "Invalid JSON: " + e.message : e.message); }
};

function flash(sel, txt) { const el = $(sel), o = el.textContent; el.textContent = txt; setTimeout(() => el.textContent = o, 1500); }

boot().catch(e => { document.body.innerHTML = `<div style="padding:40px;color:#fff;font-family:sans-serif">Failed to start: ${e.message}</div>`; });
