import streamlit as st
import pandas as pd
import io
import os
import json
import base64
import time
from html import escape
from pathlib import Path
from allocator import allocate_clans_balanced, generate_sample_data
from admin_auth import MIN_PASSWORD_LENGTH, load_admin_config, save_admin_config, verify_password
from portal_settings import load_vote_url, save_vote_url

# Page configuration
st.set_page_config(
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Keep the Streamlit widgets and the campus UI on the same brand palette.
with open(Path(__file__).parent / "assets" / "theme.css", encoding="utf-8") as theme_file:
    st.markdown(f"<style>{theme_file.read()}</style>", unsafe_allow_html=True)

PROMO_URL = "https://haveapick.com/?utm_source=campus_clan_finder&utm_medium=event&utm_campaign=college_clans"
BRAND_MARK = base64.b64encode((Path(__file__).parent / "assets" / "haveapick-ribbon.svg").read_bytes()).decode("ascii")
MASCOT_ART = base64.b64encode((Path(__file__).parent / "assets" / "haveapick-hooded-mascot-hero.webp").read_bytes()).decode("ascii")

DATA_FILE_CSV = "data/college_clans.csv"
CLAN_LOGOS_FILE = "data/clan_logos.json"
CLAN_LOGOS_DIR = "data/clan_logos"
DEFAULT_RANDOM_CLANS = ["Nova", "Orion", "Vortex", "Aether"]

def load_clan_logos() -> dict:
    if os.path.exists(CLAN_LOGOS_FILE):
        try:
            with open(CLAN_LOGOS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def save_clan_logo(clan_name: str, uploaded_file) -> str:
    os.makedirs(CLAN_LOGOS_DIR, exist_ok=True)
    ext = os.path.splitext(uploaded_file.name)[1].lower() or ".png"
    safe_name = "".join(c if c.isalnum() else "_" for c in clan_name).strip("_") or "clan"
    out_path = os.path.join(CLAN_LOGOS_DIR, f"{safe_name}{ext}")
    with open(out_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    logos = load_clan_logos()
    logos[clan_name] = out_path
    with open(CLAN_LOGOS_FILE, "w", encoding="utf-8") as f:
        json.dump(logos, f, indent=2)
    return out_path

def get_clan_logo_html(clan_name: str, size: int = 44) -> str:
    logos = load_clan_logos()
    path = logos.get(clan_name)
    if path and os.path.exists(path):
        ext = os.path.splitext(path)[1].lower().lstrip(".")
        mime = "svg+xml" if ext == "svg" else ("jpeg" if ext in ("jpg", "jpeg") else ext)
        with open(path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("utf-8")
        return f'<img src="data:image/{mime};base64,{b64}" alt="{escape(str(clan_name), quote=True)} logo" style="width:{size}px;height:{size}px;object-fit:cover;border-radius:12px;flex-shrink:0;">'
    initial = (str(clan_name).strip()[:1] or "C").upper()
    return f'<span style="display:inline-flex;align-items:center;justify-content:center;width:{size}px;height:{size}px;border-radius:12px;background:#111113;color:#fff;font-weight:800;font-size:{int(size*0.48)}px;flex-shrink:0;">{escape(initial)}</span>'

def load_current_database():
    """Load the current allocated database."""
    if os.path.exists(DATA_FILE_CSV):
        try:
            return pd.read_csv(DATA_FILE_CSV, dtype=str)
        except Exception:
            pass
    # Fallback: create fresh sample data
    sample_df = generate_sample_data(120)
    allocated = allocate_clans_balanced(sample_df, 'Enrollment_No', 'Department', clan_names=DEFAULT_RANDOM_CLANS)
    os.makedirs("data", exist_ok=True)
    allocated.to_csv(DATA_FILE_CSV, index=False)
    return allocated.astype(str)

# Initialize Session State
if "db" not in st.session_state:
    st.session_state.db = load_current_database()

@st.dialog("Your clan is here", width="medium")
def show_clan_dialog(student, enrollment_col):
    clan_name = student.get("Clan", "Unassigned")
    student_name = student.get("Name", "Student")
    dept = student.get("Department", "General")
    year = student.get("Year", "")

    clan_logo_html = get_clan_logo_html(clan_name, size=52)
    clan_label = escape(str(clan_name))
    student_label = escape(str(student_name))
    dept_label = escape(str(dept))
    enrollment_label = escape(str(student[enrollment_col]))
    year_html = f'<div class="student-detail-item"><strong>Year</strong>{escape(str(year))}</div>' if year else ''
    card_html = (
        f'<div class="clan-card">'
        f'<div class="clan-badge">Your official clan</div>'
        f'<div class="clan-heading">'
        f'{clan_logo_html}'
        f'<h2>{clan_label}</h2>'
        f'<a class="vote-clan-link" href="{escape(load_vote_url(), quote=True)}" target="_blank" rel="noopener noreferrer">Vote for your clan ↗</a>'
        f'</div>'
        f"<p>You're part of {clan_label}. Find your teammates below and show up for your side.</p>"
        f'<div class="student-details">'
        f'<div class="student-detail-item"><strong>Student name</strong>{student_label}</div>'
        f'<div class="student-detail-item"><strong>Enrollment no.</strong><span class="mono-id">{enrollment_label}</span></div>'
        f'<div class="student-detail-item"><strong>Department</strong>{dept_label}</div>'
        f'{year_html}'
        f'</div></div>'
    )
    scratch_html = f"""<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<style>
  @import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@700;800&family=Plus+Jakarta+Sans:wght@400;600;700&display=swap');
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: 'Plus Jakarta Sans', sans-serif;
    background: transparent;
    color: #f7f7f5;
  }}
  .scratch-wrap {{
    position: relative;
    width: 100%;
    border-radius: 18px;
    overflow: hidden;
    border: 1px solid #343438;
    background: linear-gradient(145deg, #1c1c1e 0%, #141416 100%);
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.45);
  }}
  .clan-card {{
    padding: 1.35rem;
    user-select: text;
  }}
  .clan-badge {{
    display: inline-block;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #111113;
    background: #dcd3c4;
    padding: 0.25rem 0.65rem;
    border-radius: 999px;
    margin-bottom: 0.85rem;
  }}
  .clan-heading {{
    display: flex;
    align-items: center;
    gap: 0.85rem;
    flex-wrap: wrap;
    margin-bottom: 0.65rem;
  }}
  .clan-heading h2 {{
    font-family: 'Bricolage Grotesque', sans-serif;
    font-size: 1.75rem;
    font-weight: 800;
    color: #f7f7f5;
    margin-right: auto;
  }}
  .vote-clan-link {{
    font-size: 0.82rem;
    font-weight: 700;
    color: #111113;
    background: #dcd3c4;
    padding: 0.4rem 0.8rem;
    border-radius: 999px;
    text-decoration: none;
    white-space: nowrap;
  }}
  .vote-clan-link:hover {{ opacity: 0.9; }}
  .clan-card p {{
    color: #b8b8bd;
    font-size: 0.9rem;
    line-height: 1.45;
    margin-bottom: 1rem;
  }}
  .student-details {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0.65rem;
  }}
  .student-detail-item {{
    background: #262629;
    border: 1px solid #343438;
    border-radius: 12px;
    padding: 0.6rem 0.75rem;
    font-size: 0.85rem;
    color: #f7f7f5;
    display: flex;
    flex-direction: column;
    gap: 0.15rem;
  }}
  .student-detail-item strong {{
    font-size: 0.7rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #b8b8bd;
  }}
  .mono-id {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }}
  #scratchCanvas {{
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    cursor: grab;
    touch-action: none;
    transition: opacity 0.45s ease;
  }}
  #scratchCanvas.revealed {{
    opacity: 0;
    pointer-events: none;
  }}
  #confettiCanvas {{
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    pointer-events: none;
    z-index: 4;
  }}
  .reveal-btn {{
    position: absolute;
    bottom: 10px;
    right: 12px;
    z-index: 3;
    background: rgba(17, 17, 19, 0.72);
    color: #dcd3c4;
    border: 1px solid rgba(220, 211, 196, 0.35);
    border-radius: 999px;
    padding: 0.3rem 0.7rem;
    font-size: 0.72rem;
    font-weight: 700;
    cursor: pointer;
    backdrop-filter: blur(6px);
  }}
  .reveal-btn.hidden {{ display: none; }}
</style>
</head>
<body>
  <div class="scratch-wrap" id="wrap">
    {card_html}
    <canvas id="scratchCanvas"></canvas>
    <canvas id="confettiCanvas"></canvas>
    <button class="reveal-btn" id="revealBtn" type="button">Tap to reveal</button>
  </div>
  <script>
    const wrap = document.getElementById('wrap');
    const canvas = document.getElementById('scratchCanvas');
    const ctx = canvas.getContext('2d');
    const revealBtn = document.getElementById('revealBtn');
    let isDrawing = false;
    let isRevealed = false;
    let lastPos = null;

    function initCanvas() {{
      const rect = wrap.getBoundingClientRect();
      const dpr = window.devicePixelRatio || 1;
      canvas.width = rect.width * dpr;
      canvas.height = rect.height * dpr;
      ctx.scale(dpr, dpr);

      const grad = ctx.createLinearGradient(0, 0, rect.width, rect.height);
      grad.addColorStop(0, '#c7bcae');
      grad.addColorStop(0.5, '#dcd3c4');
      grad.addColorStop(1, '#a89c8d');
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, rect.width, rect.height);

      // Subtle diagonal shimmer lines
      ctx.strokeStyle = 'rgba(255, 255, 255, 0.18)';
      ctx.lineWidth = 2;
      for (let i = -rect.height; i < rect.width + rect.height; i += 22) {{
        ctx.beginPath();
        ctx.moveTo(i, 0);
        ctx.lineTo(i + rect.height, rect.height);
        ctx.stroke();
      }}

      ctx.fillStyle = '#111113';
      ctx.font = '800 18px "Bricolage Grotesque", sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText('✨ HAVEAPICK ✨', rect.width / 2, rect.height / 2 - 8);
      ctx.font = '600 12px "Plus Jakarta Sans", sans-serif';
      ctx.fillStyle = 'rgba(17, 17, 19, 0.72)';
      ctx.fillText('Swipe or drag across the card', rect.width / 2, rect.height / 2 + 18);
    }}

    function launchConfetti() {{
      const cCanvas = document.getElementById('confettiCanvas');
      const cCtx = cCanvas.getContext('2d');
      const rect = wrap.getBoundingClientRect();
      const dpr = window.devicePixelRatio || 1;
      cCanvas.width = rect.width * dpr;
      cCanvas.height = rect.height * dpr;
      cCtx.scale(dpr, dpr);

      const colors = ['#dcd3c4', '#ffd166', '#06d6a0', '#ef476f', '#118ab2', '#ffffff'];
      const particles = Array.from({{ length: 75 }}, () => ({{
        x: rect.width / 2 + (Math.random() - 0.5) * 60,
        y: rect.height / 2 + (Math.random() - 0.5) * 30,
        vx: (Math.random() - 0.5) * 11,
        vy: (Math.random() - 0.85) * 10 - 2,
        size: Math.random() * 6 + 4,
        color: colors[Math.floor(Math.random() * colors.length)],
        rot: Math.random() * Math.PI * 2,
        vRot: (Math.random() - 0.5) * 0.25,
        life: 1
      }}));

      function tick() {{
        cCtx.clearRect(0, 0, rect.width, rect.height);
        let alive = false;
        for (const p of particles) {{
          p.x += p.vx;
          p.y += p.vy;
          p.vy += 0.28;
          p.vx *= 0.985;
          p.rot += p.vRot;
          p.life -= 0.014;
          if (p.life > 0) {{
            alive = true;
            cCtx.save();
            cCtx.globalAlpha = Math.max(0, p.life);
            cCtx.translate(p.x, p.y);
            cCtx.rotate(p.rot);
            cCtx.fillStyle = p.color;
            cCtx.fillRect(-p.size / 2, -p.size / 4, p.size, p.size / 2);
            cCtx.restore();
          }}
        }}
        if (alive) requestAnimationFrame(tick);
        else cCtx.clearRect(0, 0, rect.width, rect.height);
      }}
      requestAnimationFrame(tick);
    }}

    function revealAll() {{
      if (isRevealed) return;
      isRevealed = true;
      revealBtn.classList.add('hidden');
      launchConfetti();

      // Smooth animated wipe-out + complete clear
      let radius = 30;
      const maxRadius = Math.hypot(canvas.clientWidth, canvas.clientHeight);
      const cx = canvas.clientWidth / 2;
      const cy = canvas.clientHeight / 2;
      function animateWipe() {{
        radius += Math.max(28, radius * 0.22);
        ctx.globalCompositeOperation = 'destination-out';
        ctx.beginPath();
        ctx.arc(cx, cy, radius, 0, Math.PI * 2);
        ctx.fill();
        if (radius < maxRadius) {{
          requestAnimationFrame(animateWipe);
        }} else {{
          ctx.clearRect(0, 0, canvas.clientWidth, canvas.clientHeight);
          canvas.classList.add('revealed');
        }}
      }}
      requestAnimationFrame(animateWipe);
    }}

    function scratch(x, y) {{
      if (isRevealed) return;
      ctx.globalCompositeOperation = 'destination-out';
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';
      ctx.lineWidth = 72;
      ctx.beginPath();
      if (lastPos) {{
        ctx.moveTo(lastPos.x, lastPos.y);
        ctx.lineTo(x, y);
        ctx.stroke();
      }} else {{
        ctx.arc(x, y, 36, 0, Math.PI * 2);
        ctx.fill();
      }}
      lastPos = {{ x, y }};
      checkProgress();
    }}

    let checkTick = 0;
    function checkProgress() {{
      if (++checkTick % 6 !== 0) return;
      const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height).data;
      let transparent = 0;
      const step = 16;
      for (let i = 3; i < pixels.length; i += 4 * step) {{
        if (pixels[i] < 128) transparent++;
      }}
      if (transparent / (pixels.length / (4 * step)) >= 0.15) {{
        revealAll();
      }}
    }}

    function getPos(e) {{
      const rect = canvas.getBoundingClientRect();
      const touch = e.touches ? e.touches[0] : e;
      return {{ x: touch.clientX - rect.left, y: touch.clientY - rect.top }};
    }}

    canvas.addEventListener('mousedown', (e) => {{ isDrawing = true; lastPos = null; const p = getPos(e); scratch(p.x, p.y); }});
    window.addEventListener('mouseup', () => {{ isDrawing = false; lastPos = null; }});
    canvas.addEventListener('mousemove', (e) => {{ if (isDrawing) {{ const p = getPos(e); scratch(p.x, p.y); }} }});

    canvas.addEventListener('touchstart', (e) => {{ isDrawing = true; lastPos = null; const p = getPos(e); scratch(p.x, p.y); }}, {{ passive: true }});
    canvas.addEventListener('touchend', () => {{ isDrawing = false; lastPos = null; }});
    canvas.addEventListener('touchmove', (e) => {{ if (isDrawing) {{ const p = getPos(e); scratch(p.x, p.y); }} }}, {{ passive: true }});

    revealBtn.addEventListener('click', revealAll);
    initCanvas();
  </script>
</body>
</html>"""
    st.components.v1.html(scratch_html, height=340)

    db = st.session_state.db
    dept_col = next((c for c in db.columns if "dept" in c.lower() or "branch" in c.lower()), None)
    if dept_col and dept:
        teammates = db[(db["Clan"] == clan_name) & (db[dept_col] == dept) & (db[enrollment_col].astype(str).str.strip().str.upper() != str(student[enrollment_col]).strip().upper())]
        if not teammates.empty:
            with st.expander(f"Clan Teammates from {dept} ({len(teammates)} members)"):
                display_cols = [c for c in [enrollment_col, "Name", dept_col, "Year"] if c in teammates.columns]
                st.dataframe(teammates[display_cols], use_container_width=True, hide_index=True)

def render_student_page():
    # Header
    st.markdown(f"""
    <div class="main-header">
        <div class="hero-body">
            <div class="hero-copy">
                <div class="header-kicker">Your campus. Your clan.</div>
                <h1>VIHANGAM - 2K26</h1>
                <p>Enter your enrollment number to reveal your clan and meet the students on your side.</p>
            </div>
            <img class="hero-art" src="data:image/webp;base64,{MASCOT_ART}" alt="HAVEAPICK hooded mascot with silver wordmark" />
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Find enrollment column
    cols = list(st.session_state.db.columns)
    enrollment_col = None
    for c in cols:
        if any(term in c.lower() for term in ["enroll", "roll", "scholar", "id"]):
            enrollment_col = c
            break
    if not enrollment_col and len(cols) > 0:
        enrollment_col = cols[0]

    # Submit only on search so closing the dialog does not reopen it.
    with st.form("clan_search", border=False):
        col_input, col_btn = st.columns([4, 1])
        with col_input:
            user_input = st.text_input(
                "Enrollment Number",
                placeholder="e.g. 0101CS231001"
            )
        with col_btn:
            search_pressed = st.form_submit_button("Search Clan", type="primary", use_container_width=True)

    # Process search
    if search_pressed:
        clean_input = user_input.strip().upper()
        if not clean_input:
            st.warning("Please enter an enrollment number.")
        else:
            db = st.session_state.db
            # Case-insensitive and trimmed search
            match = db[db[enrollment_col].astype(str).str.strip().str.upper() == clean_input]

            if not match.empty:
                show_clan_dialog(match.iloc[0], enrollment_col)
            else:
                st.error(f"Enrollment Number **'{clean_input}'** was not found in the current roster.")
                st.info("Please check the spelling or contact the administrator to upload the updated roster.")

def render_admin_page():
    st.markdown('<div class="admin-page-header">HAVEAPICK Campus Clans</div>', unsafe_allow_html=True)
    admin_cfg = load_admin_config()
    if admin_cfg is None:
        st.error("Admin access is disabled until credentials are configured.")
        st.write("Run this locally, or set ADMIN_USERNAME and ADMIN_PASSWORD_HASH in Streamlit Cloud Secrets.")
        st.code("python3 setup_admin.py", language="bash")
        return

    authenticated_at = st.session_state.get("admin_authenticated_at")
    if st.session_state.get("admin_logged_in") and (
        authenticated_at is None
        or time.monotonic() - authenticated_at >= 15 * 60
        or st.session_state.get("admin_password_hash") != admin_cfg["password_hash"]
    ):
        st.session_state.admin_logged_in = False
        st.session_state.pop("admin_authenticated_at", None)
        st.session_state.pop("admin_password_hash", None)

    if not st.session_state.get("admin_logged_in"):
        st.subheader("Admin Login")
        st.write("Sign in to manage student rosters, clan names, and portal settings.")
        if st.session_state.pop("admin_password_updated", False):
            st.success("Password updated. Sign in again.")
        with st.form("admin_login_form"):
            login_user = st.text_input("Username", placeholder="Enter admin username")
            login_pass = st.text_input("Password", type="password", placeholder="Enter admin password")
            submitted = st.form_submit_button("Sign In", type="primary")
            if submitted:
                if login_user.strip() == admin_cfg["username"] and verify_password(login_pass, admin_cfg["password_hash"]):
                    st.session_state.admin_logged_in = True
                    st.session_state.admin_authenticated_at = time.monotonic()
                    st.session_state.admin_password_hash = admin_cfg["password_hash"]
                    st.rerun()
                else:
                    st.error("Invalid username or password.")
    else:
        top_col1, top_col2 = st.columns([5, 1])
        with top_col1:
            st.subheader("Admin Dashboard")
        with top_col2:
            if st.button("Logout", use_container_width=True):
                st.session_state.admin_logged_in = False
                st.session_state.pop("admin_authenticated_at", None)
                st.session_state.pop("admin_password_hash", None)
                st.session_state.pop("newly_allocated", None)
                st.rerun()

        # 1. Active Clan Distribution (moved from Home page)
        st.markdown("### Active Clan Distribution")
        if "Clan" in st.session_state.db.columns:
            clan_counts = st.session_state.db["Clan"].value_counts()
            total_students = int(clan_counts.sum())
            stat_cols = st.columns(len(clan_counts))
            for idx, (c_name, count) in enumerate(clan_counts.items()):
                pct = round((count / total_students) * 100, 1) if total_students > 0 else 0
                with stat_cols[idx]:
                    st.metric(label=str(c_name), value=f"{count}", delta=f"{pct}% of roster")

        st.markdown("<div style='margin-top: 2rem;'></div>", unsafe_allow_html=True)

        admin_sec_upload, admin_sec_edit, admin_sec_dir, admin_sec_vote, admin_sec_pass = st.tabs([
            "Upload & Allocate",
            "Edit Clan Names",
            "Directory & Stats",
            "Vote Link",
            "Security"
        ])

        # --- SUBTAB 1: UPLOAD & ALLOCATE (MULTI-FORMAT) ---
        with admin_sec_upload:
            st.markdown("#### Upload Student Roster (Excel, CSV, JSON, TSV, Parquet)")
            st.markdown("""
            - Reads your student roster across multiple **Departments / Branches**.
            - **Distributes students from every department equally across 4 Clans** so no single department dominates any clan.
            """)

            col_up, col_actions = st.columns([3, 2])
            with col_up:
                uploaded_file = st.file_uploader(
                    "Upload Roster File (.xlsx, .xls, .csv, .json, .tsv, .parquet)",
                    type=["xlsx", "xls", "csv", "json", "tsv", "parquet"],
                    help="Supports Excel, CSV, JSON, TSV, and Parquet files."
                )

            with col_actions:
                st.write("**Quick Actions:**")
                template_df = pd.DataFrame({
                    "Enrollment_No": ["0101CS231001", "0101ME231002", "0101EC231003", "0101CE231004"],
                    "Name": ["Aarav Sharma", "Aditi Verma", "Chinmay Joshi", "Priya Patel"],
                    "Department": ["Computer Science", "Mechanical", "Electronics", "Civil"],
                    "Year": ["3rd Year", "3rd Year", "2nd Year", "4th Year"]
                })
                buffer = io.BytesIO()
                template_df.to_excel(buffer, index=False)
                st.download_button(
                    label="Download Sample Excel Template",
                    data=buffer.getvalue(),
                    file_name="college_students_template.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    help="Download a clean pre-formatted template to fill student data."
                )

                if st.button("Reset to Default 120-Student Demo Dataset"):
                    sample_df = generate_sample_data(120)
                    allocated = allocate_clans_balanced(sample_df, 'Enrollment_No', 'Department', clan_names=DEFAULT_RANDOM_CLANS)
                    st.session_state.db = allocated
                    allocated.to_csv(DATA_FILE_CSV, index=False)
                    st.success("Demo data loaded successfully.")

            if uploaded_file is not None:
                try:
                    fname = uploaded_file.name.lower()
                    if fname.endswith(".csv"):
                        raw_df = pd.read_csv(uploaded_file, dtype=str)
                    elif fname.endswith(".tsv"):
                        raw_df = pd.read_csv(uploaded_file, sep="\t", dtype=str)
                    elif fname.endswith(".json"):
                        raw_df = pd.read_json(uploaded_file, dtype=str)
                    elif fname.endswith(".parquet"):
                        raw_df = pd.read_parquet(uploaded_file).astype(str)
                    else:
                        raw_df = pd.read_excel(uploaded_file, dtype=str)

                    st.success(f"File **{uploaded_file.name}** uploaded successfully. Found **{len(raw_df)}** records.")

                    with st.expander("Preview Uploaded Data (First 5 Rows)"):
                        st.dataframe(raw_df.head(), use_container_width=True)

                    st.markdown("---")
                    st.markdown("#### Step 1: Column Mapping")
                    col_names = list(raw_df.columns)

                    c1, c2, c3 = st.columns(3)
                    def get_default_index(pattern_list, options):
                        for i, col in enumerate(options):
                            if any(p in col.lower() for p in pattern_list):
                                return i
                        return 0

                    with c1:
                        sel_enrollment = st.selectbox(
                            "Enrollment / Roll No Column *",
                            options=col_names,
                            index=get_default_index(["enroll", "roll", "scholar", "id"], col_names)
                        )
                    with c2:
                        sel_name = st.selectbox(
                            "Student Name Column",
                            options=col_names,
                            index=get_default_index(["name", "student"], col_names)
                        )
                    with c3:
                        sel_dept = st.selectbox(
                            "Department / Branch Column *",
                            options=col_names,
                            index=get_default_index(["dept", "branch", "stream"], col_names)
                        )

                    st.markdown("#### Step 2: Customize 4 Clan Names")
                    cn1, cn2, cn3, cn4 = st.columns(4)
                    with cn1:
                        clan_1 = st.text_input("Clan 1 Name", value=DEFAULT_RANDOM_CLANS[0])
                    with cn2:
                        clan_2 = st.text_input("Clan 2 Name", value=DEFAULT_RANDOM_CLANS[1])
                    with cn3:
                        clan_3 = st.text_input("Clan 3 Name", value=DEFAULT_RANDOM_CLANS[2])
                    with cn4:
                        clan_4 = st.text_input("Clan 4 Name", value=DEFAULT_RANDOM_CLANS[3])

                    custom_clan_names = [clan_1.strip(), clan_2.strip(), clan_3.strip(), clan_4.strip()]

                    st.markdown("#### Step 3: Generate Balanced Allocation")
                    if st.button("Divide Students Equally Across 4 Clans", type="primary"):
                        with st.spinner("Balancing and dividing students across all departments..."):
                            allocated_df = allocate_clans_balanced(
                                df=raw_df,
                                enrollment_col=sel_enrollment,
                                dept_col=sel_dept,
                                clan_names=custom_clan_names
                            )
                            st.session_state.newly_allocated = allocated_df

                    if "newly_allocated" in st.session_state:
                        alloc_df = st.session_state.newly_allocated
                        st.success("All members have been equally distributed into 4 Clans.")

                        st.markdown("#### Department vs Clan Breakdown")
                        crosstab_df = pd.crosstab(alloc_df[sel_dept], alloc_df["Clan"], margins=True, margins_name="Total")
                        st.dataframe(crosstab_df, use_container_width=True)

                        dl_col1, dl_col2 = st.columns(2)
                        with dl_col1:
                            out_buffer = io.BytesIO()
                            alloc_df.to_excel(out_buffer, index=False)
                            st.download_button(
                                label="Download Allocated Excel (.xlsx)",
                                data=out_buffer.getvalue(),
                                file_name="allocated_clans_final.xlsx",
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                type="primary",
                                use_container_width=True
                            )
                        with dl_col2:
                            if st.button("Set as Active Live Database", use_container_width=True):
                                st.session_state.db = alloc_df
                                alloc_df.to_csv(DATA_FILE_CSV, index=False)
                                st.success("Active database updated.")

                except Exception as e:
                    st.error(f"Error processing file: {str(e)}")

        # --- SUBTAB 2: EDIT CLAN NAMES & LOGOS ---
        with admin_sec_edit:
            st.markdown("#### Edit Clan Names & Logos")
            st.write("Rename any active clan or upload a custom logo image for each clan.")
            db = st.session_state.db
            if "Clan" not in db.columns or db["Clan"].dropna().empty:
                st.info("No clans found in the active database.")
            else:
                current_clans = sorted(list(db["Clan"].dropna().unique()))
                with st.form("edit_clan_names_form"):
                    rename_map = {}
                    cols_edit = st.columns(min(len(current_clans), 4))
                    for idx, cname in enumerate(current_clans):
                        with cols_edit[idx % 4]:
                            st.markdown(f'<div style="display:flex;align-items:center;gap:10px;margin-bottom:8px;">{get_clan_logo_html(cname, size=36)}<strong style="font-size:0.95rem;">{cname}</strong></div>', unsafe_allow_html=True)
                            new_val = st.text_input(f"Rename '{cname}'", value=cname, key=f"rename_{idx}")
                            rename_map[cname] = new_val.strip() if new_val.strip() else cname
                    if st.form_submit_button("Save Clan Names", type="primary"):
                        updated_db = db.copy()
                        updated_db["Clan"] = updated_db["Clan"].replace(rename_map)
                        st.session_state.db = updated_db
                        updated_db.to_csv(DATA_FILE_CSV, index=False)
                        # Preserve logo mappings when clan is renamed
                        logos = load_clan_logos()
                        new_logos = {}
                        for old_k, v in logos.items():
                            new_k = rename_map.get(old_k, old_k)
                            new_logos[new_k] = v
                        os.makedirs("data", exist_ok=True)
                        with open(CLAN_LOGOS_FILE, "w", encoding="utf-8") as f:
                            json.dump(new_logos, f, indent=2)
                        st.success("Clan names updated and saved.")
                        st.rerun()

                st.markdown("---")
                st.markdown("#### Upload / Change Clan Logos")
                logo_cols = st.columns(min(len(current_clans), 4))
                for idx, cname in enumerate(current_clans):
                    with logo_cols[idx % 4]:
                        st.markdown(f'<div style="display:flex;align-items:center;gap:8px;margin-bottom:6px;">{get_clan_logo_html(cname, size=32)}<span><strong>{cname}</strong></span></div>', unsafe_allow_html=True)
                        up_logo = st.file_uploader(
                            f"Logo for {cname}",
                            type=["png", "jpg", "jpeg", "webp", "svg"],
                            key=f"logo_up_{idx}",
                            label_visibility="collapsed"
                        )
                        if up_logo is not None:
                            save_clan_logo(cname, up_logo)
                            st.success(f"Logo updated for {cname}")
                            st.rerun()

        # --- SUBTAB 3: DIRECTORY & STATS ---
        with admin_sec_dir:
            st.markdown("#### Clan Directory & Department Distribution")
            db = st.session_state.db
            if "Clan" not in db.columns:
                st.info("No clan data available yet.")
            else:
                dept_col = None
                for c in db.columns:
                    if any(term in c.lower() for term in ["dept", "branch", "stream"]):
                        dept_col = c
                        break

                f1, f2, f3 = st.columns(3)
                with f1:
                    all_clans = ["All Clans"] + sorted(list(db["Clan"].dropna().unique()))
                    selected_clan = st.selectbox("Filter by Clan", options=all_clans)
                with f2:
                    if dept_col:
                        all_depts = ["All Departments"] + sorted(list(db[dept_col].dropna().unique()))
                        selected_dept = st.selectbox("Filter by Department", options=all_depts)
                    else:
                        selected_dept = "All Departments"
                with f3:
                    search_query = st.text_input("Filter by Name / Enrollment", "")

                filtered_df = db.copy()
                if selected_clan != "All Clans":
                    filtered_df = filtered_df[filtered_df["Clan"] == selected_clan]
                if dept_col and selected_dept != "All Departments":
                    filtered_df = filtered_df[filtered_df[dept_col] == selected_dept]
                if search_query:
                    q = search_query.strip().lower()
                    mask = filtered_df.astype(str).apply(lambda row: row.str.lower().str.contains(q, na=False)).any(axis=1)
                    filtered_df = filtered_df[mask]

                st.write(f"Showing **{len(filtered_df)}** of **{len(db)}** students:")
                st.dataframe(filtered_df, use_container_width=True, hide_index=True)

                if dept_col:
                    st.markdown("#### Visual Breakdown (Department x Clan)")
                    dept_chart_data = pd.crosstab(db[dept_col], db["Clan"])
                    st.bar_chart(dept_chart_data)

        with admin_sec_vote:
            st.markdown("#### Clan Voting Link")
            st.write("The Vote for your clan button in the result popup opens this link in a new tab.")
            with st.form("vote_link_form"):
                vote_url = st.text_input("Vote URL", value=load_vote_url(), placeholder="https://haveapick.com/your-poll")
                if st.form_submit_button("Save Vote Link", type="primary"):
                    try:
                        save_vote_url(vote_url)
                    except ValueError as error:
                        st.error(str(error))
                    else:
                        st.success("Vote link saved.")

        # --- ADMIN SECURITY (CHANGE PASSWORD) ---
        with admin_sec_pass:
            st.markdown("#### Change Admin Password")
            if os.environ.get("ADMIN_PASSWORD_HASH"):
                st.info("Update the admin password in Streamlit Cloud Secrets.")
            else:
                with st.form("change_password_form"):
                    curr_pw = st.text_input("Current Password", type="password")
                    new_pw = st.text_input("New Password", type="password")
                    confirm_pw = st.text_input("Confirm New Password", type="password")
                    if st.form_submit_button("Update Password", type="primary"):
                        if not verify_password(curr_pw, admin_cfg["password_hash"]):
                            st.error("Current password is incorrect.")
                        elif len(new_pw) < MIN_PASSWORD_LENGTH:
                            st.warning(f"New password must be at least {MIN_PASSWORD_LENGTH} characters long.")
                        elif new_pw != confirm_pw:
                            st.error("New passwords do not match.")
                        else:
                            save_admin_config(admin_cfg["username"], new_pw)
                            st.session_state.admin_logged_in = False
                            st.session_state.admin_password_updated = True
                            st.rerun()


student_page = st.Page(render_student_page, title="Find Your Clan | HAVEAPICK Campus", default=True)
admin_page = st.Page(render_admin_page, title="Admin Login | HAVEAPICK Campus", url_path="admin-login", visibility="hidden")
st.navigation([student_page, admin_page], position="hidden").run()

st.markdown(f'<div class="site-footer"><span>Made for campus by final year seniors Chinmay, Jatin and Nitin. <a href="{PROMO_URL}" target="_blank" rel="noopener noreferrer">Explore HAVEAPICK ↗</a></span></div>', unsafe_allow_html=True)
