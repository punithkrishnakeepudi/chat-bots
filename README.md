# Student Chatbot Demo

Two chatbots that share the same brain:

1. **Terminal chatbot** (`terminal_bot.py`): chat in the terminal with `/commands`.
2. **Dashboard chatbot** (`dashboard.py`): chat in the browser with options in a sidebar.

Both let you choose:

| Option | Choices |
|---|---|
| AI provider | OpenRouter or NVIDIA (same Nemotron model family on both) |
| Answer length | Short (1-2 sentences), Medium (one paragraph), Long (detailed with examples) |
| Answer style | Normal, Fun (jokes and emojis), Professional (explains like a teacher) |

Questions about current facts ("latest", "who won", "current president"...) are looked up on Wikipedia
first, and the answer shows its sources.

---

## What you need

| Thing | Where to get it | Cost |
|---|---|---|
| Python 3.8 or newer | https://www.python.org/downloads/ (Linux/Mac usually have it) | Free |
| OpenRouter API key | https://openrouter.ai/keys (sign up, then "Create Key") | Free (50 questions/day) |
| NVIDIA API key (optional) | https://build.nvidia.com (open any model, then "Get API Key") | Free (with limits) |
| Internet connection | | |

**No `pip install` and no packages are needed.** Everything uses Python's built-in libraries, so a virtual
environment (venv) is **not required**. If your college requires one anyway, see "Optional: venv" below.

Check Python is installed:

```bash
python3 --version      # Linux / Mac
python --version       # Windows
```

You should see `Python 3.8` or higher.

---

## Setup (one time)

### 1. Go into the project folder

```bash
cd /path/to/chatbot
```

### 2. Create your `.env` file with the keys

Linux / Mac:

```bash
cp .env.example .env
```

Windows (Command Prompt):

```bat
copy .env.example .env
```

### 3. Put your keys in `.env`

Open `.env` in any text editor (Notepad, VS Code, `nano .env`) and fill in:

```ini
OPENROUTER_API_KEY=sk-or-v1-xxxxxxxxxxxxxxxx
OPENROUTER_MODEL=nvidia/nemotron-3.5-lightning:free

NVIDIA_API_KEY=nvapi-xxxxxxxxxxxxxxxx
NVIDIA_MODEL=nvidia/nemotron-3.5-lightning-30b-a3b

# Which provider to start with: openrouter or nvidia
PROVIDER=openrouter
```

- No spaces around `=`, no quotes needed.
- You need at least one key. If you only have one, set `PROVIDER=` to that one.
- **Never share `.env` or put it on GitHub.** It holds your keys. `.gitignore` already keeps it out of git.

---

## Run the terminal chatbot

```bash
python3 terminal_bot.py        # Windows: python terminal_bot.py
```

Then type a question and press Enter. Commands:

| Command | What it does |
|---|---|
| `/short` `/medium` `/long` | Change answer length |
| `/normal` `/fun` `/professional` | Change answer style |
| `/openrouter` `/nvidia` | Change AI provider |
| `/clear` | Forget the conversation and start fresh |
| `/quit` | Exit (or press Ctrl+C) |

Example session:

```
You: /fun
Style set to: fun
You: /short
Answer length set to: short
You: Who won the most recent FIFA World Cup?
[searched Wikipedia for: Who won the most recent FIFA World Cup]
Bot (openrouter, fun, short): Spain! ...
  source: 2026 FIFA World Cup final - https://en.wikipedia.org/wiki/2026_FIFA_World_Cup_final
```

---

## Run the dashboard chatbot

```bash
python3 dashboard.py           # Windows: python dashboard.py
```

You will see:

```
Dashboard running at http://localhost:8000  (default provider: openrouter)
```

Open **http://localhost:8000** in your browser. Pick the provider, length and style in the left sidebar,
type your question at the bottom and press Enter or "Send". Each answer shows which provider, style and
length it used, and its Wikipedia sources if it searched.

Keep the terminal open while using the dashboard. To stop it, press **Ctrl+C** in that terminal.

You can run the terminal bot and the dashboard at the same time in two separate terminals.

---

## Optional: venv

Not needed for this project, but if you want one:

Linux / Mac:

```bash
python3 -m venv venv
source venv/bin/activate
python terminal_bot.py         # or: python dashboard.py
deactivate                     # when done
```

Windows:

```bat
python -m venv venv
venv\Scripts\activate
python terminal_bot.py
deactivate
```

(If `python3 -m venv` fails on Ubuntu/Debian, run `sudo apt install python3-venv` first.)

---

## Troubleshooting

| Error | Why | Fix |
|---|---|---|
| `OPENROUTER_API_KEY is not set` / `NVIDIA_API_KEY is not set` | Key missing in `.env`, or `.env` not in the `chatbot` folder | Check step 2 and 3 of Setup |
| `error 429 ... rate-limited upstream` | The free model is busy for everyone right now | Wait a minute, or switch provider (`/nvidia`) |
| `error 429 ... free-models-per-day` | Your OpenRouter account used its 50 free requests today | Switch to NVIDIA, wait until midnight UTC (5:30 AM IST), or add $10 credit on OpenRouter to get 1000/day |
| `error 401` | Wrong or expired key | Make a new key and paste it into `.env` |
| `error 404` / model not found | The free model was removed | Pick another model from https://openrouter.ai/models (ending in `:free`) and change `OPENROUTER_MODEL` in `.env` |
| `Can't reach ... Check your internet connection` | Internet / Wi-Fi / DNS dropped | Check internet and try again |
| `Model returned an empty answer` | The model ran out of room | Try again, or choose a longer length |
| `OSError: [Errno 98] Address already in use` (dashboard) | The dashboard is already running | Just open http://localhost:8000, or stop the old one (Ctrl+C in its terminal, or `pkill -f dashboard.py` on Linux/Mac) |
| `python3: command not found` (Windows) | Windows uses `python` | Use `python` instead of `python3` |
| Dashboard looks old after changes | Browser cache | Press Ctrl+Shift+R |

---

## How it works (for explaining to students)

One question goes through two steps:

1. **Search (free, no key):** if the question has words like *latest, current, recent, today, 2026, who is,
   who won, president, price, score*, the top 5 Wikipedia articles are fetched.
2. **Answer (1 API request):** the model gets a system prompt built from the chosen **style** + **length rule** +
   today's date + the Wikipedia results (if any), plus the conversation so far, and writes the answer.

So each question uses exactly **1** request from your API limit.

| Setting | How it works | Where to change it |
|---|---|---|
| Style | Each style is its own system prompt | `MODES` in `llm.py` |
| Length | An instruction ("1-2 sentences" / "one paragraph" / "detailed") + a max token cap (150 / 400 / 1500) | `LENGTHS` in `llm.py` |
| When to search | A list of trigger words | `SEARCH_TRIGGER` in `llm.py` |
| Providers and models | URL, key name, model per provider | `PROVIDERS` in `llm.py`, models in `.env` |

Limits to know:
- Wikipedia is not live news: good for recent events, office holders and launches, not for today's weather,
  prices or live scores.
- Questions without a trigger word are answered from the model's own (older) knowledge.
- Small free models can still make mistakes. Students can check the source links.

---

## Files

| File | What it is |
|---|---|
| `llm.py` | The shared brain: providers, styles, lengths, Wikipedia search, and the `ask()` function |
| `terminal_bot.py` | The terminal chatbot |
| `dashboard.py` | A tiny web server for the dashboard (built-in `http.server`) |
| `index.html` | The dashboard page (HTML + CSS + JavaScript in one file) |
| `.env.example` | Template for your keys. Copy it to `.env` |
| `.env` | Your real keys. **Private, never share** |
| `.gitignore` | Keeps `.env` out of git |
