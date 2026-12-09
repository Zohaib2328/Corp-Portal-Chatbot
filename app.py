"""Corporate Portal Helpbot - client chat (Streamlit). Run: streamlit run app.py
Demo mode: pick a fictional client. In the portal the client comes from a signed token (see helpbot/api.py)."""
import os
import re
import time

import streamlit as st

try:        # Streamlit Cloud keeps secrets in st.secrets: expose them as environment variables, never in code
    for _k in st.secrets:
        if isinstance(st.secrets[_k], str):
            os.environ.setdefault(_k, st.secrets[_k])
except Exception:  # noqa: BLE001 - no secrets file locally
    pass

from helpbot.conversation import Session  # noqa: E402
from helpbot.i18n import detect_language  # noqa: E402
from helpbot.runtime import build, reload_if_changed  # noqa: E402

st.set_page_config(page_title="Corporate Portal Helpbot", page_icon="💬", layout="centered", initial_sidebar_state="collapsed")

START = {   # (icon + label, what is sent)
    "en": [("💸 Employees not paid", "Some of my employees did not get their salary"), ("⏳ Batch stuck", "My batch is stuck in processing"),
           ("📁 File won't upload", "My payment file will not upload"), ("🔐 Login or token problem", "I cannot log in to the portal"),
           ("🚨 Report fraud or a wrong payment", "I did not initiate this payment, I think it is fraud"), ("👤 Talk to a person", "I want to talk to a person")],
    "rur": [("💸 Tankhwah nahi mili", "Mere kuch employees ko tankhwah nahi mili"), ("⏳ Batch phans gaya", "Mera batch phans gaya hai"),
            ("📁 File upload nahi ho rahi", "File upload nahi ho rahi"), ("🔐 Login ya token ka masla", "Login nahi ho raha"),
            ("🚨 Fraud ya ghalat payment", "Ghalat banday ko payment chali gayi"), ("👤 Kisi shakhs se baat", "Kisi shakhs se baat")],
    "ur": [("💸 تنخواہ نہیں ملی", "تنخواہ نہیں ملی ادائیگی ناکام"), ("⏳ بیچ پھنس گیا", "بیچ پھنس گیا"), ("📁 فائل اپ لوڈ نہیں ہو رہی", "فائل اپ لوڈ کی غلطی"),
           ("🔐 لاگ ان کا مسئلہ", "لاگ ان لاک ہو گیا"), ("🚨 دھوکہ یا غلط ادائیگی", "غلط شخص کو ادائیگی ہو گئی"), ("👤 کسی فرد سے بات", "کسی فرد سے بات")],
}
TEXT = {"en": ("Describe the problem in your own words...", "Checking the knowledge base..."), "rur": ("Apna masla apne alfaaz mein likhein...", "Dekh raha hoon..."),
        "ur": ("اپنا مسئلہ اپنے الفاظ میں لکھیں...", "دیکھ رہا ہوں...")}
LANGS = {"Auto": None, "English": "en", "اردو": "ur", "Roman Urdu": "rur"}


@st.cache_resource
def system():
    return build()


mgr, store, bot = system()
reload_if_changed(mgr, bot)
cfg, ss = mgr.pack.config, st.session_state

st.markdown("""<style>
.block-container{max-width:780px;padding-top:1.2rem;padding-bottom:6rem}
header[data-testid="stHeader"]{background:transparent}
.hero{background:linear-gradient(135deg,#0B3D91 0%,#0F62FE 100%);color:#fff;border-radius:18px;padding:1.1rem 1.3rem;margin-bottom:.8rem;box-shadow:0 6px 18px rgba(15,98,254,.18)}
.hero h1{font-size:1.45rem;margin:0;color:#fff;font-weight:700}.hero p{margin:.25rem 0 0;opacity:.92;font-size:.95rem}
.demo{display:inline-block;background:rgba(255,255,255,.18);border-radius:999px;padding:1px 10px;font-size:.72rem;margin-left:.5rem;vertical-align:middle}
[data-testid="stChatMessage"]{border-radius:16px;padding:.7rem .9rem;margin-bottom:.4rem}
[data-testid="stChatMessageAvatarUser"]{background:#0F62FE}
.stButton>button{border-radius:12px;padding:.55rem .8rem;border:1px solid #cfd8e6;font-weight:500;text-align:left}
.stButton>button:hover{border-color:#0F62FE;color:#0F62FE}
.stButton>button[kind="primary"]{background:#0F62FE;color:#fff;border:none;font-weight:600}
.case{border-radius:14px;padding:.75rem 1rem;margin:.1rem 0 .6rem;border:1px solid #cfe0ff;background:#EEF4FF;border-left:6px solid #0F62FE}
.case.urgent{border-color:#ffd0d0;background:#FFF1F1;border-left-color:#D92D20}
.case b{font-size:1.02rem}.case small{color:#52606d}
.foot{color:#6b7785;font-size:.78rem;text-align:center;margin-top:.6rem}
html{scroll-behavior:smooth}
.stButton>button p,[data-testid="stPopover"] button p{white-space:normal;line-height:1.25;margin:0}
[data-testid="stChatMessage"],.case{animation:fade .25s ease-out}
@keyframes fade{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}
@media (max-width:640px){.hero{padding:.9rem 1rem}.hero h1{font-size:1.15rem}.hero p{font-size:.85rem}.block-container{padding-left:.7rem;padding-right:.7rem}
[data-testid="stHorizontalBlock"]{flex-wrap:nowrap!important;gap:.4rem!important}[data-testid="stColumn"]{min-width:0!important;flex:1 1 0!important}
.stButton>button{padding:.45rem .5rem;font-size:.88rem}}
</style>""", unsafe_allow_html=True)

# ---------- session ----------
if "sess" not in ss:
    ss.sess, ss.log, ss.client, ss.email, ss.lang = Session("CLIENT-A", user_id="demo-user"), [], "CLIENT-A", "", "Auto"
sess = ss.sess
lang = sess.language
if ss.lang != "Auto" and LANGS[ss.lang] != lang:
    lang = sess.language = LANGS[ss.lang]
rtl = lang == "ur"
st.markdown(f"<style>{'[data-testid=stChatMessage],[data-testid=stChatInput]{direction:rtl;text-align:right}' if rtl else ''}</style>", unsafe_allow_html=True)

# ---------- header + controls ----------
st.markdown(f'<div class="hero"><h1>💬 {cfg["bot_name"]}<span class="demo">DEMO · fictional data</span></h1>'
            '<p>Fast help with payments, batches, files and access. Describe the problem in your own words, no error code needed.</p></div>', unsafe_allow_html=True)
ss.lang = st.segmented_control("Language", list(LANGS), default=ss.lang, label_visibility="collapsed") or ss.lang
c2, c3, c4 = st.columns(3)
with c2.popover("📋 Track", use_container_width=True):
    ref = st.text_input("Case reference", placeholder="HB-2026-000001")
    if ref:
        c = store.get(ref.strip(), client_id=sess.client_id, actor="client")
        if c:
            st.success(f"{c['ref']}: {c['status'].replace('_', ' ')} · {mgr.pack.team_name(c['team'])} · priority {c['priority']}")
        else:
            st.warning("No case with that reference on your account.")
with c3.popover("✉️ Email", use_container_width=True):
    ss.email = sess.email = st.text_input("Your email", value=ss.email, placeholder="you@company.example")
    st.caption("Tickets you raise will also be sent to this address.")
with c4.popover("⚙️ Demo", use_container_width=True):
    client = st.selectbox("Demo client", ["CLIENT-A", "CLIENT-B", "CLIENT-C", "CLIENT-D"], index=["CLIENT-A", "CLIENT-B", "CLIENT-C", "CLIENT-D"].index(ss.client))
    if client != ss.client:
        ss.client, ss.sess, ss.log = client, Session(client, user_id="demo-user"), []
        st.rerun()
    if st.button("🗑️ New chat", use_container_width=True):
        ss.log, ss.sess = [], Session(ss.client, user_id="demo-user")
        st.rerun()


# ---------- rendering ----------
def typewriter(text: str) -> None:
    ph, acc, ws = st.empty(), "", re.findall(r"\S+\s*", text)
    for w in ws:
        acc += w
        ph.markdown(acc)
        time.sleep(min(0.012, 0.6 / max(len(ws), 1)))
    ph.markdown(text)


def body_of(reply) -> str:
    d = cfg.get(f"disclaimer_{lang}") or cfg.get("disclaimer_en", "")
    return reply.text.replace(d, "").strip()           # the disclaimer is shown once in the footer, not under every answer


def render(reply, i: int, live: bool = False, latest: bool = False) -> None:
    if reply.case_ref and reply.route:
        r = reply.route
        st.markdown(f'<div class="case {"urgent" if r.fast_path else ""}">{"🚨 " if r.fast_path else "✅ "}<b>Case {reply.case_ref}</b><br>'
                    f'<small>{mgr.pack.team_name(r.team)} · priority {r.priority} · first response within {r.sla_hours:g} h</small></div>', unsafe_allow_html=True)
    elif reply.kind == "urgent":
        st.markdown(f'<div class="case urgent">🚨 <b>This looks urgent</b><br><small>Hotline: {cfg.get("hotline", "")}</small></div>', unsafe_allow_html=True)
    if live:
        typewriter(body_of(reply))
    else:
        st.markdown(body_of(reply))
    if reply.evidence:
        with st.expander("🔎 Verify this answer · " + ", ".join(reply.sources)):
            for e in reply.evidence:
                st.markdown(f"**{e['id']}** · `{e['source']}`")
                st.text(e["text"])
                if e.get("roman"):
                    st.caption("Roman Urdu text shown above:")
                    st.text("\n".join(x for x in e["roman"].values() if x))
            st.caption(f"Quoted word for word from the knowledge pack, version {mgr.pack.fingerprint}.")
    if latest and reply.chips:
        cols = st.columns(min(len(reply.chips), 2))
        for j, chip in enumerate(reply.chips):
            if cols[j % len(cols)].button(chip, key=f"chip{i}_{j}", type="primary" if (j == 0 and reply.kind in {"urgent", "handoff_offer"}) else "secondary", use_container_width=True):
                ss.pending = chip
                st.rerun()
    if reply.kind == "answer" and reply.sources:
        st.feedback("thumbs", key=f"fb{i}", on_change=lambda i=i: store.add_feedback(sess.client_id, "up" if ss[f"fb{i}"] else "down", ss.log[i][1].sources[0]))


for i, (role, msg) in enumerate(ss.log):
    with st.chat_message(role, avatar="🧑‍💼" if role == "user" else "💬"):
        if role == "user":
            st.markdown(msg)
        else:
            render(msg, i, latest=i == len(ss.log) - 1)

typed = st.chat_input(TEXT.get(lang, TEXT["en"])[0], max_chars=cfg.get("limits", {}).get("max_message_chars", 2000))
text = typed or ss.pop("pending", None)

if not ss.log and not text:                                    # welcome: big tap targets instead of an empty box
    welcome = bot.greeting(lang)
    with st.chat_message("assistant", avatar="💬"):
        st.markdown(body_of(welcome))
    cards = START.get(lang, START["en"])
    cols = st.columns(2)
    for j, (label, send_text) in enumerate(cards):
        if cols[j % 2].button(label, key=f"card{j}", use_container_width=True):
            ss.pending = send_text
            st.rerun()

if text:
    ss.log.append(("user", text))
    with st.chat_message("user", avatar="🧑‍💼"):
        st.markdown(text)
    with st.chat_message("assistant", avatar="💬"):
        with st.spinner(TEXT.get(detect_language(text, lang), TEXT["en"])[1]):
            reply = bot.handle(sess, text)
        ss.log.append(("assistant", reply))
        render(reply, len(ss.log) - 1, live=True, latest=True)

st.markdown(f'<div class="foot">{cfg.get(f"disclaimer_{lang}") or cfg.get("disclaimer_en", "")}<br>Demo with fictional data. Please do not enter real personal or payment details.</div>', unsafe_allow_html=True)
