import os
from flask import Flask, request, jsonify, send_from_directory
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# --- OpenAI-Client initialisieren (Server-seitig, sicher) ---
client = OpenAI(api_key=OPENAI_API_KEY)

app = Flask(__name__, static_url_path="", static_folder="static")


# --------- Hilfsfunktion: Prompt zusammenbauen ----------
def build_messages(payload: dict):
    idea = payload.get("idea", "").strip()
    fandom = payload.get("fandom", "").strip()
    length = payload.get("length", "lang").strip()   # "kurz" | "mittel" | "lang" | "episch"
    tone = payload.get("tone", "emotional").strip()  # "emotional" | "düster" | "leicht" | "dramatisch"
    language = payload.get("language", "de").strip() # "de" | "en"
    pov = payload.get("pov", "Er/Sie").strip()       # "Ich" | "Er/Sie" | "Wechselnd"

    # Grobe Längensteuerung über Zielwörter
    target_words = {
        "kurz": 800,
        "mittel": 1500,
        "lang": 2500,
        "episch": 4000
    }.get(length, 2500)

    # System-Prompt (Stilregeln & Sicherheit)
    system_text = f"""
Du bist ein Fanfiction-Autor. Schreibe in klaren, dichten Szenen mit emotionaler Tiefe.
Halte dich an Folgendes:
- Struktur: Hook → Aufbau → Eskalation → Höhepunkt → Nachklang.
- Zeige Gefühle über Handlungen, Dialoge, Körperreaktionen (show, don't tell).
- Bleibe bei Inhalten jugendfrei: keine explizite Sexualdarstellung, keine Pornografie, keine sexualisierte Minderjährigeninhalte.
- Gewalt/Trauma nur erzählerisch sensibel, ohne grausame Details auszuschlachten.
- Konsistenter POV: {pov}. Zeitform passend.
- Sprache: {"Deutsch" if language == "de" else "Englisch"}.
- Zielumfang: ~{target_words} Wörter (wenn sinnvoll).
- Fandom: {fandom if fandom else "vom Nutzer vorgegeben"}.
- Tonalität: {tone}.
- Kapitelähnliche Abschnitte mit Zwischenüberschriften sind erlaubt.
- Wenn der Nutzer nur Stichworte gibt, forme daraus Plot, Figurenbögen und Szenen.
- Nutze die Kanonwelt respektvoll; es ist AU/Canon-Divergence erlaubt.
"""

    user_text = f"""
Fandom: {fandom or "- (frei wählen)"}
Idee / Vorgaben:
{idea}

Bitte schreibe eine zusammenhängende, ausführliche Fanfiction gemäß obigen Regeln.
Wenn sinnvoll, nutze:
- kurze Teaser-Zusammenfassung,
- Content-Warnungen (CW) am Anfang,
- klare Szenenwechsel (***),
- natürlicher Dialog,
- innere Konflikte, Rückschläge, aber glaubwürdige Entwicklung.
"""

    return [
        {"role": "system", "content": system_text},
        {"role": "user", "content": user_text}
    ]


# --------- API-Route für den Chat ----------
@app.post("/api/chat")
def api_chat():
    if not OPENAI_API_KEY:
        return jsonify({"error": "OPENAI_API_KEY fehlt im Server (.env)."}), 500

    data = request.get_json(force=True, silent=True) or {}
    try:
        messages = build_messages(data)

        # Du kannst ein günstiges, schnelles Modell wählen (z.B. gpt-4o-mini).
        # Falls dein Account andere Modelle hat, passe den Namen unten an.
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.9,
            max_tokens=4096,   # groß genug für lange Stories
        )

        text = resp.choices[0].message.content
        return jsonify({"story": text})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# --------- Landing-Page & Static ----------
@app.get("/")
def index():
    return send_from_directory("static", "index.html")


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)

