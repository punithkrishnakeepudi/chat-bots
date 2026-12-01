"""Terminal chatbot.
Commands: /short /medium /long (length), /normal /fun /professional (style), /openrouter /nvidia (provider),
/clear, /quit."""
from llm import DEFAULT_PROVIDER, LENGTHS, MODES, PROVIDERS, ask

length, mode, provider = "medium", "normal", DEFAULT_PROVIDER
history = []
print("Chatbot")
print("Length: /short /medium /long   Style: /normal /fun /professional")
print("Provider: /openrouter /nvidia   Other: /clear /quit")
print(f"Now: {provider} ({PROVIDERS[provider]['model']}), {mode} style, {length} answers.")
print("Questions about current facts are looked up on Wikipedia.")

while True:
    try:
        text = input("\nYou: ").strip()
    except (EOFError, KeyboardInterrupt):
        break
    if not text:
        continue
    if text == "/quit":
        break
    if text == "/clear":
        history.clear()
        print("History cleared.")
        continue
    if text[1:] in LENGTHS:
        length = text[1:]
        print(f"Answer length set to: {length}")
        continue
    if text[1:] in MODES:
        mode = text[1:]
        print(f"Style set to: {mode}")
        continue
    if text[1:] in PROVIDERS:
        provider = text[1:]
        print(f"Provider set to: {provider} ({PROVIDERS[provider]['model']})")
        continue
    if text.startswith("/"):
        print("Unknown command.")
        continue

    history.append({"role": "user", "content": text})
    print("(thinking...)")
    try:
        result = ask(history, length, mode, provider)
    except Exception as e:
        history.pop()
        print(f"Error: {e}")
        continue
    history.append({"role": "assistant", "content": result["reply"]})
    if result["search"]:
        print(f"[searched Wikipedia for: {result['search']}]")
    print(f"\nBot ({provider}, {mode}, {length}): {result['reply']}")
    for s in result["sources"]:
        print(f"  source: {s['title']} - {s['url']}")
