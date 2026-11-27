"""
Student Project Proposal Evaluator — Streamlit App
Full-featured UI with Admin & User Dashboards.
"""

import json
import time
import streamlit as st
from database import (
    init_db,
    create_proposal,
    save_evaluation,
    get_proposal,
    decide_proposal,
    list_user_proposals,
    list_all_proposals,
    dashboard_stats,
    get_connection,
)
from auth import authenticate, register_user, ensure_admin, change_password
from workflow import evaluate
from config import settings
import requests

# ─────────────────────────── page config ───────────────────────────
st.set_page_config(
    page_title="ProjectEval — Student Proposal Evaluator",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────── global CSS ────────────────────────────
st.markdown(
    """
    <style>
    /* ---- fonts & base ---- */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    html, body, [class*="css"]  { font-family: 'Inter', sans-serif; }

    /* ---- sidebar ---- */
    section[data-testid="stSidebar"] {
        background: linear-gradient(160deg, #0f0c29, #302b63, #24243e);
    }
    section[data-testid="stSidebar"] * { color: #e0d9ff !important; }
    section[data-testid="stSidebar"] .stButton>button {
        background: rgba(255,255,255,0.08);
        border: 1px solid rgba(255,255,255,0.18);
        border-radius: 10px;
        color: #e0d9ff !important;
        width: 100%;
        margin-bottom: 4px;
        transition: background 0.2s;
    }
    section[data-testid="stSidebar"] .stButton>button:hover {
        background: rgba(255,255,255,0.18);
    }

    /* ---- hero banner ---- */
    .hero-banner {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 16px;
        padding: 2rem 2.5rem;
        margin-bottom: 1.5rem;
        color: white;
    }
    .hero-banner h1 { font-size: 2rem; font-weight: 700; margin: 0; }
    .hero-banner p  { font-size: 1.05rem; margin: .4rem 0 0; opacity: .88; }

    /* ---- metric cards ---- */
    .metric-card {
        background: white;
        border-radius: 14px;
        padding: 1.4rem 1.6rem;
        box-shadow: 0 2px 12px rgba(0,0,0,.07);
        border-left: 5px solid #667eea;
        margin-bottom: .8rem;
    }
    .metric-card.green  { border-left-color: #22c55e; }
    .metric-card.red    { border-left-color: #ef4444; }
    .metric-card.amber  { border-left-color: #f59e0b; }
    .metric-card.purple { border-left-color: #8b5cf6; }
    .metric-card .label { font-size: .8rem; text-transform: uppercase; letter-spacing:.05em; color:#64748b; font-weight:600; }
    .metric-card .value { font-size: 2rem; font-weight: 700; color: #1e293b; line-height:1.1; }
    .metric-card .sub   { font-size: .78rem; color: #94a3b8; margin-top:.2rem; }

    /* ---- proposal cards ---- */
    .proposal-card {
        background: white;
        border-radius: 14px;
        padding: 1.2rem 1.5rem;
        box-shadow: 0 2px 10px rgba(0,0,0,.06);
        margin-bottom: .8rem;
        border: 1px solid #f1f5f9;
        transition: box-shadow .2s;
    }
    .proposal-card:hover { box-shadow: 0 4px 20px rgba(0,0,0,.12); }
    .proposal-card .title { font-size: 1rem; font-weight: 600; color: #1e293b; }
    .proposal-card .meta  { font-size: .78rem; color: #64748b; margin-top:.25rem; }

    /* ---- status badges ---- */
    .badge {
        display: inline-block;
        padding: .18rem .7rem;
        border-radius: 999px;
        font-size: .72rem;
        font-weight: 600;
        letter-spacing: .03em;
        text-transform: uppercase;
    }
    .badge-submitted { background:#dbeafe; color:#1d4ed8; }
    .badge-evaluated { background:#fef9c3; color:#854d0e; }
    .badge-approved  { background:#dcfce7; color:#15803d; }
    .badge-rejected  { background:#fee2e2; color:#991b1b; }

    /* ---- form cards ---- */
    .form-card {
        background: white;
        border-radius: 16px;
        padding: 2rem;
        box-shadow: 0 4px 24px rgba(0,0,0,.08);
        margin-bottom: 1rem;
    }

    /* ---- auth container ---- */
    .auth-container {
        max-width: 460px;
        margin: 3rem auto;
        background: white;
        border-radius: 20px;
        padding: 2.5rem 2.5rem 2rem;
        box-shadow: 0 8px 40px rgba(102,126,234,.18);
    }
    .auth-container h2 { text-align:center; color:#1e293b; margin-bottom:1.5rem; }

    /* ---- section header ---- */
    .section-header {
        font-size: 1.25rem;
        font-weight: 700;
        color: #1e293b;
        margin-bottom: 1rem;
        display: flex;
        align-items: center;
        gap: .5rem;
    }

    /* ---- divider ---- */
    .styled-divider { border: none; border-top: 1.5px solid #f1f5f9; margin: 1.2rem 0; }

    /* ---- score ring ---- */
    .score-ring {
        width: 80px; height: 80px; border-radius: 50%;
        background: conic-gradient(#667eea calc(var(--pct) * 1%), #f1f5f9 0);
        display: flex; align-items: center; justify-content: center;
        font-size: 1.3rem; font-weight: 700; color: #1e293b;
        box-shadow: 0 2px 8px rgba(0,0,0,.12);
        margin: 0 auto 1rem;
    }

    /* ---- tab ---- */
    div[data-baseweb="tab-list"] { gap: .4rem; }
    div[data-baseweb="tab"] {
        border-radius: 8px 8px 0 0;
        font-weight: 500;
    }

    /* buttons */
    .stButton>button[kind="primary"] {
        background: linear-gradient(135deg, #667eea, #764ba2);
        border: none;
        border-radius: 10px;
        font-weight: 600;
    }
    .stButton>button[kind="primary"]:hover {
        background: linear-gradient(135deg, #5a6fd8, #6a3f96);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ─────────────────────────── DB bootstrap ──────────────────────────
init_db()
ensure_admin()

# ─────────────────────────── session state ─────────────────────────
if "user" not in st.session_state:
    st.session_state.user = None
if "page" not in st.session_state:
    st.session_state.page = "home"


# ═══════════════════════════════════════════════════════════════════
#  HELPERS
# ═══════════════════════════════════════════════════════════════════

def _badge(status: str) -> str:
    cls = {
        "submitted": "badge-submitted",
        "evaluated": "badge-evaluated",
        "approved":  "badge-approved",
        "rejected":  "badge-rejected",
    }.get(status, "badge-submitted")
    return f'<span class="badge {cls}">{status}</span>'


def _notify_n8n(webhook: str, payload: dict):
    """Fire-and-forget n8n notification — never crashes the app."""
    try:
        requests.post(webhook, json=payload, timeout=4)
    except Exception:
        pass


def _list_users():
    con = get_connection()
    rows = con.execute(
        "SELECT id, name, username, email, role, created_at FROM users ORDER BY created_at DESC"
    ).fetchall()
    con.close()
    return [dict(r) for r in rows]


def _delete_user(uid: str):
    con = get_connection()
    con.execute("DELETE FROM proposals WHERE user_id=?", (uid,))
    con.execute("DELETE FROM users WHERE id=?", (uid,))
    con.commit()
    con.close()


def _get_audit_log(limit: int = 50):
    con = get_connection()
    rows = con.execute(
        "SELECT * FROM audit_log ORDER BY created_at DESC LIMIT ?", (limit,)
    ).fetchall()
    con.close()
    return [dict(r) for r in rows]


# ═══════════════════════════════════════════════════════════════════
#  AUTH PAGES
# ═══════════════════════════════════════════════════════════════════

def page_login():
    st.markdown(
        """
        <div style="text-align:center; padding: 2rem 0 1rem;">
            <div style="font-size:4rem;">🎓</div>
            <h1 style="font-size:2rem;font-weight:700;color:#1e293b;margin:.4rem 0 .2rem;">ProjectEval</h1>
            <p style="color:#64748b;font-size:1.05rem;">Student Project Proposal Evaluator</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_login, tab_register = st.tabs(["🔐 Sign In", "📝 Create Account"])

    with tab_login:
        with st.form("login_form"):
            st.markdown("#### Welcome back")
            username = st.text_input("Username", placeholder="your_username")
            password = st.text_input("Password", type="password", placeholder="••••••••")
            submitted = st.form_submit_button("Sign In", type="primary", use_container_width=True)
            if submitted:
                if not username or not password:
                    st.error("Please fill in both fields.")
                else:
                    user = authenticate(username.strip(), password)
                    if user:
                        st.session_state.user = user
                        st.session_state.page = "admin_dashboard" if user["role"] == "admin" else "user_dashboard"
                        st.rerun()
                    else:
                        st.error("❌ Invalid username or password.")
        st.caption("**Default admin:** username `admin` / password `Admin@123`")

    with tab_register:
        with st.form("register_form"):
            st.markdown("#### Join ProjectEval")
            col1, col2 = st.columns(2)
            with col1:
                name = st.text_input("Full Name", placeholder="Jane Doe")
            with col2:
                reg_username = st.text_input("Username", placeholder="jane_doe")
            email = st.text_input("Email", placeholder="jane@university.edu")
            reg_pass = st.text_input("Password", type="password", placeholder="Min 8 characters")
            reg_pass2 = st.text_input("Confirm Password", type="password", placeholder="Repeat password")
            reg_btn = st.form_submit_button("Create Account", type="primary", use_container_width=True)
            if reg_btn:
                if not all([name, reg_username, email, reg_pass, reg_pass2]):
                    st.error("All fields are required.")
                elif reg_pass != reg_pass2:
                    st.error("Passwords do not match.")
                elif len(reg_pass) < 8:
                    st.error("Password must be at least 8 characters.")
                else:
                    ok, msg = register_user(name.strip(), reg_username.strip(), email.strip(), reg_pass)
                    if ok:
                        st.success(f"✅ {msg}")
                    else:
                        st.error(f"❌ {msg}")


# ═══════════════════════════════════════════════════════════════════
#  SIDEBAR  (authenticated)
# ═══════════════════════════════════════════════════════════════════

def render_sidebar():
    user = st.session_state.user
    with st.sidebar:
        st.markdown(
            f"""
            <div style="text-align:center; padding:1.2rem 0 .6rem;">
                <div style="font-size:3rem;">{'🛡️' if user['role']=='admin' else '🎓'}</div>
                <div style="font-size:1rem;font-weight:600;">{user['name']}</div>
                <div style="font-size:.78rem;opacity:.7;">@{user['username']}</div>
                <div style="margin-top:.4rem;background:rgba(255,255,255,.12);
                            border-radius:999px;display:inline-block;
                            padding:.12rem .7rem;font-size:.7rem;font-weight:600;
                            text-transform:uppercase;letter-spacing:.06em;">
                    {user['role']}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("---")

        if user["role"] == "admin":
            st.markdown('<div style="font-size:.7rem;text-transform:uppercase;letter-spacing:.08em;opacity:.6;margin-bottom:.4rem;">Admin</div>', unsafe_allow_html=True)
            if st.button("📊 Dashboard", key="nav_admin_dash"):
                st.session_state.page = "admin_dashboard"; st.rerun()
            if st.button("📋 All Proposals", key="nav_all_props"):
                st.session_state.page = "admin_proposals"; st.rerun()
            if st.button("👥 Manage Users", key="nav_users"):
                st.session_state.page = "admin_users"; st.rerun()
            if st.button("📜 Audit Log", key="nav_audit"):
                st.session_state.page = "admin_audit"; st.rerun()
            st.markdown("---")

        st.markdown('<div style="font-size:.7rem;text-transform:uppercase;letter-spacing:.08em;opacity:.6;margin-bottom:.4rem;">My Account</div>', unsafe_allow_html=True)
        if st.button("🏠 My Dashboard", key="nav_user_dash"):
            st.session_state.page = "user_dashboard"; st.rerun()
        if st.button("➕ Submit Proposal", key="nav_submit"):
            st.session_state.page = "submit_proposal"; st.rerun()
        if st.button("📁 My Proposals", key="nav_my_props"):
            st.session_state.page = "my_proposals"; st.rerun()
        if st.button("⚙️ Settings", key="nav_settings"):
            st.session_state.page = "settings"; st.rerun()

        st.markdown("---")
        if st.button("🚪 Sign Out", key="nav_signout"):
            st.session_state.user = None
            st.session_state.page = "home"
            st.rerun()


# ═══════════════════════════════════════════════════════════════════
#  ADMIN DASHBOARD
# ═══════════════════════════════════════════════════════════════════

def page_admin_dashboard():
    stats = dashboard_stats()
    total_users = len(_list_users())

    st.markdown(
        f"""
        <div class="hero-banner">
            <h1>🛡️ Admin Dashboard</h1>
            <p>System overview · Manage proposals, users and audit logs</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── KPI row
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        st.markdown(f'<div class="metric-card purple"><div class="label">Total Proposals</div><div class="value">{stats["total"]}</div><div class="sub">All time</div></div>', unsafe_allow_html=True)
    with c2:
        st.markdown(f'<div class="metric-card amber"><div class="label">Pending Review</div><div class="value">{stats["pending"]}</div><div class="sub">Awaiting mentor</div></div>', unsafe_allow_html=True)
    with c3:
        st.markdown(f'<div class="metric-card green"><div class="label">Approved</div><div class="value">{stats["approved"]}</div><div class="sub">Mentor approved</div></div>', unsafe_allow_html=True)
    with c4:
        st.markdown(f'<div class="metric-card red"><div class="label">Rejected</div><div class="value">{stats["rejected"]}</div><div class="sub">Needs revision</div></div>', unsafe_allow_html=True)
    with c5:
        st.markdown(f'<div class="metric-card"><div class="label">Registered Users</div><div class="value">{total_users}</div><div class="sub">Students + admins</div></div>', unsafe_allow_html=True)

    st.markdown("<hr class='styled-divider'>", unsafe_allow_html=True)

    left, right = st.columns([2, 1])

    with left:
        st.markdown('<div class="section-header">📋 Recent Proposals</div>', unsafe_allow_html=True)
        proposals = list_all_proposals()[:8]
        if not proposals:
            st.info("No proposals submitted yet.")
        for p in proposals:
            with st.container():
                st.markdown(
                    f"""
                    <div class="proposal-card">
                        <div class="title">{p['title']}</div>
                        <div class="meta">
                            👤 {p.get('student_name','—')} &nbsp;·&nbsp;
                            🕐 {p['created_at'][:10]} &nbsp;·&nbsp;
                            {_badge(p['status'])}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if st.button("🔍 View", key=f"adm_view_{p['id']}"):
                    st.session_state["view_proposal_id"] = p["id"]
                    st.session_state.page = "admin_proposals"
                    st.rerun()

    with right:
        st.markdown('<div class="section-header">⚡ Quick Actions</div>', unsafe_allow_html=True)
        if st.button("📋 All Proposals", use_container_width=True):
            st.session_state.page = "admin_proposals"; st.rerun()
        if st.button("👥 Manage Users", use_container_width=True):
            st.session_state.page = "admin_users"; st.rerun()
        if st.button("📜 Audit Log", use_container_width=True):
            st.session_state.page = "admin_audit"; st.rerun()

        st.markdown('<div class="section-header" style="margin-top:1.5rem;">📡 n8n Webhooks</div>', unsafe_allow_html=True)
        st.code(settings.n8n_submission_webhook, language="text")
        st.code(settings.n8n_approval_webhook, language="text")


# ═══════════════════════════════════════════════════════════════════
#  ADMIN — ALL PROPOSALS
# ═══════════════════════════════════════════════════════════════════

def page_admin_proposals():
    st.markdown(
        '<div class="hero-banner"><h1>📋 All Proposals</h1><p>Review, evaluate and record mentor decisions</p></div>',
        unsafe_allow_html=True,
    )

    proposals = list_all_proposals()

    # Filters
    col_f1, col_f2, col_f3 = st.columns([2, 1, 1])
    with col_f1:
        search = st.text_input("🔍 Search by title or student", placeholder="Type to filter…")
    with col_f2:
        status_filter = st.selectbox("Status", ["All", "submitted", "evaluated", "approved", "rejected"])
    with col_f3:
        sort_order = st.selectbox("Sort", ["Newest first", "Oldest first"])

    if search:
        proposals = [p for p in proposals if search.lower() in p["title"].lower() or search.lower() in (p.get("student_name") or "").lower()]
    if status_filter != "All":
        proposals = [p for p in proposals if p["status"] == status_filter]
    if sort_order == "Oldest first":
        proposals = list(reversed(proposals))

    if not proposals:
        st.info("No proposals match your filters.")
        return

    # Determine if we need to open a specific proposal
    open_id = st.session_state.pop("view_proposal_id", None)

    for p in proposals:
        with st.expander(
            f"{'🟡' if p['status']=='evaluated' else '🟢' if p['status']=='approved' else '🔴' if p['status']=='rejected' else '⚪'} "
            f"{p['title']}  —  {p.get('student_name','?')}  |  {p['status'].upper()}",
            expanded=(p["id"] == open_id),
        ):
            _render_proposal_detail_admin(p)


def _render_proposal_detail_admin(p: dict):
    left, right = st.columns([3, 2])

    with left:
        st.markdown(f"**Submitted:** {p['created_at'][:16]}  &nbsp;·&nbsp;  **Updated:** {p['updated_at'][:16]}", unsafe_allow_html=True)
        st.markdown(f"**Student:** {p.get('student_name','—')} | **Email:** {p.get('student_email','—')}")
        with st.expander("📄 Proposal Text"):
            st.write(p["content"])

        ev = p.get("evaluation")
        if ev:
            st.markdown("### 🤖 AI Evaluation")
            score = ev.get("average_score", 0.0)
            pct = int(score / 5 * 100)
            st.markdown(
                f'<div class="score-ring" style="--pct:{pct};">{score:.1f}</div>',
                unsafe_allow_html=True,
            )
            st.markdown(ev.get("combined_review", ""))

            tabs = st.tabs(["📊 Analyst", "💰 Budget", "🔧 Technical", "📚 Citations"])
            agent_reviews = ev.get("agent_reviews") or {}
            with tabs[0]:
                st.write(agent_reviews.get("analyst", "No analyst report."))
            with tabs[1]:
                st.write(agent_reviews.get("budget", "No budget report."))
            with tabs[2]:
                st.write(agent_reviews.get("technical", "Not available (A2A service offline)."))
            with tabs[3]:
                citations = ev.get("citations") or []
                if citations:
                    for c in citations:
                        st.markdown(f"- **{c['source']}** › {c['section']}  (score {c['score']:.3f})")
                else:
                    st.info("No RAG citations found.")

            conflicts = ev.get("conflicts") or []
            if conflicts:
                st.warning("⚠️ **Flagged issues:**\n" + "\n".join(f"- {c}" for c in conflicts))
        else:
            # Run evaluation button
            st.info("No AI evaluation yet.")
            if st.button("🤖 Run AI Evaluation", key=f"run_eval_{p['id']}", type="primary"):
                with st.spinner("Running multi-agent evaluation… this may take 30–90 s"):
                    try:
                        result = evaluate(p["content"])
                        save_evaluation(p["id"], result)
                        _notify_n8n(settings.n8n_submission_webhook, {
                            "evaluation_id": p["id"],
                            "title": p["title"],
                            "student": p.get("student_name"),
                            "verdict": result.get("verdict"),
                        })
                        st.success("✅ Evaluation complete.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Evaluation failed: {exc}")

    with right:
        st.markdown("### 👨‍🏫 Mentor Decision")
        st.caption("AI output is advisory. A mentor must approve or request revisions.")

        mentor = st.text_input("Mentor name", key=f"mentor_{p['id']}")
        notes  = st.text_area("Decision notes", key=f"notes_{p['id']}", height=100)

        if p["status"] == "evaluated":
            col_a, col_r = st.columns(2)
            with col_a:
                if st.button("✅ Approve", key=f"approve_{p['id']}", type="primary", use_container_width=True):
                    if not mentor.strip():
                        st.error("Enter mentor name.")
                    else:
                        decide_proposal(p["id"], "approved", mentor.strip(), notes.strip())
                        _notify_n8n(settings.n8n_approval_webhook, {
                            "evaluation_id": p["id"],
                            "decision": "approved",
                            "mentor": mentor.strip(),
                            "notes": notes.strip(),
                        })
                        st.success("✅ Proposal approved.")
                        st.rerun()
            with col_r:
                if st.button("❌ Reject", key=f"reject_{p['id']}", use_container_width=True):
                    if not mentor.strip() or not notes.strip():
                        st.error("Enter mentor name and revision notes.")
                    else:
                        decide_proposal(p["id"], "rejected", mentor.strip(), notes.strip())
                        st.warning("🔄 Revision requested.")
                        st.rerun()

        elif p["status"] in ("approved", "rejected"):
            icon = "✅" if p["status"] == "approved" else "❌"
            st.success(f"{icon} **Decision:** {p['status'].title()}")
            st.write(f"**Mentor:** {p.get('mentor','—')}")
            if p.get("decision_notes"):
                st.write(p["decision_notes"])
            st.caption("n8n webhook sent on decision.")
            st.code(settings.n8n_approval_webhook, language="text")
        else:
            st.info("Run the AI evaluation before recording a mentor decision.")


# ═══════════════════════════════════════════════════════════════════
#  ADMIN — MANAGE USERS
# ═══════════════════════════════════════════════════════════════════

def page_admin_users():
    st.markdown(
        '<div class="hero-banner"><h1>👥 Manage Users</h1><p>View, search and manage registered accounts</p></div>',
        unsafe_allow_html=True,
    )

    users = _list_users()
    search = st.text_input("🔍 Search users", placeholder="Name, username or email…")
    if search:
        users = [u for u in users if search.lower() in u["name"].lower()
                 or search.lower() in u["username"].lower()
                 or search.lower() in u["email"].lower()]

    st.markdown(f"**{len(users)} user(s) found**")
    st.markdown("<hr class='styled-divider'>", unsafe_allow_html=True)

    current_user_id = st.session_state.user["id"]

    for u in users:
        is_self = u["id"] == current_user_id
        with st.container():
            c1, c2, c3, c4 = st.columns([3, 2, 1, 1])
            with c1:
                role_icon = "🛡️" if u["role"] == "admin" else "🎓"
                st.markdown(f"{role_icon} **{u['name']}** `@{u['username']}`")
                st.caption(f"📧 {u['email']} · joined {u['created_at'][:10]}")
            with c2:
                st.caption(f"Role: **{u['role']}**")
                # Proposal count
                proposals = list_user_proposals(u["id"])
                st.caption(f"Proposals: {len(proposals)}")
            with c3:
                # Promote/demote
                if not is_self:
                    new_role = "user" if u["role"] == "admin" else "admin"
                    label = "⬇️ Demote" if u["role"] == "admin" else "⬆️ Promote"
                    if st.button(label, key=f"role_{u['id']}", use_container_width=True):
                        con = get_connection()
                        con.execute("UPDATE users SET role=? WHERE id=?", (new_role, u["id"]))
                        con.commit(); con.close()
                        st.rerun()
                else:
                    st.caption("(you)")
            with c4:
                if not is_self:
                    if st.button("🗑️ Delete", key=f"del_{u['id']}", use_container_width=True):
                        _delete_user(u["id"])
                        st.rerun()
            st.markdown("<hr class='styled-divider'>", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════
#  ADMIN — AUDIT LOG
# ═══════════════════════════════════════════════════════════════════

def page_admin_audit():
    st.markdown(
        '<div class="hero-banner"><h1>📜 Audit Log</h1><p>Full activity history for compliance and review</p></div>',
        unsafe_allow_html=True,
    )

    logs = _get_audit_log(100)
    if not logs:
        st.info("No audit events yet.")
        return

    action_icons = {
        "AI_EVALUATION": "🤖",
        "APPROVED": "✅",
        "REJECTED": "❌",
    }

    for entry in logs:
        icon = action_icons.get(entry.get("action", ""), "📌")
        with st.container():
            c1, c2, c3 = st.columns([3, 2, 2])
            with c1:
                st.markdown(f"{icon} **{entry.get('action','—')}** · Proposal `{(entry.get('proposal_id') or '')[:8]}…`")
                if entry.get("details"):
                    st.caption(entry["details"])
            with c2:
                st.caption(f"Actor: {entry.get('actor','—')}")
            with c3:
                st.caption(entry.get("created_at", "")[:16])
            st.markdown("<hr class='styled-divider'>", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════
#  USER DASHBOARD
# ═══════════════════════════════════════════════════════════════════

def page_user_dashboard():
    user = st.session_state.user
    proposals = list_user_proposals(user["id"])

    total  = len(proposals)
    done   = sum(1 for p in proposals if p["status"] == "approved")
    pending = sum(1 for p in proposals if p["status"] in ("submitted", "evaluated"))
    rejected = sum(1 for p in proposals if p["status"] == "rejected")

    st.markdown(
        f"""
        <div class="hero-banner">
            <h1>🎓 Welcome, {user['name']}!</h1>
            <p>Track your project proposals and AI evaluation results</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(f'<div class="metric-card purple"><div class="label">Total Submitted</div><div class="value">{total}</div><div class="sub">proposals</div></div>', unsafe_allow_html=True)
    with c2:
        st.markdown(f'<div class="metric-card amber"><div class="label">Under Review</div><div class="value">{pending}</div><div class="sub">awaiting mentor</div></div>', unsafe_allow_html=True)
    with c3:
        st.markdown(f'<div class="metric-card green"><div class="label">Approved</div><div class="value">{done}</div><div class="sub">proposals</div></div>', unsafe_allow_html=True)
    with c4:
        st.markdown(f'<div class="metric-card red"><div class="label">Need Revision</div><div class="value">{rejected}</div><div class="sub">proposals</div></div>', unsafe_allow_html=True)

    st.markdown("<hr class='styled-divider'>", unsafe_allow_html=True)

    left, right = st.columns([2, 1])

    with left:
        st.markdown('<div class="section-header">📋 My Recent Proposals</div>', unsafe_allow_html=True)
        if not proposals:
            st.info("You haven't submitted any proposals yet.")
            if st.button("➕ Submit Your First Proposal", type="primary"):
                st.session_state.page = "submit_proposal"; st.rerun()
        else:
            for p in proposals[:5]:
                st.markdown(
                    f"""
                    <div class="proposal-card">
                        <div class="title">{p['title']}</div>
                        <div class="meta">
                            🕐 {p['created_at'][:10]} &nbsp;·&nbsp; {_badge(p['status'])}
                            {'&nbsp;·&nbsp; Score: ' + str(p['evaluation']['average_score']) + '/5' if p.get('evaluation') else ''}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if st.button("View Details", key=f"ud_view_{p['id']}"):
                    st.session_state["my_view_id"] = p["id"]
                    st.session_state.page = "my_proposals"
                    st.rerun()

    with right:
        st.markdown('<div class="section-header">⚡ Quick Actions</div>', unsafe_allow_html=True)
        if st.button("➕ Submit New Proposal", type="primary", use_container_width=True):
            st.session_state.page = "submit_proposal"; st.rerun()
        if st.button("📁 View All My Proposals", use_container_width=True):
            st.session_state.page = "my_proposals"; st.rerun()
        if st.button("⚙️ Account Settings", use_container_width=True):
            st.session_state.page = "settings"; st.rerun()

        st.markdown('<div class="section-header" style="margin-top:1.5rem;">📖 Submission Tips</div>', unsafe_allow_html=True)
        st.info(
            "✅ **Team size:** 2–4 students\n\n"
            "✅ **Duration:** 8–12 weeks\n\n"
            "✅ **Budget:** Under ₹15,000\n\n"
            "✅ Mention open-source tools\n\n"
            "✅ Include measurable outcomes"
        )


# ═══════════════════════════════════════════════════════════════════
#  SUBMIT PROPOSAL
# ═══════════════════════════════════════════════════════════════════

def page_submit_proposal():
    user = st.session_state.user
    st.markdown(
        '<div class="hero-banner"><h1>➕ Submit a Proposal</h1><p>Write your project idea and let the AI evaluate it</p></div>',
        unsafe_allow_html=True,
    )

    with st.form("submit_form"):
        title = st.text_input("📌 Project Title", placeholder="e.g. Smart Attendance System using Face Recognition")

        st.markdown("**📝 Proposal Content**")
        st.caption(
            "Include: problem statement · objectives · team size · project duration · "
            "tech stack · budget breakdown · expected outcomes (min 80 characters)"
        )
        content = st.text_area(
            "Proposal",
            height=280,
            placeholder=(
                "Problem Statement:\nOur college has manual attendance that is error-prone...\n\n"
                "Objectives:\n1. Build a real-time face-recognition attendance system\n\n"
                "Team: Team of 3 students\n"
                "Duration: 10 weeks\n"
                "Budget: INR 8,000 (Raspberry Pi, webcam, cloud credits)\n\n"
                "Expected Outcomes: 95% recognition accuracy, integrated with college ERP..."
            ),
        )

        run_now = st.checkbox("🤖 Run AI evaluation immediately after submission", value=True)
        submitted = st.form_submit_button("🚀 Submit Proposal", type="primary", use_container_width=True)

    if submitted:
        if not title.strip():
            st.error("Please enter a project title.")
        elif len(content.strip()) < 80:
            st.error("Proposal content is too short (minimum 80 characters).")
        else:
            with st.spinner("Saving proposal…"):
                pid = create_proposal(user["id"], title.strip(), content.strip())
            st.success(f"✅ Proposal saved! ID: `{pid[:8]}…`")

            if run_now:
                with st.spinner("🤖 Running multi-agent AI evaluation (30–90 s)…"):
                    try:
                        result = evaluate(content.strip())
                        save_evaluation(pid, result)
                        _notify_n8n(settings.n8n_submission_webhook, {
                            "evaluation_id": pid,
                            "title": title.strip(),
                            "student": user["name"],
                            "verdict": result.get("verdict"),
                        })
                        st.success("✅ AI evaluation complete! View your results below.")
                        p = get_proposal(pid)
                        _show_evaluation_summary(p)
                    except Exception as exc:
                        st.error(f"⚠️ Evaluation failed: {exc}")
                        st.info("Your proposal is saved. An admin can run the evaluation later.")
            else:
                st.info("Your proposal is saved. An admin or mentor will evaluate it soon.")

            if st.button("📁 View All My Proposals"):
                st.session_state.page = "my_proposals"; st.rerun()


def _show_evaluation_summary(p: dict):
    ev = p.get("evaluation")
    if not ev:
        return
    st.markdown("---")
    st.markdown("### 🤖 Evaluation Results")

    score = ev.get("average_score", 0.0)
    pct = int(score / 5 * 100)
    col_s, col_m = st.columns([1, 3])
    with col_s:
        st.markdown(
            f'<div class="score-ring" style="--pct:{pct};">{score:.1f}</div>',
            unsafe_allow_html=True,
        )
        st.caption(f"Score: {score:.1f}/5")
    with col_m:
        st.markdown(ev.get("combined_review", ""))

    conflicts = ev.get("conflicts") or []
    if conflicts:
        st.warning("⚠️ **Issues to address:**\n" + "\n".join(f"- {c}" for c in conflicts))


# ═══════════════════════════════════════════════════════════════════
#  MY PROPOSALS (student view)
# ═══════════════════════════════════════════════════════════════════

def page_my_proposals():
    user = st.session_state.user
    proposals = list_user_proposals(user["id"])

    st.markdown(
        '<div class="hero-banner"><h1>📁 My Proposals</h1><p>All your submitted project proposals and their status</p></div>',
        unsafe_allow_html=True,
    )

    if not proposals:
        st.info("You haven't submitted any proposals yet.")
        if st.button("➕ Submit Your First Proposal", type="primary"):
            st.session_state.page = "submit_proposal"; st.rerun()
        return

    open_id = st.session_state.pop("my_view_id", None)

    for p in proposals:
        icon = {"submitted": "⚪", "evaluated": "🟡", "approved": "🟢", "rejected": "🔴"}.get(p["status"], "⚪")
        with st.expander(
            f"{icon} {p['title']}  |  {p['status'].upper()}  ·  {p['created_at'][:10]}",
            expanded=(p["id"] == open_id),
        ):
            _render_proposal_detail_user(p)


def _render_proposal_detail_user(p: dict):
    st.markdown(f"**Status:** {_badge(p['status'])}", unsafe_allow_html=True)
    st.markdown(f"**Submitted:** {p['created_at'][:16]}  &nbsp;·&nbsp;  **Updated:** {p['updated_at'][:16]}", unsafe_allow_html=True)

    with st.expander("📄 Your Proposal Text"):
        st.write(p["content"])

    ev = p.get("evaluation")
    if ev:
        st.markdown("### 🤖 AI Evaluation")
        score = ev.get("average_score", 0.0)
        pct = int(score / 5 * 100)
        col_s, col_m = st.columns([1, 3])
        with col_s:
            st.markdown(
                f'<div class="score-ring" style="--pct:{pct};">{score:.1f}</div>',
                unsafe_allow_html=True,
            )
            st.caption(f"Score: {score:.1f}/5")
        with col_m:
            st.markdown(ev.get("combined_review", ""))

        tabs = st.tabs(["📊 Analyst", "💰 Budget", "🔧 Technical", "📚 Citations"])
        agent_reviews = ev.get("agent_reviews") or {}
        with tabs[0]:
            st.write(agent_reviews.get("analyst", "No analyst report."))
        with tabs[1]:
            st.write(agent_reviews.get("budget", "No budget report."))
        with tabs[2]:
            st.write(agent_reviews.get("technical", "Not available."))
        with tabs[3]:
            citations = ev.get("citations") or []
            if citations:
                for c in citations:
                    st.markdown(f"- **{c['source']}** › {c['section']}  (score {c['score']:.3f})")
            else:
                st.info("No RAG citations found.")

        conflicts = ev.get("conflicts") or []
        if conflicts:
            st.warning("⚠️ **Please address these before resubmission:**\n" + "\n".join(f"- {c}" for c in conflicts))
    else:
        st.info("🕐 AI evaluation pending — an admin or mentor will evaluate your proposal soon.")

    # Mentor decision (read-only for student)
    if p["status"] in ("approved", "rejected"):
        st.markdown("---")
        icon = "✅" if p["status"] == "approved" else "❌"
        st.markdown(f"### {icon} Mentor Decision: **{p['status'].title()}**")
        st.write(f"**Mentor:** {p.get('mentor','—')}")
        if p.get("decision_notes"):
            st.write(p["decision_notes"])


# ═══════════════════════════════════════════════════════════════════
#  SETTINGS PAGE
# ═══════════════════════════════════════════════════════════════════

def page_settings():
    user = st.session_state.user
    st.markdown(
        '<div class="hero-banner"><h1>⚙️ Account Settings</h1><p>Update your profile and change your password</p></div>',
        unsafe_allow_html=True,
    )

    tab_profile, tab_password = st.tabs(["👤 Profile", "🔑 Change Password"])

    with tab_profile:
        st.markdown(
            f"""
            <div class="form-card">
                <table style="width:100%;border-collapse:collapse;">
                    <tr><td style="padding:.4rem 1rem .4rem 0;color:#64748b;font-weight:500;">Full Name</td><td style="padding:.4rem 0;color:#1e293b;font-weight:600;">{user['name']}</td></tr>
                    <tr><td style="padding:.4rem 1rem .4rem 0;color:#64748b;font-weight:500;">Username</td><td style="padding:.4rem 0;color:#1e293b;">@{user['username']}</td></tr>
                    <tr><td style="padding:.4rem 1rem .4rem 0;color:#64748b;font-weight:500;">Email</td><td style="padding:.4rem 0;color:#1e293b;">{user['email']}</td></tr>
                    <tr><td style="padding:.4rem 1rem .4rem 0;color:#64748b;font-weight:500;">Role</td><td style="padding:.4rem 0;color:#1e293b;">{user['role'].title()}</td></tr>
                </table>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.info("To update your name or email, contact an administrator.")

    with tab_password:
        with st.form("change_pass_form"):
            old_pass = st.text_input("Current Password", type="password")
            new_pass = st.text_input("New Password", type="password", help="Minimum 8 characters")
            new_pass2 = st.text_input("Confirm New Password", type="password")
            btn = st.form_submit_button("🔑 Update Password", type="primary", use_container_width=True)
            if btn:
                if not old_pass or not new_pass or not new_pass2:
                    st.error("All fields are required.")
                elif new_pass != new_pass2:
                    st.error("New passwords do not match.")
                else:
                    from auth import change_password
                    ok, msg = change_password(user["id"], old_pass, new_pass)
                    if ok:
                        st.success(f"✅ {msg}")
                    else:
                        st.error(f"❌ {msg}")


# ═══════════════════════════════════════════════════════════════════
#  ROUTER
# ═══════════════════════════════════════════════════════════════════

def main():
    user = st.session_state.user

    if not user:
        page_login()
        return

    render_sidebar()
    page = st.session_state.page

    # Admin-only pages
    if page == "admin_dashboard":
        if user["role"] == "admin":
            page_admin_dashboard()
        else:
            st.error("⛔ Access denied.")

    elif page == "admin_proposals":
        if user["role"] == "admin":
            page_admin_proposals()
        else:
            st.error("⛔ Access denied.")

    elif page == "admin_users":
        if user["role"] == "admin":
            page_admin_users()
        else:
            st.error("⛔ Access denied.")

    elif page == "admin_audit":
        if user["role"] == "admin":
            page_admin_audit()
        else:
            st.error("⛔ Access denied.")

    # Shared / user pages
    elif page == "user_dashboard":
        page_user_dashboard()

    elif page == "submit_proposal":
        page_submit_proposal()

    elif page == "my_proposals":
        page_my_proposals()

    elif page == "settings":
        page_settings()

    else:
        # Redirect to appropriate dashboard
        if user["role"] == "admin":
            st.session_state.page = "admin_dashboard"
        else:
            st.session_state.page = "user_dashboard"
        st.rerun()


if __name__ == "__main__":
    main()
