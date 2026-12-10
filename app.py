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
    layout="wide",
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
    # Nur Wörter aus Fach 1 und Fach 2 üben (Fach 3 = Gelernt!)
    offene = [w for w in woerter if w.get("fach", 1) < 3]
    if not offene:
        return None
    # Fach 1 (neue/schwierige Wörter) doppelt gewichten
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

def render_sprachausgabe_widget(wort: str, satz: str, auto_play: bool, trigger_id: int):
    wort_js = json.dumps(wort)
    satz_js = json.dumps(satz or "")
    auto_js = "true" if auto_play else "false"
    has_satz = bool(satz and satz.strip())

    satz_button_html = ""
    if has_satz:
        satz_button_html = """
        <button class="tts-btn btn-sentence" onclick="speakText(SATZ_TEXT, 0.90)">
            <span class="btn-icon">💬</span>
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
            padding: 4px 0;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: transparent;
            display: flex;
            flex-direction: column;
            align-items: center;
        }}
        .btn-row {{
            display: flex;
            flex-wrap: wrap;
            gap: 14px;
            justify-content: center;
            width: 100%;
        }}
        .tts-btn {{
            border: none;
            border-radius: 18px;
            padding: 15px 26px;
            font-size: 19px;
            font-weight: 700;
            cursor: pointer;
            display: inline-flex;
            align-items: center;
            gap: 10px;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.10);
            transition: transform 0.1s ease, box-shadow 0.1s ease;
            -webkit-tap-highlight-color: transparent;
        }}
        .tts-btn:active {{
            transform: scale(0.96);
            box-shadow: 0 2px 6px rgba(0, 0, 0, 0.12);
        }}
        .btn-normal {{
            background: linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%);
            color: #FFFFFF;
        }}
        .btn-slow {{
            background: linear-gradient(135deg, #0D9488 0%, #0F766E 100%);
            color: #FFFFFF;
        }}
        .btn-sentence {{
            background: linear-gradient(135deg, #F59E0B 0%, #D97706 100%);
            color: #FFFFFF;
        }}
        .btn-icon {{
            font-size: 24px;
        }}
        .status-hint {{
            margin-top: 8px;
            font-size: 13px;
            color: #64748B;
            min-height: 18px;
        }}
    </style>
    </head>
    <body>
        <div class="btn-row">
            <button class="tts-btn btn-normal" onclick="speakText(WORT_TEXT, 0.90)">
                <span class="btn-icon">🔊</span>
                <span>Wort vorlesen</span>
            </button>
            <button class="tts-btn btn-slow" onclick="speakText(WORT_TEXT, 0.58)">
                <span class="btn-icon">🐢</span>
                <span>Langsam vorlesen</span>
            </button>
            {satz_button_html}
        </div>
        <div class="status-hint" id="tts-status">Tippe auf einen Knopf, um das Wort zu hören.</div>

        <script>
            const WORT_TEXT = {wort_js};
            const SATZ_TEXT = {satz_js};
            const AUTO_PLAY = {auto_js};
            const TRIGGER_ID = {trigger_id};

            function getGermanVoice() {{
                const voices = window.speechSynthesis.getVoices();
                if (!voices || voices.length === 0) return null;
                return (
                    voices.find(v => v.lang === "de-DE" && (v.name.includes("Anna") || v.name.includes("Helena") || v.name.includes("Siri"))) ||
                    voices.find(v => v.lang === "de-DE") ||
                    voices.find(v => v.lang && v.lang.toLowerCase().startsWith("de"))
                );
            }}

            function speakText(text, rate) {{
                if (!("speechSynthesis" in window)) {{
                    document.getElementById("tts-status").innerText = "Sprachausgabe wird von diesem Browser nicht unterstützt.";
                    return;
                }}
                window.speechSynthesis.cancel();
                const utter = new SpeechSynthesisUtterance(text);
                utter.lang = "de-DE";
                utter.rate = rate;
                utter.pitch = 1.02;
                const voice = getGermanVoice();
                if (voice) {{
                    utter.voice = voice;
                }}
                utter.onstart = () => {{
                    document.getElementById("tts-status").innerText = "🗣️ Ich spreche...";
                }};
                utter.onend = () => {{
                    document.getElementById("tts-status").innerText = "Tippe zum Wiederholen erneut auf einen Knopf.";
                }};
                window.speechSynthesis.speak(utter);
            }}

            // iPad-Tastatur: Autokorrektur & Wortvorschläge im Eingabefeld deaktivieren
            function disableParentAutocorrect() {{
                try {{
                    const inputs = window.parent.document.querySelectorAll('input[type="text"]');
                    inputs.forEach(inp => {{
                        inp.setAttribute("autocomplete", "off");
                        inp.setAttribute("autocorrect", "off");
                        inp.setAttribute("autocapitalize", "none");
                        inp.setAttribute("spellcheck", "false");
                    }});
                }} catch (e) {{}}
            }}

            if ("speechSynthesis" in window) {{
                window.speechSynthesis.onvoiceschanged = getGermanVoice;
                getGermanVoice();
            }}

            disableParentAutocorrect();
            setTimeout(disableParentAutocorrect, 250);

            if (AUTO_PLAY) {{
                setTimeout(() => speakText(WORT_TEXT, 0.90), 300);
            }}
        </script>
    </body>
    </html>
    """
    height = 105 if has_satz else 95
    components.html(html_code, height=height)

# --- STYLING FÜR KINDGERECHTE IPAD-ANSICHT ---
st.markdown("""
    <style>
        .main-banner {
            text-align: center;
            padding: 12px 16px 6px 16px;
        }
        .main-title {
            font-size: clamp(2.1em, 4.5vw, 3.1em);
            font-weight: 800;
            color: #1E3A8A;
            margin-bottom: 2px;
        }
        .main-sub {
            font-size: 1.15em;
            color: #475569;
            margin-bottom: 8px;
        }
        .karte-box {
            background: linear-gradient(180deg, #FFFDF7 0%, #FEF9E7 100%);
            border: 2.5px solid #F59E0B;
            border-radius: 22px;
            padding: 20px 24px 12px 24px;
            text-align: center;
            box-shadow: 0 6px 18px rgba(245, 158, 11, 0.12);
            margin-bottom: 14px;
        }
        .fach-pill {
            display: inline-block;
            background: #FEF3C7;
            color: #92400E;
            font-weight: 700;
            font-size: 0.95em;
            padding: 5px 14px;
            border-radius: 999px;
            border: 1px solid #FCD34D;
            margin-bottom: 8px;
        }
        /* Großes, gut lesbares Eingabefeld für Schulkinder auf dem iPad */
        div[data-testid="stTextInput"] input {
            font-size: 28px !important;
            font-weight: 700 !important;
            text-align: center !important;
            letter-spacing: 0.06em !important;
            padding: 16px 18px !important;
            border-radius: 16px !important;
            border: 2.5px solid #3B82F6 !important;
            background-color: #FFFFFF !important;
            color: #0F172A !important;
        }
        div[data-testid="stTextInput"] input:focus {
            border-color: #1D4ED8 !important;
            box-shadow: 0 0 0 4px rgba(59, 130, 246, 0.20) !important;
        }
    </style>
""", unsafe_allow_html=True)

# --- SEITENLEISTE: ELTERN-LOGIN ---
with st.sidebar:
    st.title("🦉 Wörter-Schatz")
    st.caption("Lernwörter-Trainer · 2. Klasse")
    st.divider()
    st.subheader("🔒 Eltern-Bereich")
    pw = st.text_input("Eltern-Passwort", type="password", placeholder="Passwort eingeben...")
    is_eltern = (pw == ELTERN_PASSWORT)
    if is_eltern:
        st.success("Eltern-Modus aktiv")
    else:
        st.info("Im Kinder-Modus wird nur geübt. Für neue Wörter oben das Eltern-Passwort eingeben.")

# --- KOPFZEILE ---
kind_name = html.escape(str(data.get("kind_name", "Lern-Profi")))
st.markdown(f"""
    <div class="main-banner">
        <div class="main-title">🦉 Wörter-Schatz</div>
        <div class="main-sub">Hallo <b>{kind_name}</b>! Hör genau zu und schreibe das Wort richtig auf.</div>
    </div>
""", unsafe_allow_html=True)

# --- TABS (KINDER-ÜBUNG vs. ELTERN-VERWALTUNG) ---
if is_eltern:
    tab_ueben, tab_eltern = st.tabs(["✏️ Wörter üben (Kinder-Ansicht)", "⚙️ Wörterliste & Einstellungen (Eltern)"])
else:
    tab_ueben = st.container()
    tab_eltern = None

# ==============================================================================
# 1. KINDER-ANSICHT: KARTEIKARTEN-DIKTAT
# ==============================================================================
with tab_ueben:
    woerter_liste = data.get("woerter", [])
    gesamt_anzahl = len(woerter_liste)
    gelernt_anzahl = sum(1 for w in woerter_liste if w.get("fach", 1) >= 3)
    fach2_anzahl = sum(1 for w in woerter_liste if w.get("fach", 1) == 2)
    fach1_anzahl = sum(1 for w in woerter_liste if w.get("fach", 1) == 1)

    # Fortschritt & Karteikasten-Übersicht
    c_prog1, c_prog2, c_prog3, c_prog4 = st.columns(4)
    c_prog1.metric("⭐ Gelernt (Fach 3)", f"{gelernt_anzahl} / {gesamt_anzahl}")
    c_prog2.metric("🌱 Fast geschafft (Fach 2)", f"{fach2_anzahl}")
    c_prog3.metric("📝 Noch üben (Fach 1)", f"{fach1_anzahl}")
    sterne_gesamt = sum(w.get("richtig", 0) for w in woerter_liste)
    c_prog4.metric("🏆 Gesammelte Sterne", f"{sterne_gesamt} ⭐")

    if gesamt_anzahl > 0:
        st.progress(gelernt_anzahl / gesamt_anzahl)

    st.write("")

    if gesamt_anzahl == 0:
        st.warning("Es sind noch keine Lernwörter eingetragen. Bitte im Eltern-Bereich Wörter hinzufügen.")
    elif gelernt_anzahl == gesamt_anzahl:
        st.balloons()
        st.markdown("""
            <div class="karte-box">
                <h2 style="color:#15803d;margin-bottom:8px;">🎉 Super gemacht! Alle Lernwörter sind im Sternen-Fach!</h2>
                <p style="font-size:1.15em;color:#334155;">Du hast alle Wörter zweimal fehlerfrei geschrieben.</p>
            </div>
        """, unsafe_allow_html=True)
        if st.button("🔄 Alle Wörter nochmal von vorne üben", type="primary", use_container_width=True):
            for w in data["woerter"]:
                w["fach"] = 1
            speichere_daten(data)
            st.session_state["aktuelles_wort"] = waehle_naechstes_wort(data["woerter"])
            st.session_state["letztes_feedback"] = None
            st.session_state["eingabe_version"] = st.session_state.get("eingabe_version", 0) + 1
            st.rerun()
    else:
        # Aktuelles Wort initialisieren oder validieren
        offene_woerter = {w["wort"]: w for w in woerter_liste if w.get("fach", 1) < 3}
        if st.session_state.get("aktuelles_wort") not in offene_woerter:
            st.session_state["aktuelles_wort"] = waehle_naechstes_wort(woerter_liste)
            st.session_state["letztes_feedback"] = None
            st.session_state["auto_play_next"] = True

        ziel_wort = st.session_state["aktuelles_wort"]
        wort_obj = offene_woerter[ziel_wort]
        fach_nr = wort_obj.get("fach", 1)
        fach_text = "Fach 1 · Neues Wort" if fach_nr == 1 else "Fach 2 · Noch 1× richtig bis zum Stern ⭐"

        st.markdown(f"""
            <div class="karte-box">
                <div class="fach-pill">{fach_text}</div>
                <div style="font-size:1.15em;color:#334155;font-weight:600;">
                    Drücke auf <b>„Wort vorlesen“</b> und tippe das Wort unten ein:
                </div>
            </div>
        """, unsafe_allow_html=True)

        auto_play = st.session_state.pop("auto_play_next", False)
        trigger_id = st.session_state.get("eingabe_version", 0)
        render_sprachausgabe_widget(ziel_wort, wort_obj.get("satz", ""), auto_play=auto_play, trigger_id=trigger_id)

        # Eingabe-Formular
        input_key = f"wort_eingabe_{trigger_id}"
        with st.form(key=f"form_{trigger_id}", clear_on_submit=False):
            eingabe = st.text_input(
                "Schreibe das Wort hier hinein:",
                key=input_key,
                placeholder="Hier das Wort eintippen...",
                label_visibility="collapsed"
            )
            b_col1, b_col2 = st.columns([2, 1])
            pruefen = b_col1.form_submit_button("✅ Fertig! Wort prüfen", type="primary", use_container_width=True)
            ueberspringen = b_col2.form_submit_button("⏭️ Anderes Wort", use_container_width=True)

        if ueberspringen:
            st.session_state["aktuelles_wort"] = waehle_naechstes_wort(woerter_liste, bisheriges_wort=ziel_wort)
            st.session_state["letztes_feedback"] = None
            st.session_state["auto_play_next"] = True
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

                    st.session_state["aktuelles_wort"] = waehle_naechstes_wort(woerter_liste, bisheriges_wort=ziel_wort)
                    st.session_state["auto_play_next"] = True
                    st.session_state["eingabe_version"] = trigger_id + 1
                    st.rerun()
                else:
                    # Falsches Wort -> zurück in Fach 1 und hilfreiche Rückmeldung anzeigen
                    wort_obj["fach"] = 1
                    speichere_daten(data)
                    nur_gross_klein_falsch = (bereinigt.lower() == ziel_wort.lower())
                    st.session_state["letztes_feedback"] = ("wrong", ziel_wort, bereinigt, nur_gross_klein_falsch)
                    st.session_state["auto_play_next"] = True
                    st.session_state["eingabe_version"] = trigger_id + 1
                    st.rerun()

        # Rückmeldung vom letzten Versuch anzeigen
        fb = st.session_state.get("letztes_feedback")
        if fb:
            if fb[0] == "star":
                st.success(f"🌟 Fantastisch! **„{fb[1]}“** war wieder richtig und ist jetzt im **Sternen-Fach**! Hier kommt das nächste Wort:")
            elif fb[0] == "ok":
                st.success(f"👏 Richtig geschrieben: **„{fb[1]}“**! Das Wort wandert in **Fach 2**. Gleich kommt das nächste Wort:")
            elif fb[0] == "wrong":
                _, richtiges_w, getipptes_w, nur_gk = fb
                u_html, t_html = vergleiche_wort_html(getipptes_w, richtiges_w)
                hinweis = (
                    "Fast richtig! Die Buchstaben stimmen, aber achte auf <b>Groß- und Kleinschreibung</b>:"
                    if nur_gk else
                    "Schau genau hin und vergleiche die Buchstaben – versuche es gleich noch einmal:"
                )
                st.markdown(f"""
                    <div style="background:#FFF1F2;border:2px solid #FDA4AF;border-radius:16px;padding:16px 20px;margin-top:10px;">
                        <div style="font-size:1.05em;color:#9F1239;margin-bottom:10px;">💡 {hinweis}</div>
                        <div style="font-size:1.35em;margin-bottom:6px;">Deine Schreibweise: &nbsp; {u_html}</div>
                        <div style="font-size:1.35em;">Richtige Schreibweise: &nbsp; {t_html}</div>
                    </div>
                """, unsafe_allow_html=True)

# ==============================================================================
# 2. ELTERN-BEREICH: WÖRTER EINPFLEGEN & LERNSTAND VERWALTEN
# ==============================================================================
if is_eltern and tab_eltern is not None:
    with tab_eltern:
        st.subheader("👩‍👧 Einstellungen & Lernwörter verwalten")

        col_s1, col_s2 = st.columns(2)
        with col_s1:
            neuer_name = st.text_input("Name des Kindes", value=data.get("kind_name", "Lern-Profi"))
            if neuer_name != data.get("kind_name"):
                data["kind_name"] = neuer_name
                speichere_daten(data)

        with col_s2:
            gk_check = st.checkbox(
                "Groß- und Kleinschreibung streng prüfen (empfohlen für 2. Klasse)",
                value=bool(data.get("gross_klein_pruefen", True))
            )
            if gk_check != data.get("gross_klein_pruefen", True):
                data["gross_klein_pruefen"] = gk_check
                speichere_daten(data)

        st.divider()
        st.markdown("### ➕ Neue Lernwörter hinzufügen")
        st.caption("Tipp: Du kannst mehrere Wörter auf einmal eintragen (ein Wort pro Zeile). Optional kannst du mit `|` einen Beispielsatz anhängen, z. B.: `Hund | Der kleine Hund bellt laut.`")

        neue_woerter_text = st.text_area(
            "Neue Wörter",
            height=130,
            placeholder="Schmetterling\nFahrrad | Ich fahre mit dem Fahrrad.\nfröhlich",
            label_visibility="collapsed"
        )
        col_add1, col_add2 = st.columns([1, 1])
        if col_add1.button("➕ Wörter zur Liste hinzufügen", type="primary", use_container_width=True):
            zeilen = [z.strip() for z in neue_woerter_text.splitlines() if z.strip()]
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
            st.success(f"{hinzugefuegt} neue(s) Wort/Wörter gespeichert!")
            st.rerun()

        if col_add2.button("🗑️ Alte Liste ersetzen (nur neue Wörter behalten)", use_container_width=True):
            zeilen = [z.strip() for z in neue_woerter_text.splitlines() if z.strip()]
            if zeilen:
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
                st.success("Wörterliste komplett erneuert!")
                st.rerun()
            else:
                st.warning("Bitte gib zuerst oben mindestens ein Wort ein.")

        st.divider()
        st.markdown("### 📋 Aktuelle Wörterliste & Lernstand")

        if data["woerter"]:
            for idx, w in enumerate(data["woerter"]):
                c1, c2, c3, c4, c5 = st.columns([2, 3, 1.3, 1.2, 0.7])
                c1.markdown(f"**{w['wort']}**")
                c2.caption(w.get("satz") or "—")
                fach_label = {1: "📝 Fach 1", 2: "🌱 Fach 2", 3: "⭐ Gelernt"}.get(w.get("fach", 1), "📝 Fach 1")
                c3.markdown(fach_label)
                c4.caption(f"{w.get('richtig', 0)}/{w.get('versuche', 0)} richtig")
                if c5.button("✖️", key=f"del_{idx}", help="Wort löschen"):
                    data["woerter"].pop(idx)
                    speichere_daten(data)
                    st.rerun()

            st.write("")
            c_act1, c_act2, c_act3 = st.columns(3)
            if c_act1.button("🔄 Lernfortschritt zurücksetzen", use_container_width=True):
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
                "📥 Wörterliste sichern (.json)",
                data=json_backup,
                file_name=f"lernwoerter_{datetime.now().strftime('%Y-%m-%d')}.json",
                mime="application/json",
                use_container_width=True
            )

            upload_backup = c_act3.file_uploader("📂 Liste laden (.json)", type=["json"], label_visibility="collapsed")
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
