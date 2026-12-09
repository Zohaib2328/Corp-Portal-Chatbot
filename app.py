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

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

_stamp = str(max(f.stat().st_mtime_ns for f in Path(__file__).parent.glob("helpbot/*.py")))
if os.environ.get("HB_STAMP") != _stamp:                 # new code on disk: drop the old modules so a redeploy never serves stale behaviour
    for _m in [m for m in sys.modules if m == "helpbot" or m.startswith("helpbot.")]:
        del sys.modules[_m]
    os.environ["HB_STAMP"] = _stamp

from helpbot.conversation import Session  # noqa: E402
from helpbot.i18n import detect_language  # noqa: E402
from helpbot.runtime import build, reload_if_changed  # noqa: E402

st.set_page_config(page_title="Corporate Portal Helpbot", page_icon="💬", layout="centered", initial_sidebar_state="collapsed")

TEXT = {"en": ("Tell me what's going on...", "Thinking..."), "rur": ("Batayein kya masla hai...", "Dekh raha hoon..."), "ur": ("بتائیں کیا مسئلہ ہے...", "دیکھ رہا ہوں...")}


def code_version() -> str:
    from pathlib import Path
    return str(sorted((f.name, f.stat().st_mtime_ns) for f in Path(__file__).parent.glob("helpbot/*.py")))


@st.cache_resource
def system(version: str):                       # keyed on the source files: new code on disk means a fresh bot
    return build()


mgr, store, bot = system(code_version())
reload_if_changed(mgr, bot)
cfg, ss = mgr.pack.config, st.session_state

st.markdown("""<style>
.block-container{max-width:760px;padding-top:.8rem;padding-bottom:6rem}
header[data-testid="stHeader"]{background:transparent}
#MainMenu,footer,[data-testid="stToolbar"]{visibility:hidden}
.top{display:flex;align-items:center;gap:.6rem;padding:.2rem 0 .7rem;border-bottom:1px solid #e8edf3;margin-bottom:.9rem}
.logo{width:34px;height:34px;border-radius:10px;background:#0F62FE;color:#fff;display:flex;align-items:center;justify-content:center;font-size:1.05rem}
.top b{font-size:1.05rem;color:#14213d}.top small{display:block;color:#6b7785;font-size:.78rem;margin-top:-2px}
[data-testid="stChatMessage"]{border-radius:16px;padding:.65rem .9rem;margin-bottom:.35rem;background:transparent;unicode-bidi:plaintext;text-align:start}
[data-testid="stChatMessage"] p{unicode-bidi:plaintext;text-align:start}
[data-testid="stChatInput"] textarea{unicode-bidi:plaintext;text-align:start}
.case{border-radius:14px;padding:.7rem 1rem;margin:.1rem 0 .6rem;border:1px solid #cfe0ff;background:#EEF4FF;border-left:5px solid #0F62FE}
.case.urgent{border-color:#ffd0d0;background:#FFF1F1;border-left-color:#D92D20}
.case small{color:#52606d}
.foot{color:#8a95a3;font-size:.74rem;text-align:center;margin-top:.8rem}
.stButton>button{border-radius:12px;text-align:left}
.stButton>button p,[data-testid="stPopover"] button p{white-space:normal;line-height:1.25;margin:0}
html{scroll-behavior:smooth}
[data-testid="stChatMessage"],.case{animation:fade .25s ease-out}
@keyframes fade{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}
@media (max-width:640px){.block-container{padding-left:.7rem;padding-right:.7rem}[data-testid="stHorizontalBlock"]{flex-wrap:nowrap!important;gap:.4rem!important}[data-testid="stColumn"]:last-child{flex:0 0 52px!important;min-width:52px!important}[data-testid="stColumn"]:first-child{flex:1 1 0!important;min-width:0!important}}
</style>""", unsafe_allow_html=True)

# ---------- session ----------
if "sess" not in ss or not isinstance(ss.sess, Session):          # a chat from before an update is started fresh
    ss.sess, ss.log, ss.client, ss.email = Session("CLIENT-A", user_id="demo-user"), [], "CLIENT-A", ""
sess = ss.sess
lang = sess.language          # follows whatever language the client last wrote in

# ---------- header: a name and one small menu, nothing else ----------
h1, h2 = st.columns([6, 1], vertical_alignment="center")
h1.markdown(f'<div class="top" style="border:0;margin:0;padding:0"><div class="logo">💬</div><div><b>{cfg["bot_name"]}</b><small>Ask anything about Corporate Portal</small></div></div>', unsafe_allow_html=True)
with h2.popover("⋯", use_container_width=True):
    ref = st.text_input("Track a case", placeholder="HB-2026-000001")
    if ref:
        c = store.get(ref.strip(), client_id=sess.client_id, actor="client")
        if c:
            st.success(f"{c['ref']}: {c['status'].replace('_', ' ')} · {mgr.pack.team_name(c['team'])} · priority {c['priority']}")
        else:
            st.warning("No case with that reference on your account.")
    ss.email = sess.email = st.text_input("Email for ticket copies", value=ss.email, placeholder="you@company.example")
    st.caption("Demo settings")
    from helpbot import vision
    st.caption("Picture readers: " + (", ".join(vision.available()) or "none installed"))
    client = st.selectbox("Demo client", ["CLIENT-A", "CLIENT-B", "CLIENT-C", "CLIENT-D"], index=["CLIENT-A", "CLIENT-B", "CLIENT-C", "CLIENT-D"].index(ss.client))
    if client != ss.client:
        ss.client, ss.sess, ss.log = client, Session(client, user_id="demo-user"), []
        st.rerun()
    if st.button("🗑️ New chat", use_container_width=True):
        ss.log, ss.sess = [], Session(ss.client, user_id="demo-user")
        st.rerun()
st.markdown('<div class="top" style="margin-top:.5rem"></div>', unsafe_allow_html=True)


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
    if latest and reply.chips and cfg.get("quick_replies", False):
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

typed = st.chat_input("Ask a question, report a problem, or attach a screenshot...", max_chars=cfg.get("limits", {}).get("max_message_chars", 2000),
                      accept_file=True, file_type=["png", "jpg", "jpeg", "webp"])
shot = None
if typed and not isinstance(typed, str):                       # text plus an optional screenshot
    shot = typed.files[0] if typed.files else None
    typed = (typed.text or "").strip() or None
text = typed or ss.pop("pending", None)
if shot is not None and not text:
    text = ""

if not ss.log and text is None and shot is None:                                    # a plain, friendly opening: the client just starts typing
    with st.chat_message("assistant", avatar="💬"):
        st.markdown(body_of(bot.greeting(lang)))

if text is not None or shot is not None:
    ss.log.append(("user", ((text or "") + ("\n\n📎 *screenshot attached*" if shot is not None else "")).strip()))
    with st.chat_message("user", avatar="🧑‍💼"):
        st.markdown(text or "")
        if shot is not None:
            st.image(shot, width=260)
    with st.chat_message("assistant", avatar="💬"):
        with st.spinner(TEXT.get(detect_language(text or "", lang), TEXT["en"])[1]):
            if shot is not None:
                reply = bot.handle_image(sess, shot.getvalue(), text or "")
            else:
                reply = bot.handle(sess, text)
        ss.log.append(("assistant", reply))
        render(reply, len(ss.log) - 1, live=True, latest=True)

st.markdown(f'<div class="foot">{cfg.get(f"disclaimer_{lang}") or cfg.get("disclaimer_en", "")} · Demo with fictional data, please enter no real details.</div>', unsafe_allow_html=True)
