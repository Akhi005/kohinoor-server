# 🪄 Kohinoor — Your Personal AI Bot

A free, local-first AI assistant with a beautiful web UI. It **knows you** (answers
questions about you from your profile), lets **anyone you share it with** chat about
anything, and gives **you** — the owner — safe, limited control over files and tasks
on your machine behind a PIN.

Built with **zero dependencies** — pure Python 3 standard library. Runs as a local
"app" in your browser. Perfect for a portfolio.

## ✨ Features
- **Chat about anything** — general questions, coding help, advice.
- **"It knows me"** — answers about you from `data/profile.json` (bio, skills, projects, links).
- **Owner mode (PIN-locked)** — unlocks:
  - 📁 **Files** — browse / read / edit / delete, *only* inside folders you allow-list.
  - ⚙️ **Tasks** — save and run shell-command automations (morning startup, etc.).
  - ✏️ **Edit profile** — update what the bot tells people, live, from the UI.
- **Free, pluggable AI brain**:
  - `offline` — works instantly, answers about you (no install needed). ← default now
  - `ollama` — local free LLM for full conversation (auto-detected if running).
  - `groq` / `gemini` — free hosted APIs for when you deploy it publicly.

## 🚀 Quick start
```bash
cd ~/personal-bot
python3 set_pin.py     # set your owner PIN (one time)
./run.sh               # or: python3 app.py
```
Then open **http://127.0.0.1:8765**.

## 🧠 Make it smarter (optional, still free)
Install a local model so it can converse freely:
```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama pull llama3.2
```
Kohinoor auto-detects Ollama. Or set a free hosted key before launching:
```bash
export GROQ_API_KEY=...      # from console.groq.com (free tier)
# or
export GEMINI_API_KEY=...    # from aistudio.google.com (free tier)
```

## 🔒 Safety model
- File access is **hard-limited** to `tools.allowed_dirs` in `data/config.json`
  (defaults to `~/personal-bot/sandbox`). Anything outside is rejected — even via path tricks.
- Device tools require the **owner PIN** (stored only as a salted PBKDF2 hash).
- The public bot can **never** touch files or run commands.

## 🌐 Putting it on your portfolio
- **Easiest:** record a short demo / screenshots and link the repo.
- **Live (free) hosting:** deploy to a free host (e.g. Render free tier), set
  `GROQ_API_KEY` so visitors get real conversation, and **leave the PIN unset**
  on the public copy so owner tools stay locked. Keep file tools for your local copy only.

## 🌍 Embed the chat bubble on your portfolio (like a floating widget)
Drop the same bubble onto **any website — even a static GitHub Pages site with
no server**. Copy `embed/kohinoor-widget.js` into your site and add two blocks
before `</body>`:

```html
<script>
  window.KohinoorWidget = {
    accent: "#6d8bff",
    position: "right",            // or "left"
    backend: "",                  // "" = answers in-browser; or your hosted URL for full AI
    profile: {
      name: "Kohinoor Akther Akhi",
      email: "kohinooraktherakhi5539@gmail.com",
      bio: "…", skills: ["Python", "JavaScript"],
      projects: [{ name: "…", description: "…" }],
      links: { github: "…", linkedin: "…" }
    }
  };
</script>
<script src="kohinoor-widget.js"></script>
```

- **`backend: ""`** → fully client-side. Works on GitHub Pages instantly, answers
  about you from `profile`. No server, no cost, no keys.
- **`backend: "https://your-host/api/chat"`** → routes chat to a hosted copy of
  this server for full LLM conversation. (The server already sends CORS headers.)

Live demo: run the app and open **http://127.0.0.1:8765/embed/**. The
ready-to-copy snippet (with your details filled in) lives in `embed/demo.html`.

## 📁 Structure
```
personal-bot/
├── app.py            # stdlib HTTP server + router
├── set_pin.py        # set owner PIN
├── run.sh            # launcher (opens browser)
├── data/
│   ├── profile.json  # ← YOUR details live here (edit me!)
│   ├── config.json   # LLM provider, allowed folders, server port
│   └── tasks.db      # scheduled tasks (auto-created)
├── bot/              # persona, llm, auth, tools, storage
├── templates/index.html
└── static/style.css, app.js
```

> Edit **`data/profile.json`** (or the in-app *Edit profile* tab) to make the bot
> truly *you*. Don't put secrets there — visitors can read everything in it.
