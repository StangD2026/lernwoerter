import streamlit as st
import streamlit.components.v1 as components
import json
import os
import random
import html
import difflib
import base64
from io import BytesIO
from datetime import datetime

try:
    from gtts import gTTS
    HAS_GTTS = True
except ImportError:
    HAS_GTTS = False

# --- SEITEN-KONFIGURATION ---
st.set_page_config(
    page_title="Wörter-Schatz · Lernwörter 2. Klasse",
    page_icon="🦉",
    layout="centered",
    initial_sidebar_state="collapsed",
)

DATA_FILE = "lernwoerter_daten.json"
ELTERN_PASSWORT = "Eltern2026!"

# --- STANDARD-DATEN (2. KLASSE STARTLISTE) ---
DEFAULT_STATE = {
    "kind_name": "Emma",
    "gross_klein_pruefen": True,
    "woerter": [
        {"wort": "Fahrrad", "satz": "Ich fahre mit meinem neuen Fahrrad zur Schule.", "fach": 1, "richtig": 0, "versuche": 0},
        {"wort": "Freunde", "satz": "In der Pause spiele ich mit meinen Freunden.", "fach": 1, "richtig": 0, "versuche": 0},
        {"wort": "Geburtstag", "satz": "Heute feiern wir einen tollen Geburtstag.", "fach": 1, "richtig": 0, "versuche": 0},
        {"wort": "plötzlich", "satz": "Plötzlich fing es draußen an zu regnen.", "fach": 1, "richtig": 0, "versuche": 0},
        {"wort": "Straße", "satz": "Vor dem Überqueren der Straße schaue ich links und rechts.", "fach": 1, "richtig": 0, "versuche": 0},
        {"wort": "erzählen", "satz": "Oma kann spannende Geschichten erzählen.", "fach": 1, "richtig": 0, "versuche": 0},
        {"wort": "Frühling", "satz": "Im Frühling blühen die ersten bunten Blumen.", "fach": 1, "richtig": 0, "versuche": 0},
        {"wort": "endlich", "satz": "Am Freitag beginnen endlich die Ferien.", "fach": 1, "richtig": 0, "versuche": 0},
    ],
}

def lade_daten():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                geladene = json.load(f)
            basis = DEFAULT_STATE.copy()
            basis.update(geladene)
            return basis
        except Exception:
            pass
    return json.loads(json.dumps(DEFAULT_STATE))

def speichere_daten(daten):
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(daten, f, indent=2, ensure_ascii=False)
    except Exception:
        pass

if "lern_data" not in st.session_state:
    st.session_state["lern_data"] = lade_daten()

data = st.session_state["lern_data"]

# --- AUDIO-ERZEUGUNG (NATÜRLICHE DEUTSCHE SPRACHAUSGABE) ---
@st.cache_data(show_spinner=False, max_entries=300)
def erzeuge_audio_b64(text: str) -> str:
    if not HAS_GTTS or not text or not text.strip():
        return ""
    try:
        mp3_fp = BytesIO()
        tts = gTTS(text=text.strip(), lang="de", slow=False)
        tts.write_to_fp(mp3_fp)
        mp3_fp.seek(0)
        return base64.b64encode(mp3_fp.read()).decode("ascii")
    except Exception:
        return ""

# --- HILFSFUNKTIONEN ---
def waehle_naechstes_wort(woerter, bisheriges_wort=None):
    offene = [w for w in woerter if w.get("fach", 1) < 3]
    if not offene:
        return None
    pool = []
    for w in offene:
        gewicht = 2 if w.get("fach", 1) == 1 else 1
        pool.extend([w["wort"]] * gewicht)
    if bisheriges_wort and len(set(pool)) > 1:
        pool = [x for x in pool if x != bisheriges_wort]
    return random.choice(pool)

def waehle_lob_spruch(name: str, ist_stern: bool) -> str:
    sauberer_name = (name or "Emma").strip()
    if ist_stern:
        sprueche = [
            f"Wahnsinn, {sauberer_name}! Ein neuer Stern für deinen Schatz!",
            f"Fantastisch, {sauberer_name}! Du hast dir einen Stern verdient!",
            f"Mega stark, {sauberer_name}! Zweimal richtig und ab in die Schatztruhe!",
            f"Super gemacht, {sauberer_name}! Wieder ein Wort geschafft!",
        ]
    else:
        sprueche = [
            f"Super gemacht, {sauberer_name}!",
            f"Toll, {sauberer_name}!",
            f"Du wirst immer besser, {sauberer_name}!",
            f"Klasse geschrieben, {sauberer_name}!",
            f"Richtig toll, {sauberer_name}! Weiter so!",
            f"Spitze, {sauberer_name}! Das war genau richtig!",
            f"Prima, {sauberer_name}! Du bist ein echter Wörter-Profi!",
        ]
    letztes_lob = st.session_state.get("letztes_lob", "")
    kandidaten = [s for s in sprueche if s != letztes_lob] or sprueche
    gewaehlt = random.choice(kandidaten)
    st.session_state["letztes_lob"] = gewaehlt
    return gewaehlt

def vergleiche_wort_html(eingabe: str, ziel: str):
    matcher = difflib.SequenceMatcher(None, eingabe, ziel)
    user_parts = []
    target_parts = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        u_seg = html.escape(eingabe[i1:i2])
        t_seg = html.escape(ziel[j1:j2])
        if tag == "equal":
            user_parts.append(f"<span style='color:#15803d;font-weight:800;'>{u_seg}</span>")
            target_parts.append(f"<span style='color:#15803d;font-weight:800;'>{t_seg}</span>")
        elif tag == "replace":
            user_parts.append(f"<span style='background:#fee2e2;color:#b91c1c;padding:2px 6px;border-radius:8px;text-decoration:line-through;'>{u_seg}</span>")
            target_parts.append(f"<span style='background:#fef3c7;color:#b45309;padding:2px 6px;border-radius:8px;font-weight:800;'>{t_seg}</span>")
        elif tag == "delete":
            user_parts.append(f"<span style='background:#fee2e2;color:#b91c1c;padding:2px 6px;border-radius:8px;text-decoration:line-through;'>{u_seg}</span>")
        elif tag == "insert":
            target_parts.append(f"<span style='background:#fef3c7;color:#b45309;padding:2px 6px;border-radius:8px;font-weight:800;'>{t_seg}</span>")
    return "".join(user_parts), "".join(target_parts)

def render_sprachausgabe_widget(wort: str, satz: str):
    wort_b64 = erzeuge_audio_b64(wort)
    langsam_b64 = erzeuge_audio_b64(f"Das Wort heißt: {wort}.")
    satz_b64 = erzeuge_audio_b64(satz) if (satz and satz.strip()) else ""

    wort_js = json.dumps(wort)
    satz_js = json.dumps(satz or "")
    has_satz = bool(satz and satz.strip())

    satz_button_html = ""
    if has_satz:
        satz_button_html = """
        <button class="kid-btn btn-sentence" onclick="playAudio('satz', 0.95)">
            <span class="ico">💬</span>
            <span>Satz hören</span>
        </button>
        """

    html_code = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <style>
        body {{
            margin: 0;
            padding: 4px 0 8px 0;
            font-family: "Nunito", "Quicksand", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: transparent;
            display: flex;
            flex-direction: column;
            align-items: center;
        }}
        .btn-row {{
            display: flex;
            flex-wrap: wrap;
            gap: 12px;
            justify-content: center;
            width: 100%;
        }}
        .kid-btn {{
            border: none;
            border-radius: 22px;
            padding: 15px 24px;
            font-size: 18px;
            font-weight: 800;
            cursor: pointer;
            display: inline-flex;
            align-items: center;
            gap: 9px;
            color: #FFFFFF;
            transition: transform 0.08s ease, box-shadow 0.08s ease;
            -webkit-tap-highlight-color: transparent;
        }}
        .kid-btn:active {{
            transform: translateY(4px);
        }}
        .btn-normal {{
            background: linear-gradient(180deg, #3B82F6 0%, #2563EB 100%);
            box-shadow: 0 5px 0 #1D4ED8, 0 8px 16px rgba(37, 99, 235, 0.25);
        }}
        .btn-normal:active {{
            box-shadow: 0 1px 0 #1D4ED8;
        }}
        .btn-slow {{
            background: linear-gradient(180deg, #14B8A6 0%, #0D9488 100%);
            box-shadow: 0 5px 0 #0F766E, 0 8px 16px rgba(13, 148, 136, 0.25);
        }}
        .btn-slow:active {{
            box-shadow: 0 1px 0 #0F766E;
        }}
        .btn-sentence {{
            background: linear-gradient(180deg, #FBBF24 0%, #F59E0B 100%);
            box-shadow: 0 5px 0 #D97706, 0 8px 16px rgba(245, 158, 11, 0.25);
            color: #451A03;
        }}
        .btn-sentence:active {{
            box-shadow: 0 1px 0 #D97706;
        }}
        .ico {{
            font-size: 23px;
        }}
        .status-hint {{
            margin-top: 10px;
            font-size: 13.5px;
            font-weight: 700;
            color: #2563EB;
            min-height: 18px;
            text-align: center;
        }}
    </style>
    </head>
    <body>
        <div class="btn-row">
            <button class="kid-btn btn-normal" onclick="playAudio('wort', 0.96)">
                <span class="ico">🔊</span>
                <span>Wort anhören</span>
            </button>
            <button class="kid-btn btn-slow" onclick="playAudio('langsam', 0.78)">
                <span class="ico">🐢</span>
                <span>Langsam &amp; deutlich</span>
            </button>
            {satz_button_html}
        </div>
        <div class="status-hint" id="tts-status"></div>

        <audio id="audio-wort" preload="auto" src="data:audio/mp3;base64,{wort_b64}"></audio>
        <audio id="audio-langsam" preload="auto" src="data:audio/mp3;base64,{langsam_b64}"></audio>
        <audio id="audio-satz" preload="auto" src="data:audio/mp3;base64,{satz_b64}"></audio>

        <script>
            const WORT_TEXT = {wort_js};
            const SATZ_TEXT = {satz_js};
            const HAS_MP3 = {json.dumps(bool(wort_b64))};

            function stopAllAudio() {{
                ["audio-wort", "audio-langsam", "audio-satz"].forEach(id => {{
                    const el = document.getElementById(id);
                    if (el) {{
                        el.pause();
                        el.currentTime = 0;
                    }}
                }});
                if ("speechSynthesis" in window) {{
                    window.speechSynthesis.cancel();
                }}
            }}

            function playAudio(type, rate) {{
                stopAllAudio();
                const statusEl = document.getElementById("tts-status");

                if (HAS_MP3) {{
                    const el = document.getElementById("audio-" + type);
                    if (el && el.src && el.src.length > 40) {{
                        el.preservesPitch = true;
                        el.playbackRate = rate;
                        el.onplay = () => {{ statusEl.innerText = "🦉 Hör genau zu..."; }};
                        el.onended = () => {{ statusEl.innerText = ""; }};
                        el.play().catch(() => fallbackSpeech(type, rate));
                        return;
                    }}
                }}
                fallbackSpeech(type, rate);
            }}

            function fallbackSpeech(type, rate) {{
                const statusEl = document.getElementById("tts-status");
                if (!("speechSynthesis" in window)) return;
                const voices = window.speechSynthesis.getVoices();
                const deVoice = voices.find(v => v.lang && v.lang.toLowerCase().startsWith("de"));
                const text = type === "satz" ? SATZ_TEXT : (type === "langsam" ? ("Das Wort heißt: " + WORT_TEXT) : WORT_TEXT);
                const utter = new SpeechSynthesisUtterance(text);
                utter.lang = "de-DE";
                utter.rate = rate;
                if (deVoice) utter.voice = deVoice;
                utter.onstart = () => {{ statusEl.innerText = "🦉 Hör genau zu..."; }};
                utter.onend = () => {{ statusEl.innerText = ""; }};
                window.speechSynthesis.speak(utter);
            }}

            // iPad-Tastatur: Autokorrektur & Wortvorschläge im Eingabefeld deaktivieren
            function disableParentAutocorrect() {{
                try {{
                    const inputs = window.parent.document.querySelectorAll('section[data-testid="stMain"] input[type="text"]');
                    inputs.forEach(inp => {{
                        inp.setAttribute("autocomplete", "off");
                        inp.setAttribute("autocorrect", "off");
                        inp.setAttribute("autocapitalize", "none");
                        inp.setAttribute("spellcheck", "false");
                    }});
                }} catch (e) {{}}
            }}

            disableParentAutocorrect();
            setTimeout(disableParentAutocorrect, 250);
        </script>
    </body>
    </html>
    """
    components.html(html_code, height=96)

def render_feier_banner(wort: str, ist_stern: bool, kind_name: str, lob_spruch: str = ""):
    sauberer_name = (kind_name or "Emma").strip()
    if not lob_spruch:
        lob_spruch = f"Super gemacht, {sauberer_name}!"

    lob_b64 = erzeuge_audio_b64(lob_spruch)
    lob_js = json.dumps(lob_spruch)
    has_mp3_js = json.dumps(bool(lob_b64))

    titel = (
        f"🌟 {html.escape(lob_spruch)}"
        if ist_stern else
        f"🎉 {html.escape(lob_spruch)}"
    )
    untertitel = (
        f"„{html.escape(wort)}“ ist jetzt zweimal richtig im Sternen-Schatz! Auf zum nächsten Wort:"
        if ist_stern else
        f"„{html.escape(wort)}“ war richtig! Noch einmal richtig, dann bekommst du den großen Stern!"
    )

    components.html(f"""
        <!DOCTYPE html>
        <html>
        <head>
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Nunito:wght@700;800;900&display=swap');
            body {{
                margin: 0;
                padding: 4px 2px 6px 2px;
                font-family: 'Nunito', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                background: transparent;
            }}
            @keyframes popIn {{
                0% {{ transform: scale(0.85); opacity: 0; }}
                70% {{ transform: scale(1.02); opacity: 1; }}
                100% {{ transform: scale(1.0); opacity: 1; }}
            }}
            @keyframes bounceStar {{
                0%, 100% {{ transform: translateY(0) rotate(0deg); }}
                50% {{ transform: translateY(-5px) rotate(7deg); }}
            }}
            .feier-box {{
                animation: popIn 0.45s ease-out;
                background: linear-gradient(135deg, #DCFCE7 0%, #FEF9C3 50%, #DBEAFE 100%);
                border: 3px solid #22C55E;
                border-radius: 24px;
                padding: 14px 18px;
                text-align: center;
                box-shadow: 0 6px 18px rgba(34, 197, 94, 0.16);
                cursor: pointer;
                -webkit-tap-highlight-color: transparent;
            }}
            .feier-icons {{
                font-size: 2em;
                letter-spacing: 0.14em;
                display: inline-block;
                animation: bounceStar 0.9s infinite ease-in-out;
                margin-bottom: 2px;
            }}
            .feier-title {{
                font-size: 1.25em;
                font-weight: 900;
                color: #14532D;
                margin-bottom: 4px;
            }}
            .feier-sub {{
                font-size: 0.98em;
                color: #1E293B;
                font-weight: 700;
            }}
            .replay-pill {{
                display: inline-block;
                margin-top: 8px;
                background: rgba(255, 255, 255, 0.85);
                border: 1.5px solid #86EFAC;
                color: #15803D;
                font-size: 0.85em;
                font-weight: 800;
                padding: 3px 12px;
                border-radius: 999px;
            }}
        </style>
        </head>
        <body>
            <div class="feier-box" onclick="speakLob()">
                <div class="feier-icons">🏆 🎉 ⭐ 🥳 🌈</div>
                <div class="feier-title">{titel}</div>
                <div class="feier-sub">{untertitel}</div>
                <div class="replay-pill">🔊 Lob nochmal anhören</div>
            </div>

            <audio id="audio-lob" preload="auto" src="data:audio/mp3;base64,{lob_b64}"></audio>

            <script>
                const LOB_TEXT = {lob_js};
                const HAS_MP3 = {has_mp3_js};

                function playChime() {{
                    try {{
                        const AudioCtx = window.AudioContext || window.webkitAudioContext;
                        const ctx = new AudioCtx();
                        if (ctx.state === "suspended") {{
                            ctx.resume();
                        }}
                        const notes = [523.25, 659.25, 783.99, 1046.50];
                        notes.forEach((freq, i) => {{
                            const osc = ctx.createOscillator();
                            const gain = ctx.createGain();
                            osc.type = "triangle";
                            osc.frequency.setValueAtTime(freq, ctx.currentTime + i * 0.10);
                            gain.gain.setValueAtTime(0.12, ctx.currentTime + i * 0.10);
                            gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + i * 0.10 + 0.32);
                            osc.connect(gain);
                            gain.connect(ctx.destination);
                            osc.start(ctx.currentTime + i * 0.10);
                            osc.stop(ctx.currentTime + i * 0.10 + 0.33);
                        }});
                    }} catch (e) {{}}
                }}

                function fallbackLobSpeech() {{
                    if (!("speechSynthesis" in window)) return;
                    window.speechSynthesis.cancel();
                    const voices = window.speechSynthesis.getVoices();
                    const deVoice = voices.find(v => v.lang && v.lang.toLowerCase().startsWith("de"));
                    const utter = new SpeechSynthesisUtterance(LOB_TEXT);
                    utter.lang = "de-DE";
                    utter.rate = 0.96;
                    utter.pitch = 1.05;
                    if (deVoice) utter.voice = deVoice;
                    window.speechSynthesis.speak(utter);
                }}

                function speakLob() {{
                    if (HAS_MP3) {{
                        const el = document.getElementById("audio-lob");
                        if (el && el.src && el.src.length > 40) {{
                            el.pause();
                            el.currentTime = 0;
                            el.playbackRate = 1.0;
                            el.play().catch(() => fallbackLobSpeech());
                            return;
                        }}
                    }}
                    fallbackLobSpeech();
                }}

                // Erst fröhliche Melodie, direkt danach das gesprochene Lob für Emma
                playChime();
                setTimeout(speakLob, 420);
            </script>
        </body>
        </html>
    """, height=168)

# --- KINDERFREUNDLICHES DESIGN & CSS ---
st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Nunito:wght@600;700;800;900&display=swap');

        html, body, [class*="css"] {
            font-family: 'Nunito', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
        }
        /* Sanfter, freundlicher Pastell-Himmel als Hintergrund */
        .stApp {
            background: linear-gradient(180deg, #EFF6FF 0%, #FFFBEB 55%, #F0FDF4 100%) !important;
        }
        header[data-testid="stHeader"] {
            background: transparent !important;
        }
        .block-container {
            padding-top: 1.5rem !important;
            padding-bottom: 2.5rem !important;
            max-width: 660px !important;
        }

        /* Kopfbereich mit Eulen-Maskottchen */
        .hero-card {
            background: #FFFFFF;
            border-radius: 26px;
            padding: 16px 22px;
            box-shadow: 0 8px 24px rgba(30, 58, 138, 0.08);
            border: 2px solid #DBEAFE;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 16px;
            margin-bottom: 14px;
        }
        .hero-title {
            font-size: 2.1em;
            font-weight: 900;
            color: #1E3A8A;
            line-height: 1.1;
            margin: 0;
        }
        .hero-sub {
            font-size: 1.05em;
            color: #475569;
            font-weight: 700;
            margin-top: 4px;
        }

        /* Sternen-Pfad & Schatztruhe */
        .treasure-bar {
            background: #FFFFFF;
            border: 2px solid #FDE68A;
            border-radius: 20px;
            padding: 12px 18px;
            margin-bottom: 16px;
            box-shadow: 0 4px 12px rgba(245, 158, 11, 0.08);
        }
        .treasure-top {
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-size: 1em;
            font-weight: 800;
            color: #78350F;
            margin-bottom: 8px;
        }
        .star-track {
            display: flex;
            flex-wrap: wrap;
            gap: 6px;
            justify-content: center;
        }
        .star-slot {
            width: 32px;
            height: 32px;
            border-radius: 50%;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 17px;
            font-weight: 800;
        }
        .slot-done {
            background: #FEF3C7;
            border: 2px solid #F59E0B;
        }
        .slot-mid {
            background: #DCFCE7;
            border: 2px solid #4ADE80;
        }
        .slot-todo {
            background: #F1F5F9;
            border: 2px dashed #CBD5E1;
            color: #94A3B8;
        }

        /* Lernkarte */
        .karte-header {
            background: #FFFFFF;
            border: 3px solid #FBBF24;
            border-radius: 26px;
            padding: 18px 22px 14px 22px;
            text-align: center;
            box-shadow: 0 8px 20px rgba(251, 191, 36, 0.14);
            margin-bottom: 10px;
        }
        .fach-pill {
            display: inline-block;
            background: linear-gradient(90deg, #FEF3C7 0%, #FDE68A 100%);
            color: #92400E;
            font-weight: 800;
            font-size: 0.95em;
            padding: 5px 16px;
            border-radius: 999px;
            margin-bottom: 8px;
        }
        .karte-prompt {
            font-size: 1.15em;
            color: #1E293B;
            font-weight: 800;
        }

        /* Großes Schreibfeld im Hauptbereich */
        section[data-testid="stMain"] div[data-testid="stTextInput"] input {
            font-size: 30px !important;
            font-weight: 800 !important;
            text-align: center !important;
            letter-spacing: 0.06em !important;
            padding: 16px 18px !important;
            border-radius: 22px !important;
            border: 3px solid #3B82F6 !important;
            background-color: #FFFFFF !important;
            color: #0F172A !important;
            box-shadow: 0 6px 16px rgba(59, 130, 246, 0.12) !important;
        }
        section[data-testid="stMain"] div[data-testid="stTextInput"] input:focus {
            border-color: #1D4ED8 !important;
            box-shadow: 0 0 0 5px rgba(59, 130, 246, 0.22) !important;
        }

        /* Seitenleisten-Passwortfeld kompakt halten */
        section[data-testid="stSidebar"] div[data-testid="stTextInput"] input {
            font-size: 15px !important;
            text-align: left !important;
            padding: 8px 12px !important;
            border-radius: 10px !important;
            border: 1px solid #CBD5E1 !important;
            box-shadow: none !important;
        }

        /* Kindgerechte 3D-Buttons für Prüfen & Weiter */
        section[data-testid="stMain"] button[kind="primaryFormSubmit"],
        section[data-testid="stMain
