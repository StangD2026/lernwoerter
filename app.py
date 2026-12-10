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
    "kind_name": "Lern-Profi",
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

def render_feier_banner(wort: str, ist_stern: bool):
    titel = (
        f"🌟 WAHNSINN! „{html.escape(wort)}“ ist im Sternen-Schatz!"
        if ist_stern else
        f"🎉 SUPER GEMACHT! „{html.escape(wort)}“ ist goldrichtig!"
    )
    untertitel = (
        "Du hast dieses Wort zweimal fehlerfrei geschrieben! Auf zum nächsten Wort:"
        if ist_stern else
        "Klasse! Noch einmal richtig, dann bekommst du den großen Stern!"
    )
    st.markdown(f"""
        <div class="feier-box">
            <div class="feier-icons">🏆 🎉 ⭐ 🥳 🌈</div>
            <div class="feier-title">{titel}</div>
            <div class="feier-sub">{untertitel}</div>
        </div>
    """, unsafe_allow_html=True)

    # Fröhliche kleine Belohnungs-Melodie (Web Audio API, funktioniert direkt auf iPad)
    components.html("""
        <script>
            try {
                const AudioCtx = window.AudioContext || window.webkitAudioContext;
                const ctx = new AudioCtx();
                const notes = [523.25, 659.25, 783.99, 1046.50];
                notes.forEach((freq, i) => {
                    const osc = ctx.createOscillator();
                    const gain = ctx.createGain();
                    osc.type = "triangle";
                    osc.frequency.setValueAtTime(freq, ctx.currentTime + i * 0.11);
                    gain.gain.setValueAtTime(0.14, ctx.currentTime + i * 0.11);
                    gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + i * 0.11 + 0.35);
                    osc.connect(gain);
                    gain.connect(ctx.destination);
                    osc.start(ctx.currentTime + i * 0.11);
                    osc.stop(ctx.currentTime + i * 0.11 + 0.36);
                });
            } catch (e) {}
        </script>
    """, height=0)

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
        section[data-testid="stMain"] button[kind="primary"] {
            background: linear-gradient(180deg, #22C55E 0%, #16A34A 100%) !important;
            border: none !important;
            color: #FFFFFF !important;
            font-size: 19px !important;
            font-weight: 800 !important;
            border-radius: 20px !important;
            padding: 0.7rem 1.2rem !important;
            box-shadow: 0 5px 0 #15803D, 0 8px 16px rgba(22, 163, 74, 0.25) !important;
        }
        section[data-testid="stMain"] button[kind="primaryFormSubmit"]:active,
        section[data-testid="stMain"] button[kind="primary"]:active {
            transform: translateY(3px) !important;
            box-shadow: 0 2px 0 #15803D !important;
        }
        section[data-testid="stMain"] button[kind="secondaryFormSubmit"],
        section[data-testid="stMain"] button[kind="secondary"] {
            background: #FFFFFF !important;
            border: 2px solid #CBD5E1 !important;
            color: #475569 !important;
            border-radius: 20px !important;
            font-size: 16px !important;
            font-weight: 800 !important;
            padding: 0.7rem 1rem !important;
            box-shadow: 0 4px 0 #CBD5E1 !important;
        }

        /* Feier-Banner Animation */
        @keyframes popIn {
            0% { transform: scale(0.85); opacity: 0; }
            70% { transform: scale(1.03); opacity: 1; }
            100% { transform: scale(1.0); opacity: 1; }
        }
        @keyframes bounceStar {
            0%, 100% { transform: translateY(0) rotate(0deg); }
            50% { transform: translateY(-6px) rotate(8deg); }
        }
        .feier-box {
            animation: popIn 0.45s ease-out;
            background: linear-gradient(135deg, #DCFCE7 0%, #FEF9C3 50%, #DBEAFE 100%);
            border: 3px solid #22C55E;
            border-radius: 24px;
            padding: 16px 20px;
            text-align: center;
            margin: 8px 0 14px 0;
            box-shadow: 0 8px 22px rgba(34, 197, 94, 0.18);
        }
        .feier-icons {
            font-size: 2.2em;
            letter-spacing: 0.15em;
            display: inline-block;
            animation: bounceStar 0.9s infinite ease-in-out;
            margin-bottom: 4px;
        }
        .feier-title {
            font-size: 1.25em;
            font-weight: 900;
            color: #14532D;
            margin-bottom: 4px;
        }
        .feier-sub {
            font-size: 1em;
            color: #1E293B;
            font-weight: 700;
        }
    </style>
""", unsafe_allow_html=True)

# --- SEITENLEISTE: ELTERN-LOGIN ---
with st.sidebar:
    st.title("🦉 Wörter-Schatz")
    st.caption("Lernwörter-Trainer · 2. Klasse")
    st.divider()
    st.subheader("🔒 Eltern-Bereich")
    pw = st.text_input("Eltern-Passwort", type="password", placeholder="Passwort eingeben")
    is_eltern = (pw == ELTERN_PASSWORT)
    if is_eltern:
        st.success("Eltern-Modus aktiv")
    else:
        st.caption("Für neue Wörter hier das Eltern-Passwort eingeben.")

# --- KOPFZEILE MIT EULEN-MASKOTTCHEN ---
kind_name = html.escape(str(data.get("kind_name", "Lern-Profi")))
st.markdown(f"""
    <div class="hero-card">
        <svg width="64" height="64" viewBox="0 0 80 80" fill="none" xmlns="http://www.w3.org/2000/svg" style="flex-shrink:0;">
            <circle cx="40" cy="40" r="38" fill="#FEF3C7" stroke="#F59E0B" stroke-width="3"/>
            <ellipse cx="40" cy="46" rx="22" ry="24" fill="#92400E"/>
            <ellipse cx="40" cy="50" rx="15" ry="17" fill="#FDE68A"/>
            <path d="M22 25L27 33L33 27Z" fill="#92400E"/>
            <path d="M58 25L53 33L47 27Z" fill="#92400E"/>
            <circle cx="32" cy="38" r="8.5" fill="#FFFFFF" stroke="#78350F" stroke-width="2"/>
            <circle cx="48" cy="38" r="8.5" fill="#FFFFFF" stroke="#78350F" stroke-width="2"/>
            <circle cx="33" cy="38" r="4" fill="#1E293B"/>
            <circle cx="47" cy="38" r="4" fill="#1E293B"/>
            <circle cx="34.5" cy="36.5" r="1.5" fill="#FFFFFF"/>
            <circle cx="48.5" cy="36.5" r="1.5" fill="#FFFFFF"/>
            <path d="M36 44L44 44L40 50Z" fill="#F59E0B"/>
            <path d="M28 68L33 64L36 68" stroke="#F59E0B" stroke-width="3" stroke-linecap="round"/>
            <path d="M44 68L47 64L52 68" stroke="#F59E0B" stroke-width="3" stroke-linecap="round"/>
        </svg>
        <div>
            <div class="hero-title">Wörter-Schatz</div>
            <div class="hero-sub">Hallo <b>{kind_name}</b>! Eule Ollie liest dir deine Wörter vor.</div>
        </div>
    </div>
""", unsafe_allow_html=True)

# --- TABS ---
if is_eltern:
    tab_ueben, tab_eltern = st.tabs(["✏️ Wörter üben", "⚙️ Wörterliste (Eltern)"])
else:
    tab_ueben = st.container()
    tab_eltern = None

# ==============================================================================
# 1. KINDER-ANSICHT: SPIELERISCHE KARTEIKARTE
# ==============================================================================
with tab_ueben:
    if st.session_state.pop("feier_trigger", False):
        st.balloons()

    woerter_liste = data.get("woerter", [])
    gesamt_anzahl = len(woerter_liste)
    gelernt_anzahl = sum(1 for w in woerter_liste if w.get("fach", 1) >= 3)
    sterne_gesamt = sum(w.get("richtig", 0) for w in woerter_liste)

    # Sternen-Pfad mit einzelnen Stern-Plätzen für jedes Wort
    slots_html = []
    for idx_w, w in enumerate(woerter_liste, start=1):
        fach = w.get("fach", 1)
        if fach >= 3:
            slots_html.append('<span class="star-slot slot-done" title="Gelernt!">⭐</span>')
        elif fach == 2:
            slots_html.append('<span class="star-slot slot-mid" title="Fast geschafft!">🌱</span>')
        else:
            slots_html.append(f'<span class="star-slot slot-todo">{idx_w}</span>')

    st.markdown(f"""
        <div class="treasure-bar">
            <div class="treasure-top">
                <span>🏆 Dein Sternen-Schatz: <b>{gelernt_anzahl} von {gesamt_anzahl}</b></span>
                <span>⭐ Gesammelte Sterne: <b>{sterne_gesamt}</b></span>
            </div>
            <div class="star-track">{"".join(slots_html)}</div>
        </div>
    """, unsafe_allow_html=True)

    # Rückmeldung / Feier-Banner anzeigen
    fb = st.session_state.get("letztes_feedback")
    if fb:
        if fb[0] == "star":
            render_feier_banner(fb[1], ist_stern=True)
        elif fb[0] == "ok":
            render_feier_banner(fb[1], ist_stern=False)
        elif fb[0] == "wrong":
            _, richtiges_w, getipptes_w, nur_gk = fb
            u_html, t_html = vergleiche_wort_html(getipptes_w, richtiges_w)
            hinweis = (
                "Fast geschafft! Achte auf <b>Groß- und Kleinschreibung</b>:"
                if nur_gk else
                "Schau dir die Buchstaben genau an – beim nächsten Mal klappt es!"
            )
            st.markdown(f"""
                <div style="background:#FFF1F2;border:2.5px solid #FDA4AF;border-radius:20px;padding:14px 18px;margin:8px 0 14px 0;">
                    <div style="font-size:1.05em;color:#9F1239;font-weight:700;margin-bottom:8px;">🦉 {hinweis}</div>
                    <div style="font-size:1.3em;margin-bottom:4px;">Dein Wort: &nbsp; {u_html}</div>
                    <div style="font-size:1.3em;">Richtig: &nbsp; {t_html}</div>
                </div>
            """, unsafe_allow_html=True)

    if gesamt_anzahl == 0:
        st.info("Noch keine Wörter vorhanden. Bitte oben links (>) im Eltern-Bereich Wörter eintragen.")
    elif gelernt_anzahl == gesamt_anzahl:
        st.balloons()
        st.markdown("""
            <div class="karte-header">
                <div style="font-size:3em;margin-bottom:6px;">🏆👑🎉</div>
                <h2 style="color:#15803d;margin-bottom:6px;">Schatztruhe voll! Alle Wörter geschafft!</h2>
                <p style="font-size:1.1em;color:#334155;margin:0;">Du hast alle Lernwörter zweimal fehlerfrei geschrieben.</p>
            </div>
        """, unsafe_allow_html=True)
        if st.button("🔄 Alle Wörter nochmal üben", type="primary", use_container_width=True):
            for w in data["woerter"]:
                w["fach"] = 1
            speichere_daten(data)
            st.session_state["aktuelles_wort"] = waehle_naechstes_wort(data["woerter"])
            st.session_state["letztes_feedback"] = None
            st.session_state["eingabe_version"] = st.session_state.get("eingabe_version", 0) + 1
            st.rerun()
    else:
        offene_woerter = {w["wort"]: w for w in woerter_liste if w.get("fach", 1) < 3}
        if st.session_state.get("aktuelles_wort") not in offene_woerter:
            st.session_state["aktuelles_wort"] = waehle_naechstes_wort(woerter_liste)
            st.session_state["letztes_feedback"] = None

        ziel_wort = st.session_state["aktuelles_wort"]
        wort_obj = offene_woerter[ziel_wort]
        fach_nr = wort_obj.get("fach", 1)
        fach_text = "✨ Neues Wort · Stufe 1" if fach_nr == 1 else "🌱 Fast geschafft · noch 1× richtig bis zum ⭐"

        st.markdown(f"""
            <div class="karte-header">
                <div class="fach-pill">{fach_text}</div>
                <div class="karte-prompt">
                    Drücke auf <b>Wort anhören</b> und schreibe das Wort auf:
                </div>
            </div>
        """, unsafe_allow_html=True)

        trigger_id = st.session_state.get("eingabe_version", 0)
        render_sprachausgabe_widget(ziel_wort, wort_obj.get("satz", ""))

        input_key = f"wort_eingabe_{trigger_id}"
        with st.form(key=f"form_{trigger_id}", clear_on_submit=False, border=False):
            eingabe = st.text_input(
                "Wort eintippen",
                key=input_key,
                placeholder="Hier schreiben...",
                label_visibility="collapsed"
            )
            b_col1, b_col2 = st.columns([2.2, 1])
            pruefen = b_col1.form_submit_button("✅ Fertig! Prüfen", type="primary", use_container_width=True)
            ueberspringen = b_col2.form_submit_button("⏭️ Weiter", use_container_width=True)

        if ueberspringen:
            st.session_state["aktuelles_wort"] = waehle_naechstes_wort(woerter_liste, bisheriges_wort=ziel_wort)
            st.session_state["letztes_feedback"] = None
            st.session_state["eingabe_version"] = trigger_id + 1
            st.rerun()

        if pruefen:
            bereinigt = eingabe.strip()
            if not bereinigt:
                st.warning("Bitte tippe zuerst das Wort in das Feld ein!")
            else:
                wort_obj["versuche"] = wort_obj.get("versuche", 0) + 1
                gross_klein = data.get("gross_klein_pruefen", True)
                ist_richtig = (bereinigt == ziel_wort) if gross_klein else (bereinigt.lower() == ziel_wort.lower())

                if ist_richtig:
                    wort_obj["richtig"] = wort_obj.get("richtig", 0) + 1
                    neues_fach = min(3, wort_obj.get("fach", 1) + 1)
                    wort_obj["fach"] = neues_fach
                    speichere_daten(data)

                    if neues_fach == 3:
                        st.session_state["letztes_feedback"] = ("star", ziel_wort, "")
                    else:
                        st.session_state["letztes_feedback"] = ("ok", ziel_wort, "")

                    st.session_state["feier_trigger"] = True
                    st.session_state["aktuelles_wort"] = waehle_naechstes_wort(woerter_liste, bisheriges_wort=ziel_wort)
                    st.session_state["eingabe_version"] = trigger_id + 1
                    st.rerun()
                else:
                    wort_obj["fach"] = 1
                    speichere_daten(data)
                    nur_gross_klein_falsch = (bereinigt.lower() == ziel_wort.lower())
                    st.session_state["letztes_feedback"] = ("wrong", ziel_wort, bereinigt, nur_gross_klein_falsch)
                    st.session_state["eingabe_version"] = trigger_id + 1
                    st.rerun()

# ==============================================================================
# 2. ELTERN-BEREICH: OHNE STRG+ENTER DIREKT ÜBERNEHMEN
# ==============================================================================
if is_eltern and tab_eltern is not None:
    with tab_eltern:
        st.subheader("👩‍👧 Einstellungen & Lernwörter")

        if not HAS_GTTS:
            st.info("Tipp für noch bessere Sprachqualität: Schreibe in deine `requirements.txt` auf GitHub in die zweite Zeile `gTTS`.")

        neuer_name = st.text_input("Name des Kindes", value=data.get("kind_name", "Lern-Profi"))
        if neuer_name != data.get("kind_name"):
            data["kind_name"] = neuer_name
            speichere_daten(data)

        gk_check = st.checkbox(
            "Groß- und Kleinschreibung streng prüfen",
            value=bool(data.get("gross_klein_pruefen", True))
        )
        if gk_check != data.get("gross_klein_pruefen", True):
            data["gross_klein_pruefen"] = gk_check
            speichere_daten(data)

        st.divider()
        st.markdown("#### ➕ Neue Lernwörter eintragen")
        st.caption("Ein Wort pro Zeile eintragen und direkt auf einen der beiden Knöpfe klicken.")

        with st.form("eltern_woerter_form", clear_on_submit=True, border=False):
            neue_woerter_text = st.text_area(
                "Neue Wörter",
                height=130,
                placeholder="bringen\nwann\nbrav\nzählen\nwieder\nträumen",
                label_visibility="collapsed"
            )
            col_add1, col_add2 = st.columns(2)
            btn_add = col_add1.form_submit_button("➕ Hinzufügen", type="primary", use_container_width=True)
            btn_replace = col_add2.form_submit_button("🗑️ Alte Liste ersetzen", use_container_width=True)

        if btn_add:
            zeilen = [z.strip() for z in neue_woerter_text.splitlines() if z.strip()]
            if not zeilen:
                st.warning("Bitte schreibe zuerst mindestens ein Wort in das Feld.")
            else:
                vorhandene = {w["wort"] for w in data["woerter"]}
                hinzugefuegt = 0
                for z in zeilen:
                    if "|" in z:
                        w_teil, s_teil = z.split("|", 1)
                        w_teil, s_teil = w_teil.strip(), s_teil.strip()
                    else:
                        w_teil, s_teil = z.strip(), ""
                    if w_teil and w_teil not in vorhandene:
                        data["woerter"].append({
                            "wort": w_teil,
                            "satz": s_teil,
                            "fach": 1,
                            "richtig": 0,
                            "versuche": 0
                        })
                        vorhandene.add(w_teil)
                        hinzugefuegt += 1
                speichere_daten(data)
                st.success(f"{hinzugefuegt} Wort/Wörter hinzugefügt!")
                st.rerun()

        if btn_replace:
            zeilen = [z.strip() for z in neue_woerter_text.splitlines() if z.strip()]
            if not zeilen:
                st.warning("Bitte schreibe zuerst mindestens ein Wort in das Feld.")
            else:
                neue_liste = []
                for z in zeilen:
                    if "|" in z:
                        w_teil, s_teil = z.split("|", 1)
                        w_teil, s_teil = w_teil.strip(), s_teil.strip()
                    else:
                        w_teil, s_teil = z.strip(), ""
                    if w_teil:
                        neue_liste.append({
                            "wort": w_teil,
                            "satz": s_teil,
                            "fach": 1,
                            "richtig": 0,
                            "versuche": 0
                        })
                data["woerter"] = neue_liste
                speichere_daten(data)
                st.session_state["aktuelles_wort"] = None
                st.session_state["letztes_feedback"] = None
                st.success("Alte Liste durch eure neuen Wörter ersetzt!")
                st.rerun()

        st.divider()
        st.markdown("#### 📋 Aktuelle Wörterliste")

        if data["woerter"]:
            for idx, w in enumerate(data["woerter"]):
                c1, c2, c3, c4 = st.columns([2.2, 3, 1.3, 0.6])
                c1.markdown(f"**{w['wort']}**")
                c2.caption(w.get("satz") or "—")
                fach_label = {1: "📝 Fach 1", 2: "🌱 Fach 2", 3: "⭐ Gelernt"}.get(w.get("fach", 1), "📝 Fach 1")
                c3.caption(fach_label)
                if c4.button("✖️", key=f"del_{idx}", help="Löschen"):
                    data["woerter"].pop(idx)
                    speichere_daten(data)
                    st.rerun()

            st.write("")
            c_act1, c_act2 = st.columns(2)
            if c_act1.button("🔄 Fortschritt zurücksetzen", use_container_width=True):
                for w in data["woerter"]:
                    w["fach"] = 1
                    w["richtig"] = 0
                    w["versuche"] = 0
                speichere_daten(data)
                st.session_state["aktuelles_wort"] = None
                st.session_state["letztes_feedback"] = None
                st.rerun()

            json_backup = json.dumps(data, indent=2, ensure_ascii=False)
            c_act2.download_button(
                "📥 Liste sichern (.json)",
                data=json_backup,
                file_name=f"lernwoerter_{datetime.now().strftime('%Y-%m-%d')}.json",
                mime="application/json",
                use_container_width=True
            )

            upload_backup = st.file_uploader("📂 Gesicherte Liste laden (.json)", type=["json"])
            if upload_backup is not None:
                uid = f"{upload_backup.name}_{upload_backup.size}"
                if st.session_state.get("last_lw_upload") != uid:
                    try:
                        geladen = json.load(upload_backup)
                        neu = DEFAULT_STATE.copy()
                        neu.update(geladen)
                        st.session_state["lern_data"] = neu
                        speichere_daten(neu)
                        st.session_state["last_lw_upload"] = uid
                        st.session_state["aktuelles_wort"] = None
                        st.rerun()
                    except Exception as e:
                        st.error(f"Fehler beim Laden: {e}")
