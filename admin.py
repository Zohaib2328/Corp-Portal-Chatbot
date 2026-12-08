"""Corporate Portal Helpbot - admin app. Run: HELPBOT_ADMIN_PASSWORD=... streamlit run admin.py"""
import hmac
import os

import pandas as pd
import streamlit as st

from helpbot.cases import STATUSES
from helpbot.notify import build_message
from helpbot.runtime import build, reload_if_changed

st.set_page_config(page_title="Helpbot Admin", page_icon="🛠️", layout="wide")
pw = os.getenv("HELPBOT_ADMIN_PASSWORD")
if not pw:
    st.error("Set HELPBOT_ADMIN_PASSWORD to use the admin app.")
    st.stop()
if not st.session_state.get("ok"):
    entered = st.text_input("Admin password", type="password")
    if entered and hmac.compare_digest(entered, pw):
        st.session_state.ok = True
        st.rerun()
    st.stop()


@st.cache_resource
def system():
    return build()


mgr, store, bot = system()
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["Case queue", "Data health", "Routing", "Knowledge gaps", "Analytics", "Answer audit"])

with tab1:
    cases = store.list()
    risk = {c["ref"] for c in store.breach_risk()}
    st.metric("Open cases at SLA risk", len(risk))
    df = pd.DataFrame(cases)
    if df.empty:
        st.info("No cases yet.")
    else:
        df["sla_risk"] = df["ref"].isin(risk)
        st.dataframe(df[["ref", "created_at", "priority", "severity", "category", "team", "status", "client_id", "notified", "sla_risk"]], width="stretch")
        pick = st.selectbox("Open a case", df["ref"])
        c = store.get(pick, actor="admin")
        st.markdown(f"**{c['ref']}**  ·  {c['category']} · {c['severity']} · {c['priority']} · {c['team']}")
        st.text(c["summary"])
        if not c["notified"]:
            st.warning(f"Notification failed: {c['notify_error']}")
        st.json(build_message(mgr.pack, c), expanded=False)
        new = st.selectbox("Status", STATUSES, index=STATUSES.index(c["status"]))
        if st.button("Update status"):
            store.set_status(pick, new, "admin")
            st.rerun()
        with st.expander("Transcript and audit trail"):
            st.json(c["transcript"])
            st.dataframe(pd.DataFrame(store.events(pick)))

with tab2:
    if st.button("Reload data pack"):
        changed, problems = reload_if_changed(mgr, bot)
        (st.error("Rejected, old pack still serving:\n- " + "\n- ".join(problems)) if problems else st.success("Reloaded." if changed else "No changes."))
    st.json(mgr.health())
    snap = st.selectbox("Roll back to snapshot", mgr.snapshots())
    if st.button("Roll back"):
        mgr.rollback(snap)
        bot.set_pack(mgr.pack)
        st.success(f"Rolled back to {snap}")

with tab3:
    st.dataframe(pd.DataFrame(mgr.pack.routing.values())[["category", "default_team", "default_severity", "sla_hours", "complaint_class", "min_grounding"]], width="stretch")
    st.caption("Edit knowledge_pack/*.csv and press Reload. Nothing here needs code changes.")

with tab4:
    gaps = pd.read_sql_query("SELECT ts, language, category, question FROM gaps ORDER BY id DESC", store.db)
    st.dataframe(gaps, width="stretch")
    st.caption("Questions the pack could not answer. Add an FAQ, issue or error code for the common ones.")

with tab5:
    cs = pd.DataFrame(store.list())
    if not cs.empty:
        st.bar_chart(cs["category"].value_counts())
        st.bar_chart(cs["priority"].value_counts())
        st.metric("Notification failures", int((cs["notified"] == 0).sum()))
    fb = pd.read_sql_query("SELECT value, COUNT(*) n FROM feedback GROUP BY value", store.db)
    st.dataframe(fb)

with tab6:
    q = st.text_input("Find answers mentioning (error code, policy id, word)")
    ans = pd.read_sql_query("SELECT id, ts, client_id, question, answer, evidence, pack FROM answers WHERE answer LIKE ? OR evidence LIKE ? ORDER BY id DESC LIMIT 200", store.db, params=(f"%{q}%", f"%{q}%"))
    st.dataframe(ans[["ts", "client_id", "question", "answer", "pack"]], width="stretch")
    if not ans.empty:
        pick = st.selectbox("Inspect answer", ans["id"])
        st.json(ans[ans["id"] == pick].iloc[0]["evidence"])
        st.caption("`pack` is the data version that produced the answer. Compare it with the current version in Data health.")
