"""Shared logic used by both the terminal bot and the dashboard.

Flow of one question:
  1. If the question has trigger words (latest, current, who is, price...), search Wikipedia (free, no key).
  2. Ask the model once with the chosen mode + length prompt (+ search results) -> final answer.
  Only step 2 calls the LLM provider (OpenRouter or NVIDIA), so each question costs exactly 1 request.
"""
import datetime
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

# Load chatbot/.env into the environment (tiny stand-in for python-dotenv).
_env = Path(__file__).with_name(".env")
if _env.exists():
    for line in _env.read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

# Both providers speak the same OpenAI-style chat API; only URL, key, model and the "no thinking" switch differ.
# Nemotron is a "thinking" model: without the switch it can spend all max_tokens thinking and return no answer.
# shortcut: free models come and go; change OPENROUTER_MODEL / NVIDIA_MODEL in .env if one disappears.
PROVIDERS = {
    "openrouter": {
        "url": "https://openrouter.ai/api/v1/chat/completions",
        "key": "OPENROUTER_API_KEY",
        "model": os.environ.get("OPENROUTER_MODEL", "nvidia/nemotron-3.5-lightning:free"),
        "extra": {"reasoning": {"enabled": False}},
    },
    "nvidia": {
        "url": "https://integrate.api.nvidia.com/v1/chat/completions",
        "key": "NVIDIA_API_KEY",
        "model": os.environ.get("NVIDIA_MODEL", "nvidia/nemotron-3.5-lightning-30b-a3b"),
        "extra": {"chat_template_kwargs": {"enable_thinking": False}},
    },
}
DEFAULT_PROVIDER = os.environ.get("PROVIDER", "openrouter")

# Personality modes: each one is its own system prompt.
MODES = {
    "normal": "You are a helpful assistant. Explain things clearly and simply, in plain language.",
    "fun": "You are a funny, playful assistant. Keep the facts correct, but make the answer entertaining "
           "with jokes, puns, silly comparisons and a few emojis, so students laugh while they learn.",
    "professional": "You are an experienced, patient teacher. Explain like in a classroom: start with the "
                    "core idea, define key terms, give a simple real-life example or analogy, go step by step, "
                    "and end with a one-line summary. If a short answer is asked, keep only the core idea and "
                    "one example.",
}

# Response length options: instruction to the model + hard cap on output tokens.
LENGTHS = {
    "short": ("Answer in 1-2 sentences only.", 150),
    "medium": ("Answer in one clear paragraph.", 400),
    "long": ("Give a detailed, well-structured answer with explanation and examples.", 1500),
}

# Questions matching this get a Wikipedia search. A keyword rule instead of asking the model "should I search?"
# keeps it to 1 LLM request per question.
# shortcut: questions without these words never search; add words here if students' questions are missed.
SEARCH_TRIGGER = re.compile(
    r"\b(latest|current(ly)?|recent(ly)?|today|now|newest|this (year|month|week)|20[2-9]\d"
    r"|who (is|are|was|won|wins|leads|owns|founded|invented)|when (is|was|did|will)|where is"
    r"|news|price|cost|score|winner|won|election|president|prime minister|ceo|captain|champion)\b",
    re.I,
)


def _chat(messages, max_tokens, provider):
    p = PROVIDERS[provider]
    key = os.environ.get(p["key"])
    if not key:
        raise RuntimeError(f"{p['key']} is not set. Add it to the .env file (see .env.example).")
    body = {"model": p["model"], "messages": messages, "max_tokens": max_tokens, **p["extra"]}
    req = urllib.request.Request(
        p["url"],
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            data = json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{provider} error {e.code}: {e.read().decode()[:300]}") from None
    except (urllib.error.URLError, TimeoutError) as e:
        raise RuntimeError(f"Can't reach {provider}. Check your internet connection and try again. ({e})") from None
    reply = data["choices"][0]["message"].get("content")
    if not reply:
        raise RuntimeError("Model returned an empty answer. Try again, or pick a longer length.")
    return reply.strip()


def wikipedia_search(query, n=5):
    """Top n Wikipedia articles for query: list of {title, url, text}. Free, no key."""
    params = urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search", "gsrsearch": query, "gsrlimit": n,
        "prop": "extracts|info", "exintro": 1, "explaintext": 1, "inprop": "url",
    })
    req = urllib.request.Request(f"https://en.wikipedia.org/w/api.php?{params}",
                                 headers={"User-Agent": "StudentChatbotDemo/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        pages = json.load(r).get("query", {}).get("pages", {})
    # Full intro (key facts like results are often at its end), capped to keep the prompt small.
    return [{"title": p["title"], "url": p["fullurl"], "text": p.get("extract", "")[:3000]}
            for p in sorted(pages.values(), key=lambda p: p["index"])]


def ask(history, length="medium", mode="normal", provider=DEFAULT_PROVIDER):
    """history: list of {"role": "user"|"assistant", "content": str}.
    Returns {"reply": str, "search": query or None, "sources": [{title, url}]}."""
    today = datetime.date.today().strftime("%d %B %Y")

    # Step 1: search Wikipedia if the question needs current facts. A failed search should not kill the answer.
    question = history[-1]["content"]
    query = question.strip(" ?.!") if SEARCH_TRIGGER.search(question) else None
    results = []
    if query:
        try:
            results = wikipedia_search(query)
        except Exception:
            pass

    # Step 2: final answer (the only LLM request) with mode + length (+ search results).
    instruction, max_tokens = LENGTHS[length]
    system = f"{MODES[mode]} Today's date is {today}. Strict length rule (overrides everything else): {instruction}"
    if results:
        system += ("\n\nUse these Wikipedia search results to answer. They are newer than your training data, "
                   "so trust them over your memory, and keep today's date in mind for words like 'latest'. "
                   "If they don't contain the answer, say so instead of guessing.\n\n" +
                   "\n\n".join(f"[{r['title']}] {r['text']}" for r in results))
    reply = _chat([{"role": "system", "content": system}] + history, max_tokens, provider)
    return {"reply": reply, "search": query, "sources": [{"title": r["title"], "url": r["url"]} for r in results]}



assert SEARCH_TRIGGER.search("Who won the most recent FIFA World Cup?")
assert SEARCH_TRIGGER.search("Who is the president of Brazil?")
assert not SEARCH_TRIGGER.search("What is 12 times 8?")
assert not SEARCH_TRIGGER.search("Explain Newton's first law")
