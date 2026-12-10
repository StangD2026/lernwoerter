import streamlit as st
import streamlit.components.v1 as components
import json
import os
import random
import html
import difflib
from datetime import datetime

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
            user_parts.append(f"<span style='color:#15803d;font-weight:700;'>{u_seg}</span>")
            target_parts.append(f"<span style='color:#15803d;font-weight:700;'>{t_seg}</span>")
        elif tag == "replace":
            user_parts.append(f"<span style='background:#fee2e2;color:#b91c1c;padding:1px 5px;border-radius:6px;text-decoration:line-through;'>{u_seg}</span>")
            target_parts.append(f"<span style='background:#fef3c7;color:#b45309;padding:1px 5px;border-radius:6px;font-weight:800;'>{t_seg}</span>")
        elif tag == "delete":
            user_parts.append(f"<span style='background:#fee2e2;color:#b91c1c;padding:1px 5px;border-radius:6px;text-decoration:line-through;'>{u_seg}</span>")
        elif tag == "insert":
            target_parts.append(f"<span style='background:#fef3c7;color:#b45309;padding:1px 5px;border-radius:6px;font-weight:800;'>{t_seg}</span>")
    return "".join(user_parts), "".join(target_parts)

def render_sprachausgabe_widget(wort: str, satz: str):
    wort_js = json.dumps(wort)
    satz_js = json.dumps(satz or "")
    has_satz = bool(satz and satz.strip())

    satz_button_html = ""
    if has_satz:
        satz_button_html = """
        <button class="tts-btn btn-sentence" onclick="speakClear(SATZ_TEXT, 0.88, false)">
            <span>💬</span>
            <span>Beispielsatz</span>
        </button>
        """

    html_code = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <style>
        body {{
            margin: 0;
            padding: 2px 0;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: transparent;
            display: flex;
            flex-direction: column;
            align-items: center;
        }}
        .btn-row {{
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            justify-content: center;
            width: 100%;
        }}
        .tts-btn {{
            border: none;
            border-radius: 16px;
            padding: 13px 20px;
            font-size: 17px;
            font-weight: 700;
            cursor: pointer;
            display: inline-flex;
            align-items: center;
            gap: 8px;
            box-shadow: 0 3px 10px rgba(0, 0, 0, 0.09);
            transition: transform 0.1s ease;
            -webkit-tap-highlight-color: transparent;
        }}
        .tts-btn:active {{
            transform: scale(0.96);
        }}
        .btn-normal {{
            background: #2563EB;
            color: #FFFFFF;
        }}
        .btn-slow {{
            background: #0D9488;
            color: #FFFFFF;
        }}
        .btn-sentence {{
            background: #F59E0B;
            color: #FFFFFF;
        }}
        .status-hint {{
            margin-top: 6px;
            font-size: 12px;
            color: #64748B;
            min-height: 16px;
            text-align: center;
        }}
    </style>
    </head>
    <body>
        <div class="btn-row">
            <button class="tts-btn btn-normal" onclick="speakClear(WORT_TEXT, 0.85, false)">
                <span>🔊</span>
                <span>Wort vorlesen</span>
            </button>
            <button class="tts-btn btn-slow" onclick="speakClear(WORT_TEXT, 0.72, true)">
                <span>🐢</span>
                <span>Deutlich &amp; langsam</span>
            </button>
            {satz_button_html}
        </div>
        <div class="status-hint" id="tts-status"></div>

        <script>
            const WORT_TEXT = {wort_js};
            const SATZ_TEXT = {satz_js};
            let selectedGermanVoice = null;

            function pickBestGermanVoice() {{
                if (!("speechSynthesis" in window)) return null;
                const voices = window.speechSynthesis.getVoices();
                if (!voices || voices.length === 0) return null;

                const deVoices = voices.filter(v =>
                    v.lang && (v.lang.toLowerCase().startsWith("de"))
                );
                if (deVoices.length === 0) return null;

                // Natürliche deutsche Stimmen bevorzugen (Apple Siri/Anna/Helena, Google Deutsch, Microsoft Katja/Hedda/Stefan)
                const preferredNames = [
                    "anna", "helena", "petra", "markus", "viktor",
                    "google deutsch", "katja", "hedda", "stefan", "conrad", "amala"
                ];
                for (const pref of preferredNames) {{
                    const match = deVoices.find(v => v.name.toLowerCase().includes(pref));
                    if (match) {{
                        selectedGermanVoice = match;
                        return match;
                    }}
                }}
                const exactDe = deVoices.find(v => v.lang.toLowerCase() === "de-de") || deVoices[0];
                selectedGermanVoice = exactDe;
                return exactDe;
            }}

            function speakClear(rawText, rate, withIntro, retryCount = 0) {{
                if (!("speechSynthesis" in window)) {{
                    document.getElementById("tts-status").innerText = "Sprachausgabe wird nicht unterstützt.";
                    return;
                }}

                const voice = selectedGermanVoice || pickBestGermanVoice();
                if (!voice && retryCount < 6) {{
                    setTimeout(() => speakClear(rawText, rate, withIntro, retryCount + 1), 120);
                    return;
                }}

                window.speechSynthesis.cancel();

                // Stummer Vorlauf weckt Lautsprecher auf, damit der erste Buchstabe nicht verschluckt wird
                const warmup = new SpeechSynthesisUtterance(" ");
                warmup.lang = "de-DE";
                warmup.volume = 0;
                if (voice) warmup.voice = voice;

                const spokenText = withIntro
                    ? ("Das Wort heißt: ... " + rawText + ".")
                    : (rawText + ".");

                const utter = new SpeechSynthesisUtterance(spokenText);
                utter.lang = "de-DE";
                utter.rate = rate;
                utter.pitch = 1.0;
                utter.volume = 1.0;
                if (voice) {{
                    utter.voice = voice;
                }}

                utter.onstart = () => {{
                    const vLabel = voice ? (" (" + voice.name + ")") : "";
                    document.getElementById("tts-status").innerText = "🗣️ Ich spreche" + vLabel + " ...";
                }};
                utter.onend = () => {{
                    document.getElementById("tts-status").innerText = "";
                }};
                utter.onerror = () => {{
                    document.getElementById("tts-status").innerText = "Bitte nochmal auf Vorlesen tippen.";
                }};

                window.speechSynthesis.speak(warmup);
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

            if ("speechSynthesis" in window) {{
                window.speechSynthesis.onvoiceschanged = pickBestGermanVoice;
                pickBestGermanVoice();
            }}

            disableParentAutocorrect();
            setTimeout(disableParentAutocorrect, 250);
        </script>
    </body>
    </html>
    """
    components.html(html_code, height=82)

def render_feier_banner(wort: str, ist_stern: bool):
    titel = (
        f"🌟 WAHNSINN! „{html.escape(wort)}“ ist im Sternen-Fach!"
        if ist_stern else
        f"🎉 SUPER GEMACHT! „{html.escape(wort)}“ ist goldrichtig!"
    )
    untertitel = (
        "Du hast dieses Wort zweimal fehlerfrei geschrieben! Hier kommt das nächste Wort:"
        if ist_stern else
        "Klasse! Noch einmal richtig, dann bekommst du den Stern! Weiter geht's:"
    )
    st.markdown(f"""
        <style>
            @keyframes popIn {{
                0% {{ transform: scale(0.85); opacity: 0; }}
                70% {{ transform: scale(1.03); opacity: 1; }}
                100% {{ transform: scale(1.0); opacity: 1; }}
            }}
            @keyframes bounceStar {{
                0%, 100% {{ transform: translateY(0) rotate(0deg); }}
                50% {{ transform: translateY(-6px) rotate(8deg); }}
            }}
            .feier-box {{
                animation: popIn 0.45s ease-out;
                background: linear-gradient(135deg, #DCFCE7 0%, #FEF9C3 50%, #DBEAFE 100%);
                border: 2.5px solid #22C55E;
                border-radius: 20px;
                padding: 16px 20px;
                text-align: center;
                margin: 10px 0 14px 0;
                box-shadow: 0 8px 22px rgba(34, 197, 94, 0.18);
            }}
            .feier-icons {{
                font-size: 2.1em;
                letter-spacing: 0.15em;
                display: inline-block;
                animation: bounceStar 0.9s infinite ease-in-out;
                margin-bottom: 4px;
            }}
            .feier-title {{
                font-size: 1.25em;
                font-weight: 800;
                color: #14532D;
                margin-bottom: 4px;
            }}
            .feier-sub {{
                font-size: 0.98em;
                color: #1E293B;
                font-weight: 500;
            }}
        </style>
        <div class="feier-box">
            <div class="feier-icons">🏆 🎉 ⭐ 🥳 🏆</div>
            <div class="feier-title">{titel}</div>
            <div class="feier-sub">{untertitel}</div>
        </div>
    """, unsafe_allow_html=True)

# --- STYLING FÜR AUFGERÄUMTE KARTEIKARTEN-ANSICHT ---
st.markdown("""
    <style>
        header[data-testid="stHeader"] {
            background: transparent;
        }
        .block-container {
            padding-top: 2rem !important;
            padding-bottom: 2rem !important;
            max-width: 680px !important;
        }
        .main-banner {
            text-align: center;
            margin-bottom: 14px;
        }
        .main-title {
            font-size: 2.3em;
            font-weight: 800;
            color: #1E3A8A;
            line-height: 1.15;
        }
        .main-sub {
            font-size: 1.05em;
            color: #64748B;
            margin-top: 4px;
        }
        .progress-bar-wrap {
            background: #F8FAFC;
            border: 1px solid #E2E8F0;
            border-radius: 14px;
            padding: 10px 16px;
            margin-bottom: 16px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-size: 0.95em;
            color: #334155;
            font-weight: 600;
        }
        .karte-header {
            background: linear-gradient(180deg, #FFFDF7 0%, #FEF9E7 100%);
            border: 2px solid #F59E0B;
            border-radius: 20px;
            padding: 16px 20px 14px 20px;
            text-align: center;
            margin-bottom: 12px;
        }
        .fach-pill {
            display: inline-block;
            background: #FEF3C7;
            color: #92400E;
            font-weight: 700;
            font-size: 0.88em;
            padding: 4px 12px;
            border-radius: 999px;
            border: 1px solid #FCD34D;
            margin-bottom: 6px;
        }
        /* Eingabefeld NUR im Hauptbereich groß & zentriert */
        section[data-testid="stMain"] div[data-testid="stTextInput"] input {
            font-size: 26px !important;
            font-weight: 700 !important;
            text-align: center !important;
            letter-spacing: 0.05em !important;
            padding: 14px 16px !important;
            border-radius: 16px !important;
            border: 2.5px solid #3B82F6 !important;
            background-color: #FFFFFF !important;
            color: #0F172A !important;
        }
        section[data-testid="stMain"] div[data-testid="stTextInput"] input:focus {
            border-color: #1D4ED8 !important;
            box-shadow: 0 0 0 4px rgba(59, 130, 246, 0.18) !important;
        }
        /* Seitenleisten-Passwortfeld kompakt halten */
        section[data-testid="stSidebar"] div[data-testid="stTextInput"] input {
            font-size: 15px !important;
            text-align: left !important;
            padding: 8px 12px !important;
        }
        /* Primäre Buttons freundlich grün */
        section[data-testid="stMain"] button[kind="primaryFormSubmit"],
        section[data-testid="stMain"] button[kind="primary"] {
            background-color: #16A34A !important;
            border-color: #16A34A !important;
            color: #FFFFFF !important;
            font-size: 17px !important;
            font-weight: 700 !important;
            border-radius: 14px !important;
            padding: 0.55rem 1rem !important;
        }
        section[data-testid="stMain"] button[kind="primaryFormSubmit"]:hover,
        section[data-testid="stMain"] button[kind="primary"]:hover {
            background-color: #15803D !important;
            border-color: #15803D !important;
        }
        section[data-testid="stMain"] button[kind="secondaryFormSubmit"],
        section[data-testid="stMain"] button[kind="secondary"] {
            border-radius: 14px !important;
            font-size: 15px !important;
            padding: 0.55rem 1rem !important;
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

# --- KOPFZEILE ---
kind_name = html.escape(str(data.get("kind_name", "Lern-Profi")))
st.markdown(f"""
    <div class="main-banner">
        <div class="main-title">🦉 Wörter-Schatz</div>
        <div class="main-sub">Hallo <b>{kind_name}</b>! Hör gut zu und schreibe das Wort auf.</div>
    </div>
""", unsafe_allow_html=True)

# --- TABS ---
if is_eltern:
    tab_ueben, tab_eltern = st.tabs(["✏️ Wörter üben", "⚙️ Wörterliste (Eltern)"])
else:
    tab_ueben = st.container()
    tab_eltern = None

# ==============================================================================
# 1. KINDER-ANSICHT: RUHIGE KARTEIKARTE + FEIER-ANIMATION
# ==============================================================================
with tab_ueben:
    # Feier-Animation auslösen, wenn das letzte Wort richtig war
    if st.session_state.pop("feier_trigger", False):
        st.balloons()

    woerter_liste = data.get("woerter", [])
    gesamt_anzahl = len(woerter_liste)
    gelernt_anzahl = sum(1 for w in woerter_liste if w.get("fach", 1) >= 3)
    sterne_gesamt = sum(w.get("richtig", 0) for w in woerter_liste)

    st.markdown(f"""
        <div class="progress-bar-wrap">
            <span>📚 Gelernt: <b>{gelernt_anzahl} von {gesamt_anzahl}</b> Wörtern</span>
            <span>⭐ Sterne: <b>{sterne_gesamt}</b></span>
        </div>
    """, unsafe_allow_html=True)

    if gesamt_anzahl > 0:
        st.progress(gelernt_anzahl / gesamt_anzahl)

    # Rückmeldung / Feier-Banner vom letzten Versuch direkt sichtbar anzeigen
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
                "Fast! Achte auf <b>Groß- und Kleinschreibung</b>:"
                if nur_gk else
                "Vergleiche die Buchstaben und versuche es gleich nochmal:"
            )
            st.markdown(f"""
                <div style="background:#FFF1F2;border:2px solid #FDA4AF;border-radius:16px;padding:14px 18px;margin:8px 0 14px 0;">
                    <div style="font-size:1em;color:#9F1239;margin-bottom:8px;">💡 {hinweis}</div>
                    <div style="font-size:1.25em;margin-bottom:4px;">Deine Schreibweise: &nbsp; {u_html}</div>
                    <div style="font-size:1.25em;">Richtig: &nbsp; {t_html}</div>
                </div>
            """, unsafe_allow_html=True)

    if gesamt_anzahl == 0:
        st.info("Noch keine Wörter vorhanden. Bitte oben links (>) im Eltern-Bereich Wörter eintragen.")
    elif gelernt_anzahl == gesamt_anzahl:
        st.balloons()
        st.markdown("""
            <div class="karte-header">
                <h2 style="color:#15803d;margin-bottom:6px;">🎉 Alle Wörter geschafft!</h2>
                <p style="font-size:1.05em;color:#334155;margin:0;">Du hast alle Lernwörter zweimal fehlerfrei geschrieben.</p>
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
        fach_text = "✨ Neues Wort" if fach_nr == 1 else "🌱 Fast geschafft · noch 1× richtig"

        st.markdown(f"""
            <div class="karte-header">
                <div class="fach-pill">{fach_text}</div>
                <div style="font-size:1.05em;color:#334155;font-weight:600;">
                    Tippe auf <b>Wort vorlesen</b> und schreibe das Wort in das Feld:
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
                placeholder="Wort hier eintippen...",
                label_visibility="collapsed"
            )
            b_col1, b_col2 = st.columns([2, 1])
            pruefen = b_col1.form_submit_button("✅ Prüfen", type="primary", use_container_width=True)
            ueberspringen = b_col2.form_submit_button("⏭️ Weiter", use_container_width=True)

        if ueberspringen:
            st.session_state["aktuelles_wort"] = waehle_naechstes_wort(woerter_liste, bisheriges_wort=ziel_wort)
            st.session_state["letztes_feedback"] = None
            st.session_state["eingabe_version"] = trigger_id + 1
            st.rerun()

        if pruefen:
            bereinigt = eingabe.strip()
            if not bereinigt:
                st.warning("Bitte tippe zuerst das Wort ein!")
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
        st.caption("Ein Wort pro Zeile eintragen und direkt auf einen der beiden Knöpfe klicken (kein Strg+Enter nötig).")

        # Formular verhindert "Press Ctrl+Enter to apply" und übergibt den Text sofort beim Klick!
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
