"""
Enterprise Knowledge Base — Multi-Tenant RAG
Secure team-isolated document Q&A with admin dashboard
"""

import streamlit as st
import os, sys, time
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Load API key from Streamlit Cloud secrets or local .env
try:
    if hasattr(st, 'secrets') and "OPENAI_API_KEY" in st.secrets:
        os.environ["OPENAI_API_KEY"] = st.secrets["OPENAI_API_KEY"]
except Exception:
    pass

from app.auth.auth import authenticate, get_current_user, logout, log_event, get_audit_log, is_admin, get_teams
from app.rag.multitenant import (
    ingest_document, query_team_kb, get_team_stats,
    get_all_team_stats, team_has_documents, delete_team_document
)

st.set_page_config(
    page_title="Enterprise Knowledge Base",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Sora:wght@300;400;500;600&family=JetBrains+Mono:wght@400;500&display=swap');
html,body,[class*="css"]{font-family:'Sora',sans-serif!important}
#MainMenu,footer,header{visibility:hidden}
.block-container{padding:1.5rem 2rem 4rem!important;max-width:1200px}

section[data-testid="stSidebar"]{background:#0a0f1e!important;border-right:1px solid #141f35}
section[data-testid="stSidebar"] *{color:#8faecf!important}
section[data-testid="stSidebar"] .stButton button{
    background:#0d1a30!important;border:1px solid #1a2f50!important;
    color:#8faecf!important;border-radius:8px!important
}
section[data-testid="stSidebar"] .stButton button:hover{
    border-color:#4f6ef7!important;color:#ffffff!important
}

.login-wrap{
    max-width:420px;margin:6rem auto;
    background:var(--color-background-primary);
    border:0.5px solid var(--color-border-tertiary);
    border-radius:var(--border-radius-lg);padding:2.5rem
}
.login-logo{text-align:center;margin-bottom:2rem}
.login-logo-icon{
    width:56px;height:56px;background:linear-gradient(135deg,#4f6ef7,#7c3aed);
    border-radius:16px;display:inline-flex;align-items:center;justify-content:center;
    font-size:26px;margin-bottom:12px
}
.login-title{font-size:1.3rem;font-weight:600;color:var(--color-text-primary);margin-bottom:4px}
.login-sub{font-size:.82rem;color:var(--color-text-tertiary)}

.page-header{
    display:flex;align-items:center;justify-content:space-between;
    padding:0 0 1.5rem;border-bottom:1px solid var(--color-border-tertiary);margin-bottom:1.5rem;flex-wrap:wrap;gap:12px
}
.page-header-left{display:flex;align-items:center;gap:14px}
.team-avatar{
    width:42px;height:42px;border-radius:12px;display:flex;
    align-items:center;justify-content:center;font-size:18px;flex-shrink:0
}
.page-title{font-size:1.4rem;font-weight:600;color:var(--color-text-primary);margin:0}
.page-sub{font-size:.8rem;color:var(--color-text-tertiary);margin:2px 0 0}

.kpi-row{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-bottom:1.5rem}
.kpi-card{
    background:var(--color-background-primary);border:0.5px solid var(--color-border-tertiary);
    border-radius:var(--border-radius-lg);padding:14px 18px;
    box-shadow:0 1px 3px rgba(0,0,0,.04)
}
.kpi-val{font-size:1.8rem;font-weight:600;color:var(--color-text-primary);line-height:1;margin-bottom:4px}
.kpi-label{font-size:.7rem;color:var(--color-text-tertiary);text-transform:uppercase;letter-spacing:.06em}

.chat-wrap{
    background:var(--color-background-secondary);border:0.5px solid var(--color-border-tertiary);
    border-radius:var(--border-radius-lg);padding:1.25rem;
    min-height:280px;max-height:500px;overflow-y:auto;margin-bottom:.75rem
}
.msg-user{display:flex;justify-content:flex-end;margin-bottom:.75rem}
.msg-user-bubble{
    border-radius:16px 16px 4px 16px;padding:10px 16px;
    max-width:72%;font-size:.88rem;line-height:1.6;color:#fff
}
.msg-ai{display:flex;gap:10px;margin-bottom:.75rem;align-items:flex-start}
.ai-avatar-sm{
    width:30px;height:30px;border-radius:8px;flex-shrink:0;
    display:flex;align-items:center;justify-content:center;font-size:13px;margin-top:2px
}
.ai-bubble{
    background:var(--color-background-primary);border:0.5px solid var(--color-border-tertiary);
    border-radius:4px 16px 16px 16px;padding:12px 16px;
    max-width:85%;font-size:.88rem;line-height:1.75;color:var(--color-text-primary);
    box-shadow:0 1px 3px rgba(0,0,0,.04)
}
.source-pill{
    display:inline-block;font-size:.7rem;padding:2px 9px;
    border-radius:20px;margin:2px;font-weight:500
}
.msg-meta{font-size:.68rem;color:var(--color-text-tertiary);margin-top:5px;font-family:'JetBrains Mono',monospace}

.section-title{
    font-size:.72rem;font-weight:600;text-transform:uppercase;letter-spacing:.08em;
    color:var(--color-text-tertiary);margin-bottom:10px;
    display:flex;align-items:center;gap:8px
}
.section-title::after{content:'';flex:1;height:0.5px;background:var(--color-border-tertiary)}

.doc-row{
    display:flex;align-items:center;justify-content:space-between;
    padding:8px 12px;background:var(--color-background-primary);
    border-radius:var(--border-radius-md);margin-bottom:5px;
    border:0.5px solid var(--color-border-tertiary);font-size:.8rem
}
.doc-name{color:var(--color-text-primary);font-weight:500}
.doc-meta{color:var(--color-text-tertiary);font-size:.7rem;font-family:'JetBrains Mono',monospace}

.team-row{
    display:flex;align-items:center;gap:12px;padding:10px 14px;
    background:var(--color-background-primary);border-radius:var(--border-radius-md);
    border:0.5px solid var(--color-border-tertiary);margin-bottom:6px
}
.team-dot{width:10px;height:10px;border-radius:50%;flex-shrink:0}
.team-name{font-size:.88rem;font-weight:500;color:var(--color-text-primary);flex:1}
.team-stat{font-size:.72rem;font-family:'JetBrains Mono',monospace;color:var(--color-text-tertiary)}

.audit-row{
    padding:6px 12px;border-bottom:0.5px solid var(--color-border-tertiary);
    font-size:.75rem;display:flex;gap:12px;align-items:center
}
.audit-time{color:var(--color-text-tertiary);font-family:'JetBrains Mono',monospace;flex-shrink:0;font-size:.7rem}
.audit-event{color:var(--color-text-primary);font-weight:500}
.audit-user{color:var(--color-text-info);font-size:.7rem}
.audit-detail{color:var(--color-text-tertiary)}

.empty-chat{text-align:center;padding:3rem 1rem;color:var(--color-text-tertiary)}
.empty-icon{font-size:2rem;margin-bottom:10px}
.empty-title{font-size:.92rem;font-weight:500;color:var(--color-text-secondary);margin-bottom:5px}
.empty-sub{font-size:.78rem;line-height:1.6}

.tab-btn{
    padding:6px 16px;border-radius:20px;font-size:.78rem;font-weight:500;
    cursor:pointer;border:0.5px solid var(--color-border-tertiary);
    background:transparent;color:var(--color-text-secondary);margin-right:6px
}
.tab-btn.active{
    background:var(--color-background-info);border-color:var(--color-border-info);
    color:var(--color-text-info)
}
</style>
""", unsafe_allow_html=True)

# ── Init session state ────────────────────────────────────────────────────────
for k,v in {"user":{"authenticated":False},"messages":[],"active_tab":"chat"}.items():
    if k not in st.session_state: st.session_state[k]=v

user = get_current_user()

# ══════════════════════════════════════════════════════════════════════════════
# LOGIN PAGE
# ══════════════════════════════════════════════════════════════════════════════
if not user.get("authenticated"):
    st.markdown("""
    <div class="login-wrap">
      <div class="login-logo">
        <div class="login-logo-icon">🏢</div>
        <div class="login-title">Enterprise Knowledge Base</div>
        <div class="login-sub">Sign in with your team credentials</div>
      </div>
    </div>""", unsafe_allow_html=True)

    col1,col2,col3 = st.columns([1,2,1])
    with col2:
        with st.form("login_form"):
            st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)
            username = st.text_input("Team username", placeholder="e.g. engineering")
            password = st.text_input("Password", type="password", placeholder="Enter password")
            submitted = st.form_submit_button("Sign In", use_container_width=True, type="primary")

            if submitted:
                result = authenticate(username, password)
                if result["authenticated"]:
                    st.session_state["user"] = result
                    st.session_state["messages"] = []
                    log_event("LOGIN", username, "Successful login")
                    st.rerun()
                else:
                    st.error("Invalid username or password")

        st.markdown("""
        <div style='text-align:center;margin-top:1rem'>
          <div style='font-size:.75rem;color:var(--color-text-tertiary);margin-bottom:8px'>Demo credentials</div>
          <div style='display:flex;gap:6px;flex-wrap:wrap;justify-content:center'>
        """, unsafe_allow_html=True)
        for team, info in get_teams().items():
            st.markdown(
                f'<span style="font-size:.7rem;padding:2px 10px;border-radius:10px;'
                f'background:var(--color-background-secondary);color:var(--color-text-secondary);'
                f'border:0.5px solid var(--color-border-tertiary)">'
                f'{team} / {info["password"]}</span>',
                unsafe_allow_html=True
            )
        st.markdown("</div></div>", unsafe_allow_html=True)
    st.stop()

# ══════════════════════════════════════════════════════════════════════════════
# AUTHENTICATED — SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════
team = user["username"]
color = user["color"]
display_name = user["display_name"]

with st.sidebar:
    st.markdown(f"""
    <div style='padding:1.5rem 0 1rem'>
      <div style='display:flex;align-items:center;gap:10px;margin-bottom:4px'>
        <div style='width:32px;height:32px;border-radius:8px;background:{color}25;
                    border:1px solid {color}50;display:flex;align-items:center;
                    justify-content:center;font-size:14px'>🏢</div>
        <div>
          <div style='font-size:.88rem;font-weight:600;color:#fff'>{display_name}</div>
          <div style='font-size:.7rem;color:#8faecf'>{user["role"].title()}</div>
        </div>
      </div>
    </div>""", unsafe_allow_html=True)

    st.markdown('<div style="font-size:.72rem;font-weight:600;text-transform:uppercase;letter-spacing:.08em;color:#8faecf;margin-bottom:8px">Upload to your knowledge base</div>', unsafe_allow_html=True)

    uploaded = st.file_uploader("", type=["pdf","txt"], label_visibility="collapsed")
    if uploaded and st.button("Index Document", use_container_width=True, type="primary"):
        with st.spinner("Indexing..."):
            try:
                result = ingest_document(uploaded.read(), uploaded.name, team)
                log_event("UPLOAD", team, f"Uploaded {uploaded.name}")
                st.success(f"✅ {result['pages']}p · {result['chunks']} chunks")
                st.rerun()
            except Exception as e:
                st.error(f"Error: {e}")

    # Team doc list
    stats = get_team_stats(team)
    docs = stats.get("documents", [])
    if docs:
        st.markdown('<div style="margin-top:1rem;font-size:.72rem;font-weight:600;text-transform:uppercase;letter-spacing:.08em;color:#8faecf;margin-bottom:6px">Your documents</div>', unsafe_allow_html=True)
        for doc in docs[-5:]:
            st.markdown(
                f'<div style="font-size:.75rem;color:#8faecf;padding:3px 0">'
                f'📄 {doc["filename"][:30]}</div>',
                unsafe_allow_html=True
            )

    st.markdown("<div style='margin-top:1rem'>", unsafe_allow_html=True)
    if is_admin():
        if st.button("🔧 Admin Dashboard", use_container_width=True):
            st.session_state["active_tab"] = "admin"
            st.rerun()
    if st.button("💬 Knowledge Base Chat", use_container_width=True):
        st.session_state["active_tab"] = "chat"
        st.rerun()
    if st.button("Sign Out", use_container_width=True):
        log_event("LOGOUT", team)
        logout()
        st.rerun()

    st.markdown(f"""
    <div style='margin-top:1.5rem;background:#0d1a30;border-radius:8px;padding:10px 12px'>
      <div style='font-size:.68rem;color:#8faecf;margin-bottom:4px'>Data isolation</div>
      <div style='font-size:.72rem;color:#3fb950;font-weight:500'>🔒 {display_name} only</div>
      <div style='font-size:.68rem;color:#8faecf;margin-top:2px'>Other teams cannot see your documents</div>
    </div>""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# ADMIN DASHBOARD
# ══════════════════════════════════════════════════════════════════════════════
if st.session_state.get("active_tab") == "admin" and is_admin():
    st.markdown(f"""
    <div class="page-header">
      <div class="page-header-left">
        <div class="team-avatar" style="background:#FF990025;border:1px solid #FF990050">🔧</div>
        <div>
          <p class="page-title">Admin Dashboard</p>
          <p class="page-sub">All teams · Document stats · Audit log</p>
        </div>
      </div>
    </div>""", unsafe_allow_html=True)

    all_stats = get_all_team_stats()
    total_docs = sum(len(t.get("documents",[])) for t in all_stats.values())
    total_queries = sum(t.get("total_queries",0) for t in all_stats.values())
    total_chunks = sum(t.get("total_chunks",0) for t in all_stats.values())

    st.markdown(f"""
    <div class="kpi-row">
      <div class="kpi-card"><div class="kpi-val">{len(all_stats)}</div><div class="kpi-label">Active teams</div></div>
      <div class="kpi-card"><div class="kpi-val">{total_docs}</div><div class="kpi-label">Total documents</div></div>
      <div class="kpi-card"><div class="kpi-val">{total_queries}</div><div class="kpi-label">Total queries</div></div>
    </div>""", unsafe_allow_html=True)

    col_teams, col_audit = st.columns([1, 1], gap="medium")

    with col_teams:
        st.markdown('<div class="section-title">Team usage</div>', unsafe_allow_html=True)
        teams_info = get_teams()
        for tname, tdata in teams_info.items():
            if tname == "admin": continue
            stats = all_stats.get(tname, {})
            doc_count = len(stats.get("documents", []))
            query_count = stats.get("total_queries", 0)
            tcolor = tdata.get("color", "#888")
            st.markdown(f"""
            <div class="team-row">
              <div class="team-dot" style="background:{tcolor}"></div>
              <div class="team-name">{tdata['display_name']}</div>
              <div class="team-stat">{doc_count} docs · {query_count} queries</div>
            </div>""", unsafe_allow_html=True)

    with col_audit:
        st.markdown('<div class="section-title">Audit log</div>', unsafe_allow_html=True)
        audit = get_audit_log(20)
        if audit:
            st.markdown('<div style="background:var(--color-background-secondary);border-radius:var(--border-radius-md);overflow:hidden;border:0.5px solid var(--color-border-tertiary)">', unsafe_allow_html=True)
            for entry in audit[:15]:
                ts = entry["timestamp"][:16].replace("T"," ")
                st.markdown(f"""
                <div class="audit-row">
                  <span class="audit-time">{ts}</span>
                  <span class="audit-event">{entry["event"]}</span>
                  <span class="audit-user">{entry["user"]}</span>
                  <span class="audit-detail">{entry.get("details","")[:30]}</span>
                </div>""", unsafe_allow_html=True)
            st.markdown('</div>', unsafe_allow_html=True)
        else:
            st.caption("No audit events yet")

    # All team documents
    st.markdown('<div class="section-title" style="margin-top:1.5rem">All documents</div>', unsafe_allow_html=True)
    for tname, stats in all_stats.items():
        for doc in stats.get("documents", []):
            tcolor = get_teams().get(tname, {}).get("color", "#888")
            st.markdown(f"""
            <div class="doc-row">
              <div style="display:flex;align-items:center;gap:8px">
                <div style="width:8px;height:8px;border-radius:50%;background:{tcolor};flex-shrink:0"></div>
                <span class="doc-name">{doc['filename']}</span>
                <span style="font-size:.68rem;color:var(--color-text-tertiary);padding:1px 7px;
                             background:var(--color-background-secondary);border-radius:10px">{tname}</span>
              </div>
              <span class="doc-meta">{doc.get('pages',0)}p · {doc.get('chunks',0)} chunks · {doc.get('size_kb',0)}KB</span>
            </div>""", unsafe_allow_html=True)
    st.stop()

# ══════════════════════════════════════════════════════════════════════════════
# KNOWLEDGE BASE CHAT
# ══════════════════════════════════════════════════════════════════════════════
st.markdown(f"""
<div class="page-header">
  <div class="page-header-left">
    <div class="team-avatar" style="background:{color}25;border:1px solid {color}50">🏢</div>
    <div>
      <p class="page-title">{display_name} Knowledge Base</p>
      <p class="page-sub">Isolated · Secure · Only your team's documents</p>
    </div>
  </div>
</div>""", unsafe_allow_html=True)

# KPI row
stats = get_team_stats(team)
st.markdown(f"""
<div class="kpi-row">
  <div class="kpi-card"><div class="kpi-val">{len(stats.get("documents",[]))}</div><div class="kpi-label">Documents</div></div>
  <div class="kpi-card"><div class="kpi-val">{stats.get("total_chunks",0)}</div><div class="kpi-label">Indexed chunks</div></div>
  <div class="kpi-card"><div class="kpi-val">{stats.get("total_queries",0)}</div><div class="kpi-label">Queries asked</div></div>
</div>""", unsafe_allow_html=True)

col_chat, col_docs = st.columns([3, 1], gap="medium")

with col_chat:
    st.markdown('<div class="section-title">Chat with your knowledge base</div>', unsafe_allow_html=True)

    st.markdown('<div class="chat-wrap">', unsafe_allow_html=True)
    if not st.session_state.messages:
        st.markdown(f"""
        <div class="empty-chat">
          <div class="empty-icon">🔒</div>
          <div class="empty-title">Your private knowledge base</div>
          <div class="empty-sub">
            Upload documents in the sidebar.<br>
            Only <strong>{display_name}</strong> can see this data.<br>
            Other teams have completely separate knowledge bases.
          </div>
        </div>""", unsafe_allow_html=True)
    else:
        for msg in st.session_state.messages:
            if msg["role"] == "user":
                st.markdown(
                    f'<div class="msg-user">'
                    f'<div class="msg-user-bubble" style="background:{color}">{msg["content"]}</div>'
                    f'</div>', unsafe_allow_html=True)
            else:
                source_html = ""
                if msg.get("sources"):
                    pills = "".join([
                        f'<span class="source-pill" style="background:{color}15;color:{color};border:1px solid {color}40">📄 {s}</span>'
                        for s in msg["sources"]
                    ])
                    source_html = f'<div style="margin-top:7px">{pills}</div>'
                meta = []
                if msg.get("latency"): meta.append(f"{msg['latency']}s")
                if msg.get("chunks_used"): meta.append(f"{msg['chunks_used']} chunks")
                meta_html = f'<div class="msg-meta">{" · ".join(meta)}</div>' if meta else ""

                st.markdown(f"""
                <div class="msg-ai">
                  <div class="ai-avatar-sm" style="background:{color}25;border:1px solid {color}40">🤖</div>
                  <div>
                    <div class="ai-bubble">{msg["content"]}</div>
                    {source_html}{meta_html}
                  </div>
                </div>""", unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    if question := st.chat_input(f"Ask {display_name}'s knowledge base..."):
        if not team_has_documents(team):
            st.warning("Upload a document first using the sidebar")
        else:
            st.session_state.messages.append({"role":"user","content":question})
            with st.spinner("Searching your knowledge base..."):
                start = time.time()
                result = query_team_kb(question, team)
                latency = round(time.time()-start, 1)
                log_event("QUERY", team, question[:60])
                st.session_state.messages.append({
                    "role":"assistant",
                    "content":result["answer"],
                    "sources":result["sources"],
                    "chunks_used":result.get("chunks_used",0),
                    "latency":latency
                })
            st.rerun()

with col_docs:
    st.markdown('<div class="section-title">Your documents</div>', unsafe_allow_html=True)
    docs = stats.get("documents", [])
    if docs:
        for doc in reversed(docs):
            st.markdown(f"""
            <div class="doc-row" style="flex-direction:column;align-items:flex-start;gap:4px">
              <span class="doc-name">📄 {doc['filename'][:28]}</span>
              <span class="doc-meta">{doc.get('pages',0)} pages · {doc.get('chunks',0)} chunks · {doc.get('size_kb',0)}KB</span>
            </div>""", unsafe_allow_html=True)
    else:
        st.markdown('<div style="font-size:.8rem;color:var(--color-text-tertiary);padding:12px 0">No documents yet</div>', unsafe_allow_html=True)

    if st.button("Clear chat history", use_container_width=True):
        st.session_state.messages = []
        st.rerun()
