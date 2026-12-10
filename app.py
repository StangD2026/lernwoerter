import streamlit as st
import streamlit.components.v1 as components
import json, os, random, html, difflib, base64
from io import BytesIO
from datetime import datetime

try:
    from gtts import gTTS
    HAS_GTTS = True
except ImportError:
    HAS_GTTS = False

st.set_page_config(
    page_title="Wörter-Schatz · 2. Klasse",
    page_icon="🦉",
    layout="centered",
    initial_sidebar_state="collapsed",
)

DATA_FILE = "lernwoerter_daten.json"
ELTERN_PASSWORT = "Eltern2026!"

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

@st.cache_data(show_spinner=False, max_entries=300)
def erzeuge_audio_b64(text: str) -> str:
    if not HAS_GTTS or not text or not text.strip():
        return ""
    try:
        mp3_fp = BytesIO()
        gTTS(text=text.strip(), lang="de", slow=False).write_to_fp(mp3_fp)
        mp3_fp.seek(0)
        return base64.b64encode(mp3_fp.read()).decode("ascii")
    except Exception:
        return ""

def waehle_naechstes_wort(woerter, bisheriges_wort=None):
    offene = [w for w in woerter if w.get("fach", 1) < 3]
    if not offene:
        return None
    pool = []
    for w in offene:
        pool.extend([w["wort"]] * (2 if w.get("fach", 1) == 1 else 1))
    if bisheriges_wort and len(set(pool)) > 1:
        pool = [x for x in pool if x != bisheriges_wort]
    return random.choice(pool)

def waehle_lob_spruch(name: str, ist_stern: bool) -> str:
    n = (name or "Emma").strip()
    sprueche = [
        f"Wahnsinn, {n}! Ein neuer Stern für deinen Schatz!",
        f"Fantastisch, {n}! Du hast dir einen Stern verdient!",
        f"Mega stark, {n}! Zweimal richtig und ab in die Schatztruhe!",
    ] if ist_stern else [
        f"Super gemacht, {n}!",
        f"Toll, {n}!",
        f"Du wirst immer besser, {n}!",
        f"Klasse geschrieben, {n}!",
        f"Richtig toll, {n}! Weiter so!",
        f"Spitze, {n}! Das war genau richtig!",
        f"Prima, {n}! Du bist ein echter Wörter-Profi!",
    ]
    letztes = st.session_state.get("letztes_lob", "")
    kandidaten = [s for s in sprueche if s != letztes] or sprueche
    gewaehlt = random.choice(kandidaten)
    st.session_state["letztes_lob"] = gewaehlt
    return gewaehlt

def vergleiche_wort_html(eingabe: str, ziel: str):
    matcher = difflib.SequenceMatcher(None, eingabe, ziel)
    u_out, t_out = [], []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        u_seg, t_seg = html.escape(eingabe[i1:i2]), html.escape(ziel[j1:j2])
        if tag == "equal":
            u_out.append(f"<span style='color:#15803d;font-weight:800;'>{u_seg}</span>")
            t_out.append(f"<span style='color:#15803d;font-weight:800;'>{t_seg}</span>")
        elif tag == "replace":
            u_out.append(f"<span style='background:#fee2e2;color:#b91c1c;padding:2px 6px;border-radius:8px;text-decoration:line-through;'>{u_seg}</span>")
            t_out.append(f"<span style='background:#fef3c7;color:#b45309;padding:2px 6px;border-radius:8px;font-weight:800;'>{t_seg}</span>")
        elif tag == "delete":
            u_out.append(f"<span style='background:#fee2e2;color:#b91c1c;padding:2px 6px;border-radius:8px;text-decoration:line-through;'>{u_seg}</span>")
        elif tag == "insert":
            t_out.append(f"<span style='background:#fef3c7;color:#b45309;padding:2px 6px;border-radius:8px;font-weight:800;'>{t_seg}</span>")
    return "".join(u_out), "".join(t_out)

def render_sprachausgabe_widget(wort: str, satz: str):
    wort_b64 = erzeuge_audio_b64(wort)
    langsam_b64 = erzeuge_audio_b64(f"Das Wort heißt: {wort}.")
    satz_b64 = erzeuge_audio_b64(satz) if (satz and satz.strip()) else ""
    has_satz = bool(satz and satz.strip())
    satz_btn = '<button class="kid-btn btn-s" onclick="playAudio(\'satz\', 0.95)"><span class="ico">💬</span><span>Satz</span></button>' if has_satz else ""

    components.html(f"""
    <!DOCTYPE html><html><head><style>
        * {{ box-sizing: border-box; }}
        body {{
            margin: 0;
            padding: 4px 2px 10px 2px;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: transparent;
            text-align: center;
        }}
        .row {{
            display: flex;
            flex-wrap: wrap;
            gap: 14px;
            justify-content: center;
            align-items: stretch;
            width: 100%;
        }}
        .kid-btn {{
            flex: 1 1 210px;
            max-width: 310px;
            min-height: 66px;
            border: none;
            border-radius: 22px;
            padding: 16px 24px;
            font-size: 20px;
            font-weight: 800;
            cursor: pointer;
            color: #FFFFFF;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            gap: 10px;
            transition: transform 0.08s ease, box-shadow 0.08s ease;
            -webkit-tap-highlight-color: transparent;
        }}
        .kid-btn:active {{ transform: translateY(4px); }}
        .ico {{ font-size: 26px; line-height: 1; }}
        .btn-n {{
            background: linear-gradient(180deg, #3B82F6 0%, #2563EB 100%);
            box-shadow: 0 5px 0 #1D4ED8, 0 8px 16px rgba(37, 99, 235, 0.22);
        }}
        .btn-n:active {{ box-shadow: 0 1px 0 #1D4ED8; }}
        .btn-l {{
            background: linear-gradient(180deg, #14B8A6 0%, #0D9488 100%);
            box-shadow: 0 5px 0 #0F766E, 0 8px 16px rgba(13, 148, 136, 0.22);
        }}
        .btn-l:active {{ box-shadow: 0 1px 0 #0F766E; }}
        .btn-s {{
            flex: 0 1 auto;
            min-width: 140px;
            background: linear-gradient(180deg, #FBBF24 0%, #F59E0B 100%);
            box-shadow: 0 5px 0 #D97706, 0 8px 16px rgba(245, 158, 11, 0.22);
            color: #451A03;
        }}
        .btn-s:active {{ box-shadow: 0 1px 0 #D97706; }}
        #st {{
            margin-top: 8px;
            font-size: 14px;
            font-weight: 700;
            color: #2563EB;
            min-height: 20px;
        }}
    </style></head><body>
        <div class="row">
            <button class="kid-btn btn-n" onclick="playAudio('wort', 0.96)"><span class="ico">🔊</span><span>Wort anhören</span></button>
            <button class="kid-btn btn-l" onclick="playAudio('langsam', 0.78)"><span class="ico">🐢</span><span>Langsam &amp; deutlich</span></button>
            {satz_btn}
        </div>
        <div id="st"></div>
        <audio id="a-wort" preload="auto" src="data:audio/mp3;base64,{wort_b64}"></audio>
        <audio id="a-langsam" preload="auto" src="data:audio/mp3;base64,{langsam_b64}"></audio>
        <audio id="a-satz" preload="auto" src="data:audio/mp3;base64,{satz_b64}"></audio>
        <script>
            const W={json.dumps(wort)}, S={json.dumps(satz or "")}, MP3={json.dumps(bool(wort_b64))};
            function playAudio(t, r) {{
                ["a-wort","a-langsam","a-satz"].forEach(id => {{ const e=document.getElementById(id); if(e){{e.pause();e.currentTime=0;}} }});
                if("speechSynthesis" in window) window.speechSynthesis.cancel();
                const st = document.getElementById("st");
                if(MP3) {{
                    const el = document.getElementById("a-"+t);
                    if(el && el.src.length > 40) {{
                        el.preservesPitch = true; el.playbackRate = r;
                        el.onplay = () => st.innerText = "🦉 Hör genau zu...";
                        el.onended = () => st.innerText = "";
                        el.play().catch(() => fb(t, r));
                        return;
                    }}
                }}
                fb(t, r);
            }}
            function fb(t, r) {{
                if(!("speechSynthesis" in window)) return;
                const v = window.speechSynthesis.getVoices().find(x => x.lang && x.lang.toLowerCase().startsWith("de"));
                const u = new SpeechSynthesisUtterance(t==="satz"?S:(t==="langsam"?"Das Wort heißt: "+W:W));
                u.lang="de-DE"; u.rate=r; if(v) u.voice=v;
                window.speechSynthesis.speak(u);
            }}
            function noAuto() {{
                try {{
                    window.parent.document.querySelectorAll('section.stMain input[type="text"], section[data-testid="stMain"] input[type="text"]').forEach(i => {{
                        i.setAttribute("autocomplete","off"); i.setAttribute("autocorrect","off");
                        i.setAttribute("autocapitalize","none"); i.setAttribute("spellcheck","false");
                    }});
                }} catch(e) {{}}
            }}
            noAuto(); setTimeout(noAuto, 250);
        </script>
    </body></html>
    """, height=112)

def render_feier_banner(wort: str, ist_stern: bool, kind_name: str, lob_spruch: str):
    lob_b64 = erzeuge_audio_b64(lob_spruch)
    titel = f"🌟 {html.escape(lob_spruch)}" if ist_stern else f"🎉 {html.escape(lob_spruch)}"
    sub = (
        f"„{html.escape(wort)}“ ist jetzt im Sternen-Schatz! Auf zum nächsten Wort:"
        if ist_stern else
        f"„{html.escape(wort)}“ war richtig! Noch 1× richtig bis zum Stern!"
    )
    components.html(f"""
    <!DOCTYPE html><html><head><style>
        * {{ box-sizing: border-box; }}
        body {{
            margin: 0;
            padding: 4px 2px 8px 2px;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: transparent;
        }}
        .box {{
            background: linear-gradient(135deg, #DCFCE7 0%, #FEF9C3 50%, #DBEAFE 100%);
            border: 2.5px solid #22C55E;
            border-radius: 22px;
            padding: 14px 18px;
            text-align: center;
            cursor: pointer;
            box-shadow: 0 4px 14px rgba(34, 197, 94, 0.14);
        }}
        .ico {{ font-size: 1.9em; letter-spacing: 0.12em; }}
        .ttl {{ font-size: 1.25em; font-weight: 900; color: #14532D; margin: 4px 0; }}
        .sub {{ font-size: 0.96em; color: #1E293B; font-weight: 700; }}
        .pill {{
            display: inline-block;
            margin-top: 8px;
            background: #FFFFFF;
            border: 1.5px solid #86EFAC;
            color: #15803D;
            font-size: 0.85em;
            font-weight: 800;
            padding: 4px 14px;
            border-radius: 999px;
        }}
    </style></head><body>
        <div class="box" onclick="speakLob()">
            <div class="ico">🏆 🎉 ⭐ 🥳 🌈</div>
            <div class="ttl">{titel}</div>
            <div class="sub">{sub}</div>
            <div class="pill">🔊 Lob nochmal anhören</div>
        </div>
        <audio id="a-lob" preload="auto" src="data:audio/mp3;base64,{lob_b64}"></audio>
        <script>
            const LOB={json.dumps(lob_spruch)}, MP3={json.dumps(bool(lob_b64))};
            function chime() {{
                try {{
                    const C = window.AudioContext || window.webkitAudioContext, ctx = new C();
                    if(ctx.state==="suspended") ctx.resume();
                    [523.25,659.25,783.99,1046.5].forEach((f,i) => {{
                        const o=ctx.createOscillator(), g=ctx.createGain();
                        o.type="triangle"; o.frequency.setValueAtTime(f, ctx.currentTime+i*0.1);
                        g.gain.setValueAtTime(0.12, ctx.currentTime+i*0.1);
                        g.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime+i*0.1+0.3);
                        o.connect(g); g.connect(ctx.destination);
                        o.start(ctx.currentTime+i*0.1); o.stop(ctx.currentTime+i*0.1+0.31);
                    }});
                }} catch(e) {{}}
            }}
            function speakLob() {{
                if(MP3) {{
                    const el=document.getElementById("a-lob");
                    if(el && el.src.length>40) {{ el.pause(); el.currentTime=0; el.play().catch(()=>fb()); return; }}
                }}
                fb();
            }}
            function fb() {{
                if(!("speechSynthesis" in window)) return;
                window.speechSynthesis.cancel();
                const v=window.speechSynthesis.getVoices().find(x=>x.lang && x.lang.toLowerCase().startsWith("de"));
                const u=new SpeechSynthesisUtterance(LOB); u.lang="de-DE"; u.rate=0.96; if(v) u.voice=v;
                window.speechSynthesis.speak(u);
            }}
            chime(); setTimeout(speakLob, 420);
        </script>
    </body></html>
    """, height=185)

# --- AUFGERÄUMTES IPAD-DESIGN ---
st.markdown("""
<style>
    .stApp {
        background: linear-gradient(180deg, #F0F7FF 0%, #FFFDF5 60%, #F2FBF5 100%) !important;
    }
    header[data-testid="stHeader"] {
        background: transparent !important;
    }
    .block-container {
        padding-top: 1.2rem !important;
        padding-bottom: 2rem !important;
        max-width: 720px !important;
    }

    /* Aufgeräumter Kopfbereich ohne viele Einzelkästen */
    .top-bar {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 10px;
        background: #FFFFFF;
        border: 2px solid #E2E8F0;
        border-radius: 22px;
        padding: 12px 20px;
        margin-bottom: 10px;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04);
    }
    .brand-left {
        display: flex;
        align-items: center;
        gap: 12px;
    }
    .brand-owl {
        font-size: 2.1em;
        line-height: 1;
    }
    .brand-title {
        font-size: 1.45em;
        font-weight: 900;
        color: #1E3A8A;
        line-height: 1.1;
    }
    .brand-sub {
        font-size: 0.92em;
        color: #64748B;
        font-weight: 600;
    }
    .stats-right {
        display: flex;
        align-items: center;
        gap: 8px;
    }
    .stat-pill {
        background: #FEF3C7;
        color: #92400E;
        border: 1.5px solid #FDE68A;
        border-radius: 999px;
        padding: 6px 14px;
        font-size: 0.95em;
        font-weight: 800;
        white-space: nowrap;
    }
    .stat-pill-blue {
        background: #EFF6FF;
        color: #1D4ED8;
        border-color: #BFDBFE;
    }

    /* Ruhige Fortschrittsleiste */
    .prog-wrap {
        width: 100%;
        height: 12px;
        background: #E2E8F0;
        border-radius: 999px;
        overflow: hidden;
        margin-bottom: 16px;
    }
    .prog-fill {
        height: 100%;
        background: linear-gradient(90deg, #3B82F6 0%, #22C55E 100%);
        border-radius: 999px;
        transition: width 0.4s ease;
    }

    /* Zentrale Lernkarten-Überschrift */
    .karte-top {
        background: #FFFFFF;
        border: 2.5px solid #FCD34D;
        border-radius: 24px;
        padding: 16px 20px;
        text-align: center;
        margin-bottom: 10px;
        box-shadow: 0 6px 18px rgba(245, 158, 11, 0.09);
    }
    .stage-badge {
        display: inline-block;
        background: #FEF3C7;
        color: #92400E;
        font-weight: 800;
        font-size: 0.92em;
        padding: 4px 14px;
        border-radius: 999px;
        margin-bottom: 6px;
    }
    .stage-text {
        font-size: 1.15em;
        font-weight: 700;
        color: #1E293B;
    }

    /* Großes Schreibfeld im Hauptbereich (iPad-optimiert) */
    section.stMain div[data-testid="stTextInput"] div[data-baseweb="input"],
    section[data-testid="stMain"] div[data-testid="stTextInput"] div[data-baseweb="input"] {
        background-color: #FFFFFF !important;
        border: 3px solid #3B82F6 !important;
        border-radius: 22px !important;
        box-shadow: 0 6px 16px rgba(59, 130, 246, 0.12) !important;
        padding: 4px 10px !important;
    }
    section.stMain div[data-testid="stTextInput"] input,
    section[data-testid="stMain"] div[data-testid="stTextInput"] input {
        font-size: 32px !important;
        font-weight: 800 !important;
        text-align: center !important;
        letter-spacing: 0.05em !important;
        color: #0F172A !important;
        background-color: #FFFFFF !important;
        min-height: 58px !important;
    }
    section.stMain div[data-testid="stTextInput"] input::placeholder,
    section[data-testid="stMain"] div[data-testid="stTextInput"] input::placeholder {
        color: #94A3B8 !important;
        font-weight: 600 !important;
        font-size: 22px !important;
    }

    /* Seitenleisten-Passwortfeld normal lassen */
    section.stSidebar div[data-testid="stTextInput"] div[data-baseweb="input"],
    section[data-testid="stSidebar"] div[data-testid="stTextInput"] div[data-baseweb="input"] {
        border: 1px solid #CBD5E1 !important;
        border-radius: 10px !important;
        box-shadow: none !important;
        padding: 0 !important;
    }
    section.stSidebar div[data-testid="stTextInput"] input,
    section[data-testid="stSidebar"] div[data-testid="stTextInput"] input {
        font-size: 15px !important;
        text-align: left !important;
        padding: 8px 12px !important;
        min-height: auto !important;
    }

    /* Kinderfreundlicher grüner "Fertig! Prüfen"-Button */
    section.stMain button[data-testid="stBaseButton-primaryFormSubmit"],
    section.stMain button[data-testid="stBaseButton-primary"],
    section[data-testid="stMain"] button[data-testid="stBaseButton-primaryFormSubmit"],
    section[data-testid="stMain"] button[data-testid="stBaseButton-primary"],
    section.stMain button[kind="primaryFormSubmit"],
    section.stMain button[kind="primary"] {
        background: linear-gradient(180deg, #34D399 0%, #10B981 100%) !important;
        border: none !important;
        color: #FFFFFF !important;
        min-height: 62px !important;
        border-radius: 22px !important;
        box-shadow: 0 5px 0 #059669, 0 8px 18px rgba(16, 185, 129, 0.28) !important;
        transition: transform 0.08s ease, box-shadow 0.08s ease !important;
    }
    section.stMain button[data-testid="stBaseButton-primaryFormSubmit"] p,
    section.stMain button[data-testid="stBaseButton-primary"] p,
    section[data-testid="stMain"] button[data-testid="stBaseButton-primaryFormSubmit"] p,
    section[data-testid="stMain"] button[data-testid="stBaseButton-primary"] p {
        font-size: 21px !important;
        font-weight: 800 !important;
        color: #FFFFFF !important;
    }
    section.stMain button[data-testid="stBaseButton-primaryFormSubmit"]:active,
    section.stMain button[data-testid="stBaseButton-primary"]:active {
        transform: translateY(4px) !important;
        box-shadow: 0 1px 0 #059669 !important;
    }

    /* Freundlicher "Weiter"-Button daneben */
    section.stMain button[data-testid="stBaseButton-secondaryFormSubmit"],
    section.stMain button[data-testid="stBaseButton-secondary"],
    section[data-testid="stMain"] button[data-testid="stBaseButton-secondaryFormSubmit"],
    section[data-testid="stMain"] button[data-testid="stBaseButton-secondary"] {
        background: #FFFFFF !important;
        border: 2px solid #CBD5E1 !important;
        min-height: 62px !important;
        border-radius: 22px !important;
        box-shadow: 0 4px 0 #CBD5E1 !important;
    }
    section.stMain button[data-testid="stBaseButton-secondaryFormSubmit"] p,
    section.stMain button[data-testid="stBaseButton-secondary"] p {
        font-size: 17px !important;
        font-weight: 800 !important;
        color: #475569 !important;
    }
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.title("🦉 Wörter-Schatz")
    st.caption("Lernwörter-Trainer · 2. Klasse")
    st.divider()
    pw = st.text_input("🔒 Eltern-Passwort", type="password", placeholder="Passwort eingeben")
    is_eltern = (pw == ELTERN_PASSWORT)
    if is_eltern:
        st.success("Eltern-Modus aktiv")

raw_name = str(data.get("kind_name", "Emma")).strip() or "Emma"
kind_name = html.escape(raw_name)

if is_eltern:
    tab_ueben, tab_eltern = st.tabs(["✏️ Wörter üben", "⚙️ Wörterliste (Eltern)"])
else:
    tab_ueben, tab_eltern = st.container(), None

with tab_ueben:
    if st.session_state.pop("feier_trigger", False):
        st.balloons()

    woerter = data.get("woerter", [])
    gesamt = len(woerter)
    gelernt = sum(1 for w in woerter if w.get("fach", 1) >= 3)
    sterne = sum(w.get("richtig", 0) for w in woerter)
    prozent = int((gelernt / gesamt) * 100) if gesamt > 0 else 0

    # Kompakter, aufgeräumter Kopfbereich + Fortschrittsbalken
    st.markdown(f"""
        <div class="top-bar">
            <div class="brand-left">
                <span class="brand-owl">🦉</span>
                <div>
                    <div class="brand-title">Wörter-Schatz</div>
                    <div class="brand-sub">Hallo <b>{kind_name}</b>!</div>
                </div>
            </div>
            <div class="stats-right">
                <span class="stat-pill stat-pill-blue">📚 {gelernt} / {gesamt} geschafft</span>
                <span class="stat-pill">⭐ {sterne} Sterne</span>
            </div>
        </div>
        <div class="prog-wrap"><div class="prog-fill" style="width:{prozent}%;"></div></div>
    """, unsafe_allow_html=True)

    fb = st.session_state.get("letztes_feedback")
    if fb:
        if fb[0] in ("star", "ok"):
            render_feier_banner(fb[1], ist_stern=(fb[0] == "star"), kind_name=raw_name, lob_spruch=fb[2])
        elif fb[0] == "wrong":
            _, rw, gw, nur_gk = fb
            u_h, t_h = vergleiche_wort_html(gw, rw)
            hinweis = f"Fast geschafft, <b>{kind_name}</b>! Achte auf <b>Groß- und Kleinschreibung</b>:" if nur_gk else f"Schau genau hin, <b>{kind_name}</b> – beim nächsten Mal klappt es!"
            st.markdown(f"""
                <div style="background:#FFF1F2;border:2.5px solid #FDA4AF;border-radius:20px;padding:14px 18px;margin-bottom:14px;">
                    <div style="color:#9F1239;font-weight:700;margin-bottom:6px;">🦉 {hinweis}</div>
                    <div style="font-size:1.3em;">Dein Wort: &nbsp;{u_h}</div>
                    <div style="font-size:1.3em;">Richtig: &nbsp;{t_h}</div>
                </div>
            """, unsafe_allow_html=True)

    if gesamt == 0:
        st.info("Noch keine Wörter vorhanden. Bitte oben links (>) im Eltern-Bereich Wörter eintragen.")
    elif gelernt == gesamt:
        st.balloons()
        st.markdown(f"""
            <div class="karte-top">
                <div style="font-size:3em;">🏆👑🎉</div>
                <h2 style="color:#15803d;margin:6px 0;">Schatztruhe voll, {kind_name}! Alle Wörter geschafft!</h2>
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
        offene = {w["wort"]: w for w in woerter if w.get("fach", 1) < 3}
        if st.session_state.get("aktuelles_wort") not in offene:
            st.session_state["aktuelles_wort"] = waehle_naechstes_wort(woerter)
            st.session_state["letztes_feedback"] = None

        ziel = st.session_state["aktuelles_wort"]
        w_obj = offene[ziel]
        ftext = "✨ Neues Wort · Stufe 1" if w_obj.get("fach", 1) == 1 else "🌱 Fast geschafft · noch 1× richtig bis zum ⭐"
        st.markdown(f"""
            <div class="karte-top">
                <div class="stage-badge">{ftext}</div>
                <div class="stage-text">Tippe auf <b>Wort anhören</b> und schreibe das Wort auf:</div>
            </div>
        """, unsafe_allow_html=True)

        tid = st.session_state.get("eingabe_version", 0)
        render_sprachausgabe_widget(ziel, w_obj.get("satz", ""))

        with st.form(key=f"form_{tid}", clear_on_submit=False, border=False):
            eingabe = st.text_input("Wort", key=f"in_{tid}", placeholder="Hier das Wort schreiben...", label_visibility="collapsed")
            c1, c2 = st.columns([2.3, 1])
            pruefen = c1.form_submit_button("🌟 Fertig! Prüfen", type="primary", use_container_width=True)
            weiter = c2.form_submit_button("⏭️ Weiter", use_container_width=True)

        if weiter:
            st.session_state["aktuelles_wort"] = waehle_naechstes_wort(woerter, bisheriges_wort=ziel)
            st.session_state["letztes_feedback"] = None
            st.session_state["eingabe_version"] = tid + 1
            st.rerun()

        if pruefen:
            ber = eingabe.strip()
            if not ber:
                st.warning("Bitte tippe zuerst das Wort ein!")
            else:
                w_obj["versuche"] = w_obj.get("versuche", 0) + 1
                gk = data.get("gross_klein_pruefen", True)
                ok = (ber == ziel) if gk else (ber.lower() == ziel.lower())
                if ok:
                    w_obj["richtig"] = w_obj.get("richtig", 0) + 1
                    nf = min(3, w_obj.get("fach", 1) + 1)
                    w_obj["fach"] = nf
                    speichere_daten(data)
                    ist_s = (nf == 3)
                    st.session_state["letztes_feedback"] = ("star" if ist_s else "ok", ziel, waehle_lob_spruch(raw_name, ist_s))
                    st.session_state["feier_trigger"] = True
                    st.session_state["aktuelles_wort"] = waehle_naechstes_wort(woerter, bisheriges_wort=ziel)
                    st.session_state["eingabe_version"] = tid + 1
                    st.rerun()
                else:
                    w_obj["fach"] = 1
                    speichere_daten(data)
                    st.session_state["letztes_feedback"] = ("wrong", ziel, ber, ber.lower() == ziel.lower())
                    st.session_state["eingabe_version"] = tid + 1
                    st.rerun()

if is_eltern and tab_eltern is not None:
    with tab_eltern:
        st.subheader("👩‍👧 Einstellungen & Lernwörter")
        if not HAS_GTTS:
            st.info("Tipp: Schreibe `gTTS` in die zweite Zeile deiner `requirements.txt` auf GitHub für beste Audio-Qualität.")

        neuer_name = st.text_input("Name des Kindes", value=data.get("kind_name", "Emma"))
        if neuer_name != data.get("kind_name"):
            data["kind_name"] = neuer_name
            speichere_daten(data)

        gk_check = st.checkbox("Groß- und Kleinschreibung streng prüfen", value=bool(data.get("gross_klein_pruefen", True)))
        if gk_check != data.get("gross_klein_pruefen", True):
            data["gross_klein_pruefen"] = gk_check
            speichere_daten(data)

        st.divider()
        st.markdown("#### ➕ Neue Lernwörter eintragen (ein Wort pro Zeile)")
        with st.form("eltern_form", clear_on_submit=True, border=False):
            neu_txt = st.text_area("Wörter", height=120, placeholder="bringen\nwann\nbrav\nzählen\nwieder\nträumen", label_visibility="collapsed")
            b1, b2 = st.columns(2)
            add_btn = b1.form_submit_button("➕ Hinzufügen", type="primary", use_container_width=True)
            rep_btn = b2.form_submit_button("🗑️ Alte Liste ersetzen", use_container_width=True)

        if add_btn or rep_btn:
            zeilen = [z.strip() for z in neu_txt.splitlines() if z.strip()]
            if not zeilen:
                st.warning("Bitte schreibe zuerst mindestens ein Wort hinein.")
            else:
                neue_eintraege = []
                for z in zeilen:
                    w_t, s_t = (x.strip() for x in z.split("|", 1)) if "|" in z else (z.strip(), "")
                    if w_t:
                        neue_eintraege.append({"wort": w_t, "satz": s_t, "fach": 1, "richtig": 0, "versuche": 0})
                if rep_btn:
                    data["woerter"] = neue_eintraege
                    st.session_state["aktuelles_wort"] = None
                    st.session_state["letztes_feedback"] = None
                else:
                    vorh = {w["wort"] for w in data["woerter"]}
                    for e in neue_eintraege:
                        if e["wort"] not in vorh:
                            data["woerter"].append(e)
                            vorh.add(e["wort"])
                speichere_daten(data)
                st.rerun()

        st.divider()
        st.markdown("#### 📋 Aktuelle Wörterliste")
        for idx, w in enumerate(data.get("woerter", [])):
            c1, c2, c3, c4 = st.columns([2.2, 3, 1.3, 0.6])
            c1.markdown(f"**{w['wort']}**")
            c2.caption(w.get("satz") or "—")
            c3.caption({1: "📝 Fach 1", 2: "🌱 Fach 2", 3: "⭐ Gelernt"}.get(w.get("fach", 1), "📝 Fach 1"))
            if c4.button("✖️", key=f"del_{idx}"):
                data["woerter"].pop(idx)
                speichere_daten(data)
                st.rerun()

        if data.get("woerter"):
            st.write("")
            a1, a2 = st.columns(2)
            if a1.button("🔄 Fortschritt zurücksetzen", use_container_width=True):
                for w in data["woerter"]:
                    w["fach"] = 1; w["richtig"] = 0; w["versuche"] = 0
                speichere_daten(data)
                st.session_state["aktuelles_wort"] = None
                st.session_state["letztes_feedback"] = None
                st.rerun()
            a2.download_button("📥 Liste sichern (.json)", data=json.dumps(data, indent=2, ensure_ascii=False), file_name=f"lernwoerter_{datetime.now().strftime('%Y-%m-%d')}.json", mime="application/json", use_container_width=True)

        up = st.file_uploader("📂 Gesicherte Liste laden (.json)", type=["json"])
        if up is not None:
            uid = f"{up.name}_{up.size}"
            if st.session_state.get("last_up") != uid:
                try:
                    neu = DEFAULT_STATE.copy()
                    neu.update(json.load(up))
                    st.session_state["lern_data"] = neu
                    speichere_daten(neu)
                    st.session_state["last_up"] = uid
                    st.session_state["aktuelles_wort"] = None
                    st.rerun()
                except Exception as e:
                    st.error(f"Fehler: {e}")
