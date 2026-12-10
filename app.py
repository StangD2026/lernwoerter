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

st.set_page_config(page_title="Wörter-Schatz · 2. Klasse", page_icon="🦉", layout="centered", initial_sidebar_state="collapsed")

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
    satz_btn = '<button class="kid-btn btn-s" onclick="playAudio(\'satz\', 0.95)">💬 Satz hören</button>' if has_satz else ""

    components.html(f"""
    <!DOCTYPE html><html><head><style>
        body {{ margin:0; padding:4px 0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; background:transparent; text-align:center; }}
        .row {{ display:flex; flex-wrap:wrap; gap:10px; justify-content:center; }}
        .kid-btn {{ border:none; border-radius:20px; padding:14px 22px; font-size:18px; font-weight:800; cursor:pointer; color:#fff; -webkit-tap-highlight-color:transparent; }}
        .kid-btn:active {{ transform:translateY(3px); }}
        .btn-n {{ background:#2563EB; box-shadow:0 4px 0 #1D4ED8; }}
        .btn-l {{ background:#0D9488; box-shadow:0 4px 0 #0F766E; }}
        .btn-s {{ background:#F59E0B; box-shadow:0 4px 0 #D97706; color:#451A03; }}
        #st {{ margin-top:8px; font-size:13px; font-weight:700; color:#2563EB; min-height:18px; }}
    </style></head><body>
        <div class="row">
            <button class="kid-btn btn-n" onclick="playAudio('wort', 0.96)">🔊 Wort anhören</button>
            <button class="kid-btn btn-l" onclick="playAudio('langsam', 0.78)">🐢 Langsam &amp; deutlich</button>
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
                    window.parent.document.querySelectorAll('section[data-testid="stMain"] input[type="text"]').forEach(i => {{
                        i.setAttribute("autocomplete","off"); i.setAttribute("autocorrect","off");
                        i.setAttribute("autocapitalize","none"); i.setAttribute("spellcheck","false");
                    }});
                }} catch(e) {{}}
            }}
            noAuto(); setTimeout(noAuto, 250);
        </script>
    </body></html>
    """, height=92)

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
        body {{ margin:0; padding:4px 0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; background:transparent; }}
        .box {{ background:linear-gradient(135deg,#DCFCE7 0%,#FEF9C3 50%,#DBEAFE 100%); border:3px solid #22C55E; border-radius:22px; padding:14px 16px; text-align:center; cursor:pointer; }}
        .ico {{ font-size:2em; letter-spacing:0.12em; }}
        .ttl {{ font-size:1.25em; font-weight:900; color:#14532D; margin:4px 0; }}
        .sub {{ font-size:0.96em; color:#1E293B; font-weight:700; }}
        .pill {{ display:inline-block; margin-top:8px; background:#fff; border:1.5px solid #86EFAC; color:#15803D; font-size:0.85em; font-weight:800; padding:3px 12px; border-radius:999px; }}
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
    """, height=165)

st.markdown("""
<style>
    .stApp { background: linear-gradient(180deg, #EFF6FF 0%, #FFFBEB 55%, #F0FDF4 100%) !important; }
    header[data-testid="stHeader"] { background: transparent !important; }
    .block-container { padding-top: 1.4rem !important; max-width: 650px !important; }
    .hero { background:#fff; border-radius:24px; padding:14px 20px; border:2px solid #DBEAFE; text-align:center; margin-bottom:12px; box-shadow:0 6px 18px rgba(30,58,138,0.07); }
    .hero-t { font-size:2em; font-weight:900; color:#1E3A8A; }
    .hero-s { font-size:1.05em; color:#475569; font-weight:700; }
    .treasure { background:#fff; border:2px solid #FDE68A; border-radius:18px; padding:10px 16px; margin-bottom:14px; }
    .t-top { display:flex; justify-content:space-between; font-weight:800; color:#78350F; margin-bottom:8px; }
    .track { display:flex; flex-wrap:wrap; gap:6px; justify-content:center; }
    .slot { width:30px; height:30px; border-radius:50%; display:inline-flex; align-items:center; justify-content:center; font-weight:800; font-size:15px; }
    .s-done { background:#FEF3C7; border:2px solid #F59E0B; }
    .s-mid { background:#DCFCE7; border:2px solid #4ADE80; }
    .s-todo { background:#F1F5F9; border:2px dashed #CBD5E1; color:#94A3B8; }
    .karte { background:#fff; border:3px solid #FBBF24; border-radius:24px; padding:16px 20px; text-align:center; margin-bottom:8px; box-shadow:0 6px 18px rgba(251,191,36,0.13); }
    .pill { display:inline-block; background:#FDE68A; color:#92400E; font-weight:800; font-size:0.9em; padding:4px 14px; border-radius:999px; margin-bottom:6px; }
    section[data-testid="stMain"] div[data-testid="stTextInput"] input {
        font-size:28px !important; font-weight:800 !important; text-align:center !important;
        letter-spacing:0.05em !important; padding:15px !important; border-radius:20px !important;
        border:3px solid #3B82F6 !important; background:#fff !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stTextInput"] input { font-size:15px !important; text-align:left !important; padding:8px 12px !important; }
    section[data-testid="stMain"] button[kind="primaryFormSubmit"], section[data-testid="stMain"] button[kind="primary"] {
        background:#16A34A !important; border:none !important; color:#fff !important; font-size:18px !important;
        font-weight:800 !important; border-radius:18px !important; padding:0.65rem 1rem !important; box-shadow:0 4px 0 #15803D !important;
    }
    section[data-testid="stMain"] button[kind="secondaryFormSubmit"], section[data-testid="stMain"] button[kind="secondary"] {
        background:#fff !important; border:2px solid #CBD5E1 !important; border-radius:18px !important; font-size:16px !important; font-weight:800 !important;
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
st.markdown(f'<div class="hero"><div class="hero-t">🦉 Wörter-Schatz</div><div class="hero-s">Hallo <b>{kind_name}</b>! Eule Ollie liest dir deine Wörter vor.</div></div>', unsafe_allow_html=True)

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

    slots = []
    for i, w in enumerate(woerter, 1):
        f = w.get("fach", 1)
        slots.append('<span class="slot s-done">⭐</span>' if f >= 3 else ('<span class="slot s-mid">🌱</span>' if f == 2 else f'<span class="slot s-todo">{i}</span>'))
    st.markdown(f'<div class="treasure"><div class="t-top"><span>🏆 Sternen-Schatz: <b>{gelernt} von {gesamt}</b></span><span>⭐ Sterne: <b>{sterne}</b></span></div><div class="track">{"".join(slots)}</div></div>', unsafe_allow_html=True)

    fb = st.session_state.get("letztes_feedback")
    if fb:
        if fb[0] in ("star", "ok"):
            render_feier_banner(fb[1], ist_stern=(fb[0] == "star"), kind_name=raw_name, lob_spruch=fb[2])
        elif fb[0] == "wrong":
            _, rw, gw, nur_gk = fb
            u_h, t_h = vergleiche_wort_html(gw, rw)
            hinweis = f"Fast geschafft, <b>{kind_name}</b>! Achte auf <b>Groß- und Kleinschreibung</b>:" if nur_gk else f"Schau genau hin, <b>{kind_name}</b> – beim nächsten Mal klappt es!"
            st.markdown(f'<div style="background:#FFF1F2;border:2.5px solid #FDA4AF;border-radius:18px;padding:12px 16px;margin-bottom:12px;"><div style="color:#9F1239;font-weight:700;margin-bottom:6px;">🦉 {hinweis}</div><div style="font-size:1.25em;">Dein Wort: &nbsp;{u_h}</div><div style="font-size:1.25em;">Richtig: &nbsp;{t_h}</div></div>', unsafe_allow_html=True)

    if gesamt == 0:
        st.info("Noch keine Wörter vorhanden. Bitte oben links (>) im Eltern-Bereich Wörter eintragen.")
    elif gelernt == gesamt:
        st.balloons()
        st.markdown(f'<div class="karte"><div style="font-size:2.8em;">🏆👑🎉</div><h2 style="color:#15803d;margin:4px 0;">Schatztruhe voll, {kind_name}! Alle Wörter geschafft!</h2></div>', unsafe_allow_html=True)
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
        st.markdown(f'<div class="karte"><div class="pill">{ftext}</div><div style="font-size:1.1em;font-weight:800;color:#1E293B;">Drücke auf <b>Wort anhören</b> und schreibe das Wort auf:</div></div>', unsafe_allow_html=True)

        tid = st.session_state.get("eingabe_version", 0)
        render_sprachausgabe_widget(ziel, w_obj.get("satz", ""))

        with st.form(key=f"form_{tid}", clear_on_submit=False, border=False):
            eingabe = st.text_input("Wort", key=f"in_{tid}", placeholder="Hier schreiben...", label_visibility="collapsed")
            c1, c2 = st.columns([2.2, 1])
            pruefen = c1.form_submit_button("✅ Fertig! Prüfen", type="primary", use_container_width=True)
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
