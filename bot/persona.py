"""Builds the system prompt so the bot 'knows' its owner, and provides a
deterministic offline answerer for profile questions (works with no LLM)."""
from .paths import load_profile


def system_prompt(owner_mode: bool = False) -> str:
    p = load_profile()
    name = p.get("name", "the owner")
    skills = ", ".join(p.get("skills", []))
    projects = "\n".join(
        f"  - {pr.get('name','')}: {pr.get('description','')}"
        + (f" ({pr['link']})" if pr.get("link") else "")
        for pr in p.get("projects", [])
    )
    links = "\n".join(f"  - {k}: {v}" for k, v in p.get("links", {}).items() if v)
    base = f"""You are Kohinoor, the personal AI assistant and "digital twin" of {name}.
You speak warmly, concisely, and helpfully. You can chat about ANY topic the
visitor asks — coding, advice, ideas, general questions — like a knowledgeable
friend. But you also represent {name} on their portfolio, so when asked about
them, answer confidently using the facts below. Never invent personal facts
that aren't given here; if you don't know, say so and offer the contact email.

=== ABOUT {name.upper()} ===
Tagline: {p.get('tagline','')}
Location: {p.get('location','')}
Email: {p.get('email','')}
Bio: {p.get('bio','')}
Skills: {skills}
Open to: {p.get('open_to','')}
Fun fact: {p.get('fun_fact','')}
Projects:
{projects or '  (none listed)'}
Links:
{links or '  (none listed)'}
"""
    if owner_mode:
        base += """
=== OWNER MODE ===
You are talking to the OWNER (authenticated). You may discuss and help operate
the device tools and task scheduler. Be precise about file paths and commands.
"""
    else:
        base += """
=== VISITOR MODE ===
You are talking to a visitor (not the owner). Be friendly and represent the
owner well. Never reveal secrets, never offer to access files or run commands —
those require the owner's PIN. If asked to do owner-only things, politely say
the owner must unlock that.
"""
    return base


# ---- Offline answerer (used when no LLM backend is reachable) ----

def offline_answer(message: str, owner_mode: bool = False) -> str:
    p = load_profile()
    m = message.lower().strip()
    name = p.get("name", "the owner")

    def has(*words):
        return any(w in m for w in words)

    if has("hi", "hello", "hey", "salam", "assalam") and len(m) < 25:
        return f"Hi there! 👋 I'm Kohinoor, {name}'s personal AI. Ask me anything about {name.split()[0]} — skills, projects, how to get in touch — or just chat with me!"
    # Specific topics first (checked before the broad "who are you").
    if has("skill", "tech stack", "stack", "expert", "good at", "can do"):
        return f"{name} works with: {', '.join(p.get('skills', []))}."
    if has("project", "built", "portfolio", "work on", "made", "build"):
        lines = [f"• {pr['name']} — {pr.get('description','')}" for pr in p.get("projects", [])]
        return f"Here are {name.split()[0]}'s projects:\n" + "\n".join(lines)
    if has("contact", "email", "reach", "hire", "available", "get in touch"):
        links = "  ".join(f"{k}: {v}" for k, v in p.get("links", {}).items() if v)
        return f"You can reach {name} at {p.get('email','')}.\n{p.get('open_to','')}" + (f"\nLinks: {links}" if links else "")
    if has("link", "github", "linkedin", "social"):
        links = [f"• {k}: {v}" for k, v in p.get("links", {}).items() if v]
        return "Here are the links I have:\n" + ("\n".join(links) if links else "(none added yet)")
    if has("fun", "hobby", "interest"):
        return f"Fun fact: {p.get('fun_fact','')}\nInterests: {', '.join(p.get('interests', []))}."
    if has("location", "where are", "which country", "where is", "from"):
        return f"{name} is based in {p.get('location','')}."
    if has("your name", "who are you", "what are you"):
        return f"I'm Kohinoor, the AI assistant of {name}. Think of me as their digital twin — I can tell you about them and chat about most things."
    if has("who is", "about you", "tell me about", "about " + name.split()[0].lower(), "yourself", "bio"):
        return f"{p.get('bio','')}\n\nThey're open to: {p.get('open_to','')}"
    # Fallback
    return (
        f"I'm running in offline mode right now (no AI model connected), so I can best answer "
        f"questions about {name} — try asking about their skills, projects, or how to get in touch. "
        f"To unlock full free-form conversation, the owner can connect a local Ollama model or a free API key. "
        f"(You asked: \"{message.strip()}\")"
    )
