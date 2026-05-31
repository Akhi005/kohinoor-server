/* ============================================================
   Kohinoor — embeddable AI chat widget (single file, no deps)
   Drop on ANY website (even static GitHub Pages):

     <script>
       window.KohinoorWidget = {
         profile: { name:"...", ... },   // your details (required for client mode)
         backend: "",                    // optional: "https://host/api/chat" for full LLM
         accent:  "#6d8bff",             // optional brand color
         position:"right"                // "right" | "left"
       };
     </script>
     <script src="kohinoor-widget.js"></script>

   With no `backend`, it answers about you in the browser (rule-based).
   With a `backend` pointing at your hosted Kohinoor server, it uses the real LLM.
   ============================================================ */
(function () {
  const C = window.KohinoorWidget || {};
  const P = C.profile || {};
  const NAME = P.name || "Me";
  const FIRST = NAME.split(" ")[0];
  const ACCENT = C.accent || "#6d8bff";
  const ACCENT2 = C.accent2 || "#22d3ee";
  const SIDE = C.position === "left" ? "left" : "right";
  const BACKEND = C.backend || "";
  const history = [];

  /* ---------- styles ---------- */
  const css = `
  .kw-launch{position:fixed;bottom:22px;${SIDE}:22px;z-index:99998;width:60px;height:60px;border:0;border-radius:50%;
    cursor:pointer;color:#fff;font-size:26px;display:grid;place-items:center;
    background:linear-gradient(135deg,${ACCENT},${ACCENT2});box-shadow:0 10px 30px rgba(0,0,0,.35);
    transition:transform .2s, box-shadow .2s}
  .kw-launch:hover{transform:scale(1.08)}
  .kw-launch.kw-hide{transform:scale(0);opacity:0;pointer-events:none}
  .kw-panel{position:fixed;bottom:22px;${SIDE}:22px;z-index:99999;width:360px;max-width:calc(100vw - 32px);
    height:520px;max-height:calc(100vh - 44px);display:flex;flex-direction:column;overflow:hidden;
    border-radius:18px;background:#10131f;color:#e9ecf5;font-family:system-ui,-apple-system,'Segoe UI',sans-serif;
    box-shadow:0 24px 60px rgba(0,0,0,.5);border:1px solid rgba(255,255,255,.08);
    transform:translateY(20px) scale(.96);opacity:0;pointer-events:none;transition:.22s ease}
  .kw-panel.kw-open{transform:none;opacity:1;pointer-events:auto}
  .kw-head{display:flex;align-items:center;gap:10px;padding:14px 16px;
    background:linear-gradient(135deg,${ACCENT},${ACCENT2});color:#fff}
  .kw-ava{width:34px;height:34px;border-radius:10px;display:grid;place-items:center;font-size:18px;
    background:rgba(255,255,255,.18)}
  .kw-head b{font-size:15px;display:block;line-height:1.2}
  .kw-dot{width:8px;height:8px;border-radius:50%;background:#34d399;display:inline-block;margin-left:6px;
    box-shadow:0 0 8px #34d399}
  .kw-x{margin-left:auto;background:rgba(255,255,255,.18);border:0;color:#fff;width:28px;height:28px;
    border-radius:8px;cursor:pointer;font-size:16px}
  .kw-x:hover{background:rgba(255,255,255,.3)}
  .kw-body{flex:1;overflow-y:auto;padding:16px;display:flex;flex-direction:column;gap:10px;
    background:radial-gradient(120% 60% at 50% 0,rgba(109,139,255,.10),transparent 60%),#0c0f19}
  .kw-msg{max-width:82%;padding:10px 13px;border-radius:14px;font-size:14px;line-height:1.5;white-space:pre-wrap;word-wrap:break-word;animation:kwpop .2s ease}
  @keyframes kwpop{from{opacity:0;transform:translateY(5px)}to{opacity:1;transform:none}}
  .kw-msg.kw-bot{align-self:flex-start;background:#1b2030;border:1px solid rgba(255,255,255,.07);border-bottom-left-radius:5px}
  .kw-msg.kw-user{align-self:flex-end;background:linear-gradient(135deg,${ACCENT},#8aa0ff);color:#fff;border-bottom-right-radius:5px}
  .kw-msg.kw-bot a{color:${ACCENT2}}
  .kw-chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:2px}
  .kw-chip{background:#1b2030;border:1px solid rgba(255,255,255,.1);color:#cdd3e6;padding:7px 11px;border-radius:16px;
    font-size:12.5px;cursor:pointer;transition:.15s}
  .kw-chip:hover{border-color:${ACCENT}}
  .kw-type{display:flex;gap:4px;padding:12px}.kw-type span{width:7px;height:7px;border-radius:50%;background:#8890a8;animation:kwbl 1.2s infinite}
  .kw-type span:nth-child(2){animation-delay:.2s}.kw-type span:nth-child(3){animation-delay:.4s}
  @keyframes kwbl{0%,60%,100%{opacity:.25}30%{opacity:1}}
  .kw-foot{display:flex;gap:8px;padding:10px;border-top:1px solid rgba(255,255,255,.07);background:#10131f}
  .kw-foot input{flex:1;background:#1b2030;border:1px solid rgba(255,255,255,.1);color:#e9ecf5;border-radius:11px;
    padding:10px 13px;font-size:14px;outline:none;font-family:inherit}
  .kw-foot input:focus{border-color:${ACCENT}}
  .kw-send{width:40px;border:0;border-radius:11px;cursor:pointer;color:#fff;font-size:16px;
    background:linear-gradient(135deg,${ACCENT},${ACCENT2})}
  .kw-send:hover{filter:brightness(1.1)}
  .kw-credit{text-align:center;font-size:10px;color:#5b6480;padding:4px 0 8px}
  @media(max-width:480px){.kw-panel{width:calc(100vw - 24px);height:calc(100vh - 90px);bottom:12px}}
  `;
  const style = document.createElement("style");
  style.textContent = css;
  document.head.appendChild(style);

  /* ---------- DOM ---------- */
  const launch = el("button", "kw-launch", "💬");
  launch.title = `Chat with ${FIRST}'s AI`;
  const panel = el("div", "kw-panel");
  panel.innerHTML = `
    <div class="kw-head">
      <div class="kw-ava">${P.avatar_emoji || "🪄"}</div>
      <div><b>${esc(FIRST)}'s AI Assistant<span class="kw-dot"></span></b></div>
      <button class="kw-x" aria-label="Close">✕</button>
    </div>
    <div class="kw-body" id="kw-body"></div>
    <form class="kw-foot" id="kw-form">
      <input id="kw-input" placeholder="Ask about ${esc(FIRST)}…" autocomplete="off"/>
      <button class="kw-send" type="submit">➤</button>
    </form>
    <div class="kw-credit">⚡ powered by Kohinoor</div>`;
  document.body.appendChild(launch);
  document.body.appendChild(panel);

  const body = panel.querySelector("#kw-body");
  const input = panel.querySelector("#kw-input");

  /* ---------- behavior ---------- */
  let greeted = false;
  function open() {
    panel.classList.add("kw-open"); launch.classList.add("kw-hide");
    if (!greeted) { greeted = true; greet(); }
    setTimeout(() => input.focus(), 250);
  }
  function close() { panel.classList.remove("kw-open"); launch.classList.remove("kw-hide"); }
  launch.onclick = open;
  panel.querySelector(".kw-x").onclick = close;

  function greet() {
    bot(`Hi! I'm ${FIRST}'s AI assistant. 👋 Ask me anything about ${FIRST} — or just chat!`);
    const ideas = [`Who is ${FIRST}?`, "Skills", "Projects", "Contact"];
    const wrap = el("div", "kw-chips");
    ideas.forEach(t => {
      const c = el("button", "kw-chip", t);
      c.onclick = () => { input.value = t === "Skills" ? "What are your skills?" : t === "Projects" ? "Show me your projects" : t === "Contact" ? "How can I contact you?" : t; submit(); wrap.remove(); };
      wrap.appendChild(c);
    });
    body.appendChild(wrap); scrollDown();
  }

  panel.querySelector("#kw-form").onsubmit = e => { e.preventDefault(); submit(); };
  async function submit() {
    const msg = input.value.trim(); if (!msg) return;
    input.value = ""; user(msg); history.push({ role: "user", content: msg });
    const t = typing();
    let reply;
    try {
      reply = BACKEND ? await askBackend(msg) : clientAnswer(msg);
    } catch (e) { reply = clientAnswer(msg); }
    t.remove(); bot(reply); history.push({ role: "assistant", content: reply });
  }
  async function askBackend(msg) {
    const r = await fetch(BACKEND, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: msg, history: history.slice(0, -1) })
    });
    const d = await r.json();
    return d.reply || clientAnswer(msg);
  }

  /* ---------- client-side answerer (mirrors the server's offline brain) ---------- */
  function clientAnswer(message) {
    const m = message.toLowerCase().trim();
    const has = (...w) => w.some(x => m.includes(x));
    const links = Object.entries(P.links || {}).filter(([, v]) => v);
    if (m.length < 25 && has("hi", "hello", "hey", "salam")) return `Hi there! 👋 I'm ${FIRST}'s AI. Ask about skills, projects, or how to get in touch!`;
    if (has("skill", "tech", "stack", "expert", "good at", "can do", "know")) return `${NAME} works with: ${(P.skills || []).join(", ")}.`;
    if (has("project", "built", "portfolio", "work on", "made", "build")) return `Here are ${FIRST}'s projects:\n` + (P.projects || []).map(p => `• ${p.name} — ${p.description || ""}`).join("\n");
    if (has("contact", "email", "reach", "hire", "available", "get in touch")) return `You can reach ${NAME} at ${P.email || ""}.\n${P.open_to || ""}` + (links.length ? "\n" + links.map(([k, v]) => `${k}: ${v}`).join("  ") : "");
    if (has("link", "github", "linkedin", "social")) return links.length ? "Links:\n" + links.map(([k, v]) => `• ${k}: ${v}`).join("\n") : "No links added yet.";
    if (has("fun", "hobby", "interest")) return `Fun fact: ${P.fun_fact || ""}\nInterests: ${(P.interests || []).join(", ")}.`;
    if (has("location", "where", "country", "from")) return `${NAME} is based in ${P.location || ""}.`;
    if (has("who is", "about", "tell me", "bio", "yourself", "experience")) return `${P.bio || ""}\n\nOpen to: ${P.open_to || ""}`;
    if (has("who are you", "your name", "what are you")) return `I'm ${FIRST}'s AI assistant — a digital twin that can tell you all about ${FIRST}.`;
    return `Great question! I'm best at telling you about ${FIRST} — try asking about their skills, projects, experience, or how to get in touch. 📧 ${P.email || ""}`;
  }

  /* ---------- helpers ---------- */
  function el(tag, cls, txt) { const e = document.createElement(tag); if (cls) e.className = cls; if (txt) e.textContent = txt; return e; }
  function esc(s) { return (s || "").replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c])); }
  function linkify(s) { return esc(s).replace(/(https?:\/\/[^\s]+)/g, '<a href="$1" target="_blank" rel="noopener">$1</a>'); }
  function bot(t) { const e = el("div", "kw-msg kw-bot"); e.innerHTML = linkify(t); body.appendChild(e); scrollDown(); }
  function user(t) { const e = el("div", "kw-msg kw-user"); e.textContent = t; body.appendChild(e); scrollDown(); }
  function typing() { const e = el("div", "kw-msg kw-bot kw-type"); e.innerHTML = "<span></span><span></span><span></span>"; body.appendChild(e); scrollDown(); return e; }
  function scrollDown() { body.scrollTop = body.scrollHeight; }
})();
