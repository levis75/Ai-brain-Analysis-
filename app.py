import streamlit as st
from groq import Groq
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
import io, base64, json, sqlite3, hashlib, os, re

st.set_page_config(page_title="AI Brain Analytics — Global & National School Suite", page_icon="🎓", layout="wide")

def get_bg_css():
    if os.path.exists("file_000000007a3c82109b64eb12eb2cfaaa.png"):
        with open("file_000000007a3c82109b64eb12eb2cfaaa.png", "rb") as f:
            b64_bg = base64.b64encode(f.read()).decode("utf-8")
        return f"""
        [data-testid="stAppViewContainer"], .stApp {{
            background-image: linear-gradient(rgba(7, 11, 20, 0.28), rgba(11, 17, 32, 0.35)),
                              url("data:image/png;base64,{b64_bg}") !important;
            background-size: cover !important;
            background-position: center !important;
            background-attachment: fixed !important;
        }}
        """
    return """
    [data-testid="stAppViewContainer"], .stApp {
        background: radial-gradient(circle at top right, #1E1B4B 0%, #0B1120 45%, #050811 100%) !important;
    }
    """
st.markdown(f"""
<style>
{get_bg_css()}
[data-testid="stHeader"] {{ background: rgba(0,0,0,0) !important; }}
[data-testid="stMainBlockContainer"] {{
    background: rgba(15, 23, 42, 0.85);
    backdrop-filter: blur(6px);
    border-radius: 20px;
    padding: 1.8rem;
    margin-top: 1rem;
    border: 1px solid rgba(56, 189, 248, 0.55);
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.65);
}}
h1, h2, h3, label, p, li, td, th {{ color: #F8FAFC !important; text-shadow: 0 1px 3px rgba(0,0,0,0.9); }}
h1, h2 {{
    background: linear-gradient(90deg, #38BDF8, #818CF8, #FBBF24);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    text-shadow: none !important;
    font-weight: 800 !important;
}}
table {{ background-color: rgba(15, 23, 42, 0.92) !important; border-collapse: collapse !important; width: 100% !important; }}
th, td {{ border: 1px solid rgba(56, 189, 248, 0.4) !important; padding: 8px !important; }}
div.stButton > button {{
    background: linear-gradient(135deg, #0284C7 0%, #4F46E5 50%, #7C3AED 100%);
    color: #FFFFFF !important;
    border: 1px solid rgba(255, 255, 255, 0.25);
    border-radius: 14px;
    font-weight: 700;
}}
.teacher-card {{
    background: rgba(15, 23, 42, 0.88);
    border: 1px solid rgba(56, 189, 248, 0.45);
    border-left: 5px solid #F59E0B;
    border-radius: 16px;
    padding: 16px 20px;
    margin-bottom: 14px;
}}
</style>
""", unsafe_allow_html=True)
client = Groq(api_key=st.secrets["GROQ_API_KEY"])

def process_avatar(uploaded_file):
    if uploaded_file is None:
        return ""
    img = Image.open(uploaded_file).convert("RGB")
    img.thumbnail((220, 220))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode("utf-8")

def init_db():
    conn = sqlite3.connect("school_analytics_enterprise.db")
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS teachers (login_id TEXT PRIMARY KEY, full_name TEXT, school_name TEXT, department TEXT, password_hash TEXT, pin_hash TEXT, avatar_b64 TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS students (id INTEGER PRIMARY KEY AUTOINCREMENT, teacher_id TEXT, adm_no TEXT, student_name TEXT, student_level TEXT, photo_b64 TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS saved_exams (id INTEGER PRIMARY KEY AUTOINCREMENT, login_id TEXT, exam_title TEXT, results_json TEXT)")
    conn.commit()
    conn.close()

def hash_val(val):
    return hashlib.sha256(val.strip().encode("utf-8")).hexdigest()

def register_teacher(lid, fname, sname, dept, pw, pin, av_b64):
    conn = sqlite3.connect("school_analytics_enterprise.db")
    c = conn.cursor()
    try:
        c.execute("INSERT INTO teachers VALUES (?, ?, ?, ?, ?, ?, ?)", (lid.lower().strip(), fname.strip(), sname.strip(), dept.strip(), hash_val(pw), hash_val(pin), av_b64))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        conn.close()
        return False

def login_teacher(lid, pw):
    conn = sqlite3.connect("school_analytics_enterprise.db")
    c = conn.cursor()
    c.execute("SELECT full_name, school_name, department, avatar_b64 FROM teachers WHERE login_id=? AND password_hash=?", (lid.lower().strip(), hash_val(pw)))
    row = c.fetchone()
    conn.close()
    return row

def update_teacher_avatar(lid, av_b64):
    conn = sqlite3.connect("school_analytics_enterprise.db")
    c = conn.cursor()
    c.execute("UPDATE teachers SET avatar_b64=? WHERE login_id=?", (av_b64, lid))
    conn.commit()
    conn.close()

def reset_teacher_password(lid, pin, new_pw):
    conn = sqlite3.connect("school_analytics_enterprise.db")
    c = conn.cursor()
    c.execute("SELECT login_id FROM teachers WHERE login_id=? AND pin_hash=?", (lid.lower().strip(), hash_val(pin)))
    if c.fetchone():
        c.execute("UPDATE teachers SET password_hash=? WHERE login_id=?", (hash_val(new_pw), lid.lower().strip()))
        conn.commit()
        conn.close()
        return True
    conn.close()
    return False

def add_student_profile(tid, adm, sname, slevel, sb64):
    conn = sqlite3.connect("school_analytics_enterprise.db")
    c = conn.cursor()
    c.execute("INSERT INTO students (teacher_id, adm_no, student_name, student_level, photo_b64) VALUES (?, ?, ?, ?, ?)", (tid, adm.strip(), sname.strip(), slevel.strip(), sb64))
    conn.commit()
    conn.close()

def get_students(tid):
    conn = sqlite3.connect("school_analytics_enterprise.db")
    c = conn.cursor()
    c.execute("SELECT id, adm_no, student_name, student_level, photo_b64 FROM students WHERE teacher_id=? ORDER BY student_name ASC", (tid,))
    rows = c.fetchall()
    conn.close()
    return rows

def save_exam_record(lid, title, df):
    conn = sqlite3.connect("school_analytics_enterprise.db")
    c = conn.cursor()
    c.execute("INSERT INTO saved_exams (login_id, exam_title, results_json) VALUES (?, ?, ?)", (lid, title, df.to_json(orient="records")))
    conn.commit()
    conn.close()

def get_teacher_exams(lid):
    conn = sqlite3.connect("school_analytics_enterprise.db")
    c = conn.cursor()
    c.execute("SELECT id, exam_title, results_json FROM saved_exams WHERE login_id=? ORDER BY id DESC", (lid,))
    rows = c.fetchall()
    conn.close()
    return rows

def delete_teacher_exam(exam_id, lid):
    conn = sqlite3.connect("school_analytics_enterprise.db")
    c = conn.cursor()
    c.execute("DELETE FROM saved_exams WHERE id=? AND login_id=?", (exam_id, lid))
    conn.commit()
    conn.close()

init_db()

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if not st.session_state.logged_in:
    st.title("🔐 AI Brain Analytics — Global Educator & Principal Portal")
    st.caption("Ingia na Email au Namba Yako ya Simu • Kila Mwalimu Ana Akaunti Yake, Shule Yake, na Wanafunzi Wake")
    t_login, t_reg, t_forgot = st.tabs(["🔑 Ingia (Login)", "📝 Jisajili Mpya (Sign Up)", "🔄 Forgot Password"])

    with t_login:
        l_id = st.text_input("📧 Email au Namba ya Simu:", key="l_id", placeholder="Mfano: wafulalevis75@gmail.com au 0712345678")
        l_pass = st.text_input("🔒 Password:", type="password", key="l_p")
        if st.button("🚀 Ingia Kwenye Portal", use_container_width=True):
            user_data = login_teacher(l_id, l_pass)
            if user_data:
                st.session_state.logged_in = True
                st.session_state.login_id = l_id.lower().strip()
                st.session_state.full_name = user_data[0]
                st.session_state.school_name = user_data[1]
                st.session_state.department = user_data[2]
                st.session_state.avatar_b64 = user_data[3]
                st.rerun()
            else:
                st.error("❌ Email/Simu au Password si sahihi.")

    with t_reg:
        r_name = st.text_input("👨‍🏫 Jina Kamili:", placeholder="Mfano: Tr. Levis Wafula")
        r_school = st.text_input("🏫 Jina la Shule / Chuo:", placeholder="Mfano: Karen Technical Training Institute")
        r_dept = st.text_input("📘 Idara / Masomo:", placeholder="Mfano: ICT & Mathematics")
        r_id = st.text_input("📧 Email au Namba ya Simu:", placeholder="Mfano: levis.ktti@gmail.com")
        r_pass = st.text_input("🔒 Weka Password:", type="password")
        r_pin = st.text_input("🛡️ Weka 4-Digit Recovery PIN:", max_chars=6, placeholder="Mfano: 2026")
        r_photo = st.file_uploader("📸 Optional: Picha Yako ya Wasifu:", type=["jpg", "jpeg", "png"])
        if st.button("✅ Fungua Akaunti", use_container_width=True):
            if r_name and r_school and r_id and len(r_pass) >= 4 and len(r_pin) >= 4:
                if register_teacher(r_id, r_name, r_school, r_dept or "General", r_pass, r_pin, process_avatar(r_photo)):
                    st.success("🎉 Akaunti imeundwa! Ingia sasa kwenye 'Ingia (Login)'.")
                else:
                    st.warning("⚠️ Email au Namba hiyo tayari imesajiliwa.")
            else:
                st.warning("⚠️ Jaza sehemu zote muhimu.")

    with t_forgot:
        f_id = st.text_input("📧 Email au Namba Yako ya Simu:", key="f_id")
        f_pin = st.text_input("🛡️ Recovery PIN Yako:", type="password", key="f_pin")
        f_new_pw = st.text_input("🔑 Password Mpya:", type="password", key="f_npw")
        if st.button("🔄 Badilisha Password", use_container_width=True):
            if f_id and f_pin and len(f_new_pw) >= 4 and reset_teacher_password(f_id, f_pin, f_new_pw):
                st.success("✅ Password imebadilishwa! Kazi zako ziko salama.")
            else:
                st.error("❌ Taarifa si sahihi.")
    st.stop()
p_col1, p_col2, p_col3 = st.columns(3)
with p_col1:
    if st.session_state.get("avatar_b64"):
        st.image(base64.b64decode(st.session_state.avatar_b64), width=80)
    else:
        st.markdown("### 👨‍🏫")
with p_col2:
    st.markdown(f"""
    <div class="teacher-card">
        <h3 style="margin:0;">🏫 {st.session_state.school_name}</h3>
        <p style="margin:4px 0 0 0; color:#93C5FD !important;">👤 <b>{st.session_state.full_name}</b> • 📘 {st.session_state.department} • 🛡️ Enterprise School Analytics</p>
    </div>
    """, unsafe_allow_html=True)
with p_col3:
    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.logged_in = False
        st.rerun()

def get_curriculum_grade(score, country, level):
    if "University" in level or "TVET" in level:
        return "A (First Class)" if score >= 70 else "B (Second Upper)" if score >= 60 else "C (Second Lower)" if score >= 50 else "D (Pass)" if score >= 40 else "E/F (Fail)"
    if "Kenya" in country and ("Primary" in level or "Junior" in level):
        return "EE (Exceeding)" if score >= 80 else "ME (Meeting)" if score >= 60 else "AE (Approaching)" if score >= 40 else "BE (Below)"
    if "Kenya" in country:
        return "A" if score >= 80 else "A-" if score >= 75 else "B+" if score >= 70 else "B" if score >= 65 else "B-" if score >= 60 else "C+" if score >= 55 else "C" if score >= 50 else "C-" if score >= 45 else "D+" if score >= 40 else "D" if score >= 35 else "D-" if score >= 30 else "E"
    if "Uganda" in country:
        return "D1" if score >= 80 else "D2" if score >= 75 else "C3-C6" if score >= 55 else "P7-P8" if score >= 45 else "F9"
    if "Tanzania" in country:
        return "A" if score >= 75 else "B" if score >= 65 else "C" if score >= 45 else "D" if score >= 30 else "F"
    if "Nigeria" in country:
        return "A1" if score >= 75 else "B2-B3" if score >= 65 else "C4-C6" if score >= 50 else "D7-E8" if score >= 40 else "F9"
    if "South Africa" in country:
        return "Level 7" if score >= 80 else "Level 6" if score >= 70 else "Level 5" if score >= 60 else "Level 4" if score >= 50 else "Level 1-3"
    if "UK" in country:
        return "Grade 9 / A*" if score >= 90 else "Grade 8 / A" if score >= 80 else "Grade 7 / A" if score >= 70 else "Grade 6 / B" if score >= 60 else "Grade 4-5 / C" if score >= 40 else "U"
    if "China" in country:
        return "优秀 (90+)" if score >= 90 else "良好 (80-89)" if score >= 80 else "中等 (70-79)" if score >= 70 else "及格 (60-69)" if score >= 60 else "不及格 (<60)"
    if "India" in country:
        return "A1" if score >= 91 else "A2" if score >= 81 else "B1" if score >= 71 else "B2" if score >= 61 else "C1-D" if score >= 33 else "E"
    if "Canada" in country:
        return "Level 4 (A)" if score >= 80 else "Level 3 (B)" if score >= 70 else "Level 2 (C)" if score >= 60 else "Level 1 (D)" if score >= 50 else "R (<50%)"
    return "A (4.0)" if score >= 90 else "B (3.0)" if score >= 80 else "C (2.0)" if score >= 70 else "D (1.0)" if score >= 60 else "F"

def draw_exam_diagram(subject_txt, specific_topic_txt):
    def draw_exam_diagram(subject_txt, specific_topic_txt):
    img = Image.new("RGB", (880, 340), (255, 255, 255))
    d = ImageDraw.Draw(img)
    try:
        font_lg = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
        font_md = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
    except Exception:
        font_lg = ImageFont.load_default()
        font_md = ImageFont.load_default()

    subj_low = subject_txt.lower()
    q_txt = (subject_txt + " " + specific_topic_txt).lower()

    if any(k in subj_low for k in ["math", "geom", "trig", "alg", "calc", "stat"]):
        if any(k in q_txt for k in ["circ", "rad", "diam", "chord", "arc", "sect"]):
            d.ellipse([290, 45, 590, 295], fill=(239, 246, 255), outline=(15, 23, 42), width=4)
            d.ellipse([435, 165, 445, 175], fill=(15, 23, 42))
            d.line([(440, 170), (590, 170)], fill=(220, 38, 38), width=4)
            d.line([(310, 100), (570, 240)], fill=(2, 132, 199), width=4)
            pts = [("A", (200, 170), (440, 170)), ("B", (680, 170), (530, 170)), ("C", (680, 240), (510, 210))]
        else:
            d.polygon([(440, 50), (250, 285), (630, 285)], fill=(254, 249, 195), outline=(15, 23, 42), width=4)
            d.line([(440, 50), (440, 285)], fill=(2, 132, 199), width=3)
            d.rectangle([440, 265, 460, 285], outline=(15, 23, 42), width=2)
            pts = [("A", (440, 25), (440, 50)), ("B", (215, 285), (250, 285)), ("C", (665, 285), (630, 285))]

    elif any(k in subj_low for k in ["phys", "elec", "mech", "eng", "auto", "build"]):
        # Electrical Circuit / Engineering Setup
        d.rectangle([230, 65, 650, 275], outline=(15, 23, 42), width=4)
        d.rectangle([380, 45, 500, 85], fill=(253, 224, 71), outline=(15, 23, 42), width=3)
        d.ellipse([620, 140, 680, 200], fill=(186, 230, 253), outline=(15, 23, 42), width=3)
        d.line([(205, 155), (255, 155)], fill=(220, 38, 38), width=5)
        d.line([(215, 175), (245, 175)], fill=(15, 23, 42), width=5)
        pts = [("A", (130, 165), (215, 165)), ("B", (440, 20), (440, 45)), ("C", (750, 170), (680, 170))]

    elif any(k in subj_low for k in ["chem", "lab", "biochem"]):
        # Chemistry Titration / Apparatus Setup
        d.line([(280, 35), (280, 295)], fill=(15, 23, 42), width=6)
        d.line([(230, 295), (360, 295)], fill=(15, 23, 42), width=6)
        d.rectangle([415, 35, 445, 165], fill=(224, 242, 254), outline=(15, 23, 42), width=3)
        d.line([(280, 95), (415, 95)], fill=(15, 23, 42), width=4)
        d.polygon([(380, 290), (480, 290), (450, 195), (410, 195)], fill=(186, 230, 253), outline=(15, 23, 42), width=4)
        pts = [("A", (550, 80), (445, 80)), ("B", (180, 95), (280, 95)), ("C", (550, 250), (465, 250))]

    elif any(k in subj_low for k in ["geo", "env", "earth", "climat"]):
        # Geography Relief / Mountain & River Cross-Section
        d.polygon([(180, 285), (320, 75), (460, 220), (580, 140), (720, 285)], fill=(187, 247, 208), outline=(20, 83, 45), width=4)
        d.ellipse([435, 205, 485, 230], fill=(56, 189, 248), outline=(2, 132, 199), width=2)
        pts = [("A", (320, 40), (320, 75)), ("B", (460, 165), (460, 205)), ("C", (670, 180), (630, 200))]

    elif any(k in subj_low for k in ["bus", "econ", "comm", "acc", "fin"]):
        # Economics Supply & Demand Curves
        d.line([(240, 50), (240, 285)], fill=(15, 23, 42), width=4)
        d.line([(240, 285), (650, 285)], fill=(15, 23, 42), width=4)
        d.line([(270, 80), (600, 255)], fill=(220, 38, 38), width=4)
        d.line([(270, 255), (600, 80)], fill=(2, 132, 199), width=4)
        pts = [("A", (640, 75), (600, 80)), ("B", (435, 120), (435, 168)), ("C", (640, 255), (600, 255))]

    elif any(k in subj_low for k in ["ict", "comp", "tech"]):
        if any(k in q_txt for k in ["net", "topo", "lan", "wan", "rout", "switch"]):
            d.rectangle([380, 35, 500, 95], fill=(30, 41, 59), outline=(15, 23, 42), width=3)
            d.ellipse([395, 140, 485, 190], fill=(56, 189, 248), outline=(15, 23, 42), width=3)
            d.line([(440, 95), (440, 140)], fill=(15, 23, 42), width=4)
            for nx in range(220, 700, 220):
                d.line([(440, 190), (nx, 245)], fill=(15, 23, 42), width=3)
                d.rectangle([nx - 45, 245, nx + 45, 290], fill=(148, 163, 184), outline=(15, 23, 42), width=3)
            pts = [("A", (250, 65), (380, 65)), ("B", (610, 165), (485, 165)), ("C", (760, 265), (705, 265))]
        else:
            d.rounded_rectangle([190, 45, 460, 215], radius=12, fill=(30, 41, 59), outline=(15, 23, 42), width=4)
            d.rectangle([208, 62, 442, 195], fill=(56, 189, 248))
            d.rounded_rectangle([510, 45, 645, 265], radius=10, fill=(51, 65, 85), outline=(15, 23, 42), width=4)
            d.rounded_rectangle([190, 245, 460, 285], radius=8, fill=(100, 116, 139), outline=(15, 23, 42), width=3)
            pts = [("A", (110, 125), (190, 125)), ("B", (730, 155), (645, 155)), ("C", (110, 265), (190, 265))]

    elif any(k in subj_low for k in ["bio", "agri", "bot", "zool", "med", "nurs", "health"]):
        d.rectangle([250, 45, 630, 285], fill=(187, 247, 208), outline=(20, 83, 45), width=6)
        d.ellipse([365, 105, 515, 235], fill=(186, 230, 253), outline=(2, 132, 199), width=3)
        d.ellipse([290, 90, 355, 150], fill=(185, 28, 28), outline=(127, 29, 29), width=3)
        d.ellipse([530, 190, 595, 240], fill=(21, 128, 61), outline=(20, 83, 45), width=2)
        pts = [("A", (150, 120), (290, 120)), ("B", (730, 170), (515, 170)), ("C", (730, 225), (595, 220))]

    else:
        d.polygon([(330, 285), (550, 285), (480, 125), (400, 125)], fill=(186, 230, 253), outline=(15, 23, 42), width=4)
        d.rectangle([400, 55, 480, 125], fill=(224, 242, 254), outline=(15, 23, 42), width=4)
        d.line([(440, 35), (440, 240)], fill=(220, 38, 38), width=4)
        pts = [("A", (180, 85), (400, 85)), ("B", (710, 140), (440, 140)), ("C", (710, 235), (525, 235))]

    for lbl, (lx, ly), (tx, ty) in pts:
        d.line([(lx, ly), (tx, ty)], fill=(220, 38, 38), width=4)
        d.ellipse([lx - 20, ly - 20, lx + 20, ly + 20], fill=(220, 38, 38))
        d.text((lx - 8, ly - 12), lbl, fill=(255, 255, 255), font=font_lg)
    d.text((25, 310), f"Fig: {subject_txt.title()} — {specific_topic_txt[:45].title()}", fill=(15, 23, 42), font=font_md)
    return img
def img_to_b64(uploaded_file):
    img = Image.open(uploaded_file).convert("RGB")
    img.thumbnail((1200, 1200))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode("utf-8")

def parse_json_clean(raw_str):
    txt = raw_str.strip()
    if "```json" in txt:
        txt = txt.split("```json", 1)[1].split("```", 1)[0].strip()
    elif "```" in txt:
        txt = txt.split("```", 1)[1].split("```", 1)[0].strip()
    return json.loads(txt)

def grade_single_paper(b64_img, idx_num, subject_s, max_marks, scheme_txt, country, level):
    prompt = f"""
    You are an expert examiner for {st.session_state.school_name} ({country}) marking a {level} exam paper for {subject_s} (Out of {max_marks} marks).
    Answer Key: {scheme_txt if scheme_txt else f"Use standard {country} {level} curriculum answers."}
    Read the student's name (if unreadable, use "Student {idx_num}"), mark every question accurately, calculate raw score out of {max_marks} and percentage (0-100), extract written answers summary, check if copied word-for-word from textbook ("Textbook/AI Copy" or "Original"), identify weak topic, and write a 2-sentence remark.
    Return ONLY valid JSON:
    {{"student_name": "Name", "raw_score": 35, "max_marks": {max_marks}, "percentage": 70, "answers_fingerprint": "Q1=45...", "textbook_copy_flag": "Original", "weakness_detected": "Struggles with...", "report_remark": "Good effort..."}}
    """
    for m_id in ["meta-llama/llama-4-scout-17b-16e-instruct", "qwen/qwen3.8-27b", "meta-llama/llama-4-maverick-17b-128e-instruct"]:
        try:
            res = client.chat.completions.create(
                model=m_id,
                messages=[{"role": "user", "content": [{"type": "text", "text": prompt}, {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}}]}],
                temperature=0.2, max_tokens=900
            )
            return parse_json_clean(res.choices[0].message.content)
        except Exception:
            continue
    return {"student_name": f"Student {idx_num}", "raw_score": 0, "max_marks": max_marks, "percentage": 0, "answers_fingerprint": "", "textbook_copy_flag": "Unknown", "weakness_detected": "Unclear image", "report_remark": "Re-upload clearer photo."}

def detect_peer_copying(results_list):
    if len(results_list) < 2:
        return results_list
    roster_txt = "\n".join([f"- {r['Student Name']} ({r['Percentage (%)']}%): {r['_fp']}" for r in results_list])
c1, c2, c3 = st.columns(3)
with c1:
    country = st.selectbox("🌍 Nchi:", ["🇰🇪 Kenya (CBC / KCSE / Uni)", "🇺🇬 Uganda (UNEB / Uni)", "🇹🇿 Tanzania (NECTA / Uni)", "🇳🇬 Nigeria (WAEC / Uni)", "🇿🇦 South Africa (CAPS)", "🇬🇧 UK (GCSE / Uni)", "🇺🇸 USA (GPA)", "🇨🇳 China (Gaokao)", "🇮🇳 India (CBSE)", "🇨🇦 Canada (Levels 1-4)"])
with c2:
    edu_level = st.selectbox("🎓 Ngazi ya Elimu:", ["1. Primary School", "2. Junior Secondary", "3. High School", "4. TVET / College", "5. University"])
with c3:
    class_name = st.text_input("🏫 Darasa / Kozi:", value="Form 4 / TVET Year 1")
    
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "📝 1. Exam & Practicals",
    "📸 2. Auto-Mark & Copy Check",
    "📊 3. Principal Analytics, Report Card & SMS",
    "🗂️ 4. Matokeo Yangu",
    "👨‍🎓 5. Student Profiles",
    "🎙️ 6. AI Voice Assistant"
])
with tab1:
    st.subheader("📝 Global & National Exam Generator (All Levels • Zero-Error Curriculum Engine)")
    country_formats = {
        "Kenya": [
            "KNEC TVET / Diploma / Certificate (Section A: 40 Marks, Section B: 60 Marks)",
            "CDACC / CBET Competency Assessment (Written + Practical Tasks)",
            "KCSE High School — Paper 1 (80 Marks • Short Structured)",
            "KCSE High School — Paper 2 (80 Marks • Structured + Essays)",
            "KCSE / College — Paper 3 PRACTICAL EXAM (Apparatus & Table • 40 Marks)",
            "KCSE English 101/3 (Composition & Set Books: The Samaritan, Silent Song)",
            "KCSE Kiswahili 102/3 Fasihi (Ushairi, Nguu za Jadi, Bembea ya Maisha)",
            "CBC Primary / Junior School — KPSEA / KJSEA (Competency Tasks)",
            "University Senate Exam (Q1 Compulsory 30 Marks + Section B)"
        ],
        "Uganda": [
            "UNEB UCE / UACE — Paper 1 (Objective & Short Structured • 80 Marks)",
            "UNEB UCE / UACE — Paper 2 (Long Structured & Essays • 80 Marks)",
            "UNEB Science / ICT — Paper 3 PRACTICAL EXAM (40 Marks)",
            "UNEB PLE Primary Leaving Examination (Section A & B • 100 Marks)",
            "UBTEB Uganda TVET / Technical Diploma Exam (Section A & B • 100 Marks)",
            "Uganda University Senate Examination (Makerere / Kyambogo Standard)"
        ],
        "Tanzania": [
            "NECTA CSEE / ACSEE — Sehemu A, B & C (100 Marks)",
            "NECTA Practical Examination — Paper 2/3 (Apparatus & Observation Table • 50 Marks)",
            "NECTA PSLE Primary Examination (Sehemu A & B • 50 Marks)",
            "VETA / NACTE Tanzania TVET & College Assessment (100 Marks)",
            "Tanzania University Examination (UDSM Standard • 100 Marks)"
        ],
        "Nigeria": [
            "WAEC / NECO WASSCE — Paper 1 (Objective A-D) & Paper 2 (Theory/Essay)",
            "WAEC / NECO — Paper 3 PRACTICAL / Alternative to Practical (50 Marks)",
            "BECE Junior Secondary Examination (Objective & Theory)",
            "NBTE Nigerian Polytechnic / TVET Examination (100 Marks)",
            "Nigerian University Examination (NUC Standard • 100 Marks)"
        ],
        "South Africa": [
            "DBE National Senior Certificate (NSC / CAPS — Paper 1 • 150 Marks)",
            "DBE National Senior Certificate (NSC / CAPS — Paper 2 • 150 Marks)",
            "CAPS Practical Assessment Task (PAT / Lab Exam • 50 Marks)",
            "DHET TVET College NATED (N1–N6) Examination (100 Marks)",
            "South African University Examination (100 Marks)"
        ],
        "UK": [
            "UK GCSE / IGCSE (AQA / Edexcel — Foundation & Higher Tier • 80 Marks)",
            "UK A-Level Structured & Extended Response Paper (100 Marks)",
            "UK BTEC / Pearson Vocational Technical Assessment",
            "UK University Honours Degree Examination (100 Marks)"
        ],
        "USA": [
            "USA Common Core / State Standardized Assessment (MCQs + Constructed Response)",
            "USA Advanced Placement (AP Exam — Section I MCQ & Section II FRQ)",
            "USA Community College / University Midterm & Final Exam (100 Points)"
        ],
        "China": [
            "China Gaokao National College Entrance Style (选择题 MCQ + 解答题 Structured)",
            "China Zhongkao Junior Secondary Assessment (100 Marks)",
            "China University / Polytechnic Examination (100 Marks)"
        ],
        "India": [
            "CBSE / ICSE Board Pattern (Section A MCQs, B Short, C Long, D Case-Study • 80 Marks)",
            "CBSE Science / Computer Practical Examination (30 Marks)",
            "AICTE / Indian University Semester Examination (100 Marks)"
        ],
        "Canada": [
            "Canadian Provincial Curriculum Assessment (Knowledge, Thinking, Communication, Application)",
            "Canadian College / University Diploma & Degree Exam (100 Marks)"
        ]
    }
    active_c_key = next((k for k in country_formats if k in country), "Kenya")
    ex_c1, ex_c2 = st.columns(2)
    with ex_c1:
        custom_exam_name = st.text_input("🏆 Jina la Mtihani:", value="END OF TERM / MODULE EXAMINATION")
    with ex_c2:
        exam_format_choice = st.selectbox(f"🏛️ Chagua Mfumo wa Mtihani ({active_c_key}):", country_formats[active_c_key])
        
    ex_c3, ex_c4, ex_c5 = st.columns(3)
    with ex_c3:
        gen_subj = st.text_input("📘 Somo / Course Unit:", value="ICT / Computer Applications", key="g_sub")
    with ex_c4:
        paper_code = st.text_input("🔢 Unit / Subject Code:", value="ICT-101")
    with ex_c5:
        exam_duration = st.text_input("⏱️ Muda (Duration):", value="2 HOURS")
    gen_topic = st.text_area("🎯 Mada Ulizofundisha (Topics Covered — Mtihani utatoka hapa):", value="1. Computer Hardware & Input/Output Devices\n2. Local Area Networking & Topologies\n3. CPU Architecture & Operating Systems", height=85)
    text_only_subjects = ["eng", "kisw", "composition", "insha", "fasihi", "lit", "hist", "cre", "ire", "bus", "econ", "law", "relig", "social"]
    is_text_subject = any(w in (gen_subj + " " + exam_format_choice).lower() for w in text_only_subjects)

    opt1, opt2 = st.columns(2)
    with opt1:
        gen_q_count = st.slider("🔢 Idadi ya Maswali:", 3, 25, 4 if is_text_subject and "101/3" in exam_format_choice else 10)
    with opt2:
        include_diagram = st.checkbox("🖼️ Weka Michoro / Diagrams Kwenye Mtihani", value=(not is_text_subject))
        
    is_text_subject = any(w in (gen_subj + " " + exam_format_choice).lower() for w in text_only_subjects)
    text_only_subjects = ["eng", "kisw", "composition", "insha", "fasihi", "lit", "hist", "cre", "ire", "law", "relig", "french", "german", "arabic"]
    students_db = get_students(st.session_state.login_id)
    stu_options = ["General Class Paper (Mistari Tupu ya Kujaza)"] + [f"{s[2]} | Index/Adm: {s[1]}" for s in students_db]
    selected_stu_label = st.selectbox("👨‍🎓 Chagua Mwanafunzi (au General):", stu_options)

    b_col1, b_col2 = st.columns(2)
    gen_single_btn = b_col1.button("✨ Tengeneza Mtihani & Hifadhi Kwenye Akaunti", use_container_width=True)
    gen_auto_btn = b_col2.button(f"⚡ AUTO-GENERATE DARASA ZIMA ({len(students_db)} Students)", use_container_width=True)
    if gen_single_btn or gen_auto_btn:
        max_sc = "100" if ("TVET" in exam_format_choice or "University" in exam_format_choice or "CDACC" in exam_format_choice or "UBTEB" in exam_format_choice or "NECTA" in exam_format_choice) else ("40" if "PRACTICAL" in exam_format_choice else "80")
        country_blueprints = {
            "Kenya": "Follow official KNEC / KICD (CBC, KCSE, or TVET) exam structure, Kenyan context/examples, and KNEC marking rubrics.",
            "Uganda": "Follow official UNEB / UBTEB (PLE, UCE, UACE, or TVET) exam format with Section A and Section B and Ugandan context.",
            "Tanzania": "Follow official NECTA / VETA (PSLE, CSEE, ACSEE) exam structure divided into Sehemu A, Sehemu B, and Sehemu C.",
            "Nigeria": "Follow official WAEC / NECO (WASSCE) exam structure with Paper 1 (Objective A-D) and Paper 2 (Theory/Essay).",
            "South Africa": "Follow official DBE (CAPS / NSC) exam paper format with Question 1 Multiple Choice followed by structured questions.",
            "UK": "Follow official UK GCSE / A-Level (AQA/Edexcel) structure with command words and level-based mark schemes.",
            "USA": "Follow official USA Common Core / AP exam format with Part I Multiple Choice and Part II Free-Response Questions.",
            "China": "Follow official China National Curriculum / Gaokao style with Section I Multiple Choice and Section II Analytical Problem Solving.",
            "India": "Follow official CBSE / ICSE board pattern: Section A MCQs, Section B Short Answer, Section C Long Answer, Section D Case-Study.",
            "Canada": "Follow official Canadian Provincial Curriculum assessment structure."
        }
        selected_blueprint = country_blueprints.get(active_c_key, country_blueprints["Kenya"])

        level_rigor = {
            "1. Primary School": "PRIMARY LEVEL (Ages 6-12): Clear, simple language and foundational competency questions.",
            "2. Junior Secondary": "JUNIOR SECONDARY LEVEL (Grades 7-9): Applied scenarios and structured competency tasks.",
            "3. High School": "HIGH SCHOOL NATIONAL EXAM LEVEL: Rigorous national examination verbs and standard syllabus depth.",
            "4. TVET / College": "TVET / TECHNICAL COLLEGE LEVEL: Hands-on technical procedures, industry standards, diagnostics, and practical competence.",
            "5. University": "UNIVERSITY DEGREE LEVEL: Deep theoretical mastery, critical evaluation, complex problem-solving, and academic rigor."
        }
        rigor_instruction = level_rigor.get(edu_level, level_rigor["3. High School"])

        diag_rule = f"Analyze the teacher's topics ({gen_topic}) and select 1 to 2 distinct questions ONLY if a visual diagram genuinely tests the concept. Immediately BEFORE each selected diagram question, output [[DRAW:TOPIC_KEYWORD]] on its own line replacing TOPIC_KEYWORD with the sub-topic, and ask students to identify parts A, B, and C, state their functions, and explain practical applications." if (include_diagram and not is_text_subject) else "DO NOT include any [[DRAW:...]] tags or diagram questions in this exam."
        diag_rule = f"MANDATORY DIAGRAM RULE: Include 2 visual diagram questions strictly matching the subject ({gen_subj}) and topics ({gen_topic}). Immediately BEFORE the first diagram question, output [[DRAW:Triangle or Geometry Diagram 1]] (if Maths) or [[DRAW:{gen_subj} Diagram 1]] on its own line. Immediately BEFORE the second diagram question, output [[DRAW:Circle or Geometry Diagram 2]] (if Maths) or [[DRAW:{gen_subj} Diagram 2]] on its own line. Write clean math symbols like ∠A = 48°, x², ÷, × (NEVER use raw LaTeX backslashes like \\angle or \\circ)." if include_diagram else "DO NOT include any [[DRAW:...]] tags. Write clean math symbols like ∠A = 48°, x², ÷, × (NEVER use raw LaTeX backslashes)."
        
        
        exam_prompt = f"""
        You are a Chief National Examiner & Senior Academic Professor setting a zero-error examination for **{st.session_state.school_name}** ({country} — {edu_level}), prepared by **{st.session_state.full_name}**.
        Exam Title: **{custom_exam_name}** | Format/Board: **{exam_format_choice}**
        Subject / Course Unit: **{gen_subj}** ({paper_code}) | Duration: **{exam_duration}**
        ACADEMIC LEVEL CALIBRATION: {rigor_instruction}
        NATIONAL CURRICULUM STANDARD: {selected_blueprint}
        TOPICS COVERED BY TEACHER (Set ALL questions strictly from these topics):
        {gen_topic}

        STRICT QUALITY & ZERO-ERROR RULES:
        1. Think step-by-step: verify every formula, calculation, scientific fact, and grammar rule so there are ZERO errors.
        2. Do NOT print the top name/school header (the app renders the official exam header box automatically). Start directly from the first Section or Question 1!
        3. Include dotted answer lines (`................................................................................`) where candidates write answers, and show exact marks at the right margin like `(2 marks)` or `(5 marks)`.
        4. {diag_rule}
        5. Total Questions: {gen_q_count}. At the very bottom after `---`, provide a **100% VERIFIED OFFICIAL MARKING SCHEME** with step-by-step solutions and exact mark allocation.
        """
        with st.spinner(f"AI inafikiri kwa kina na kutunga mtihani sahihi wa {active_c_key} — {edu_level} ({gen_subj})..."):
            er = client.chat.completions.create(model="openai/gpt-oss-120b", messages=[{"role": "user", "content": exam_prompt}], temperature=0.2, max_tokens=2800)
            st.session_state.generated_exam_txt = er.choices[0].message.content
            st.session_state.last_scheme = er.choices[0].message.content
            st.session_state.has_diag = (include_diagram and not is_text_subject)
            st.session_state.active_board = exam_format_choice.split("(")[0].strip()
            st.session_state.saved_max_sc = max_sc
            st.session_state.auto_batch_mode = gen_auto_btn
            exam_df_save = pd.DataFrame([{"Subject": gen_subj, "Code": paper_code, "Country": active_c_key, "Level": edu_level, "Exam_Paper": st.session_state.generated_exam_txt}])
            save_exam_record(st.session_state.login_id, f"📝 [{active_c_key}] {gen_subj} ({paper_code}) - {custom_exam_name}", exam_df_save)
            st.success(f"✅ Mtihani wa {active_c_key} umetengenezwa na kuhifadhiwa kwenye 'Tab 4: Matokeo Yangu'!")

    if "generated_exam_txt" in st.session_state:
        c_name_val = "____________________________________"
        c_idx_val = "__________________"
        if "General" not in selected_stu_label:
            idx_s = stu_options.index(selected_stu_label) - 1
            s_rec = students_db[idx_s]
            c_name_val = s_rec[2]
            c_idx_val = s_rec[1]

        max_s_disp = st.session_state.get("saved_max_sc", "100")
        st.markdown(f"""
        <div style="background:#FFFFFF; color:#000000; padding:22px; border:2px solid #000000; border-radius:6px; font-family:'Times New Roman', Times, serif;">
            <p style="margin:0; font-size:14px;"><b>CANDIDATE NAME:</b> {c_name_val} &nbsp;&nbsp;&nbsp; <b>ADM / INDEX NO:</b> {c_idx_val} &nbsp;&nbsp;&nbsp; <b>CLASS:</b> {class_name}</p>
            <p style="margin:6px 0 12px 0; font-size:14px;"><b>DATE:</b> ______________ &nbsp;&nbsp; <b>SIGNATURE:</b> ______________ &nbsp;&nbsp; <b>TIME:</b> {exam_duration}</p>
            <h3 style="text-align:center; color:#000000 !important; text-shadow:none !important; margin:6px 0;">{st.session_state.school_name.upper()}</h3>
            <p style="text-align:center; margin:0; font-weight:bold;">{custom_exam_name.upper()} — {st.session_state.get('active_board', '')}</p>
            <p style="text-align:center; margin:4px 0 10px 0;"><b>UNIT / SUBJECT:</b> {paper_code} — {gen_subj.upper()} &nbsp;|&nbsp; <b>EXAMINER:</b> {st.session_state.full_name}</p>
            <table style="width:100%; border-collapse:collapse; color:#000000; font-size:13px;" border="1">
                <tr><th colspan="3" style="padding:5px; text-align:center;">FOR EXAMINERS USE ONLY</th></tr>
                <tr><th style="padding:5px;">QUESTIONS</th><th style="padding:5px;">MAX. SCORE</th><th style="padding:5px;">CANDIDATE'S SCORE</th></tr>
                <tr><td style="padding:6px; text-align:center;">1 – {gen_q_count}</td><td style="padding:6px; text-align:center;">{max_s_disp}</td><td style="padding:6px;"></td></tr>
            </table>
        </div>
        """, unsafe_allow_html=True)

        exam_body = st.session_state.generated_exam_txt
        tokens = re.split(r"(\[\[DRAW:.*?\]\])", exam_body)
        html_with_imgs = ""
        for tok in tokens:
            if tok.startswith("[[DRAW:") and tok.endswith("]]"):
                sub_top = tok[7:-2].strip()
                if st.session_state.get("has_diag"):
                    diag_img = draw_exam_diagram(gen_subj, sub_top)
                    st.image(diag_img, use_container_width=True)
                    buf_d = io.BytesIO()
                    diag_img.save(buf_d, format="PNG")
                    b64_d = base64.b64encode(buf_d.getvalue()).decode("utf-8")
                    html_with_imgs += f'<div style="text-align:center;margin:12px 0;"><img src="data:image/png;base64,{b64_d}" style="max-width:95%;border:1px solid #000;"/></div>'
            else:
                st.markdown(tok)
                html_with_imgs += tok.split("---")[0].replace("\n", "<br>")

        target_students = students_db if (st.session_state.get("auto_batch_mode") and students_db) else [(0, c_idx_val, c_name_val, class_name, "")]
        pages_html = ""
        for _, s_idx, s_nm, s_cls, _ in target_students:
            pages_html += f"""
            <div style="page-break-after: always; padding: 25px; font-family: 'Times New Roman', serif; color: #000;">
                <div style="border: 2px solid #000; padding: 15px; margin-bottom: 15px;">
                    <p><b>CANDIDATE NAME:</b> {s_nm} &nbsp;&nbsp; <b>ADM/INDEX NO:</b> {s_idx} &nbsp;&nbsp; <b>CLASS:</b> {s_cls}</p>
                    <p><b>DATE:</b> ____________ &nbsp;&nbsp; <b>SIGNATURE:</b> ____________ &nbsp;&nbsp; <b>TIME:</b> {exam_duration}</p>
                    <h2 style="text-align:center; margin:5px 0;">{st.session_state.school_name.upper()}</h2>
                    <p style="text-align:center; font-weight:bold;">{custom_exam_name.upper()} | {paper_code}: {gen_subj.upper()}</p>
                </div>
                <div>{html_with_imgs}</div>
            </div>
            """
        full_doc = f"<html><head><meta charset='utf-8'></head><body>{pages_html}</body></html>"
with tab2:
    st.subheader("📸 Auto-Mark Exams (Hadi Karatasi 50) & Anti-Cheating Integrity Check")
    sc1, sc2 = st.columns(2)
    with sc1:
        exam_subject = st.text_input("📘 Somo:", value="Biology", key="m_sub")
    with sc2:
        total_out_of = st.number_input("💯 Jumla ya Alama:", min_value=10, max_value=200, value=20)
    marking_scheme = st.text_area("📝 Marking Scheme:", value=st.session_state.get("last_scheme", "")[:1500], height=80)
    exam_photos = st.file_uploader("📷 Chagua Picha / Screenshots za Mitihani (Hadi 50):", type=["jpg", "jpeg", "png", "webp"], accept_multiple_files=True)

    if exam_photos and st.button(f"🤖 Sahihisha Karatasi {len(exam_photos)} & Kagua Wizi wa Mtihani", use_container_width=True):
        raw_results = []
        prog = st.progress(0)
        saved_roster = get_students(st.session_state.login_id)
        for i, photo in enumerate(exam_photos[:50]):
            graded = grade_single_paper(img_to_b64(photo), i + 1, exam_subject, total_out_of, marking_scheme, country, edu_level)
            pct = float(graded.get("percentage", 0))
            stu_nm = graded.get("student_name", f"Student {i+1}")
            matched_idx = next((s[1] for s in saved_roster if s[2].lower() in stu_nm.lower() or stu_nm.lower() in s[2].lower()), f"AUTO/{i+1:03d}")
            raw_results.append({
                "Index No": matched_idx,
                "Student Name": stu_nm,
                "Score": f"{graded.get('raw_score', 0)}/{total_out_of}",
                "Percentage (%)": round(pct, 1),
                "Grade": get_curriculum_grade(pct, country, edu_level),
                "_fp": graded.get("answers_fingerprint", ""),
                "_tb": graded.get("textbook_copy_flag", "Original"),
                "Anti-Cheating Status": "",
                "Weakness Detected": graded.get("weakness_detected", "None"),
                "AI Remark": graded.get("report_remark", "")
            })
            prog.progress((i + 1) / len(exam_photos))
        checked_results = detect_peer_copying(raw_results)
        clean_rows = [{k: v for k, v in r.items() if not k.startswith("_")} for r in checked_results]
        res_df = pd.DataFrame(clean_rows).sort_values(by="Percentage (%)", ascending=False).reset_index(drop=True)
        res_df.insert(0, "Rank", res_df.index + 1)
        st.session_state.photo_graded_df = res_df
        save_exam_record(st.session_state.login_id, f"📊 [RESULTS] {class_name} - {exam_subject}", res_df)
        st.success("✅ Zimesahihishwa, zikapangwa nafasi, na kuhifadhiwa!")

    if "photo_graded_df" in st.session_state:
        gdf = st.session_state.photo_graded_df
        st.dataframe(gdf, use_container_width=True)
        st.download_button("📥 Pakua Matokeo (.CSV)", data=gdf.to_csv(index=False).encode("utf-8"), file_name=f"{class_name}_{exam_subject}.csv", mime="text/csv", use_container_width=True)
with tab3:
    st.subheader("📊 Principal Executive Analytics, Report Card, Parent SMS & Career Guidance")
    sample_multi = [
        {"Index No": "20401105/001", "Student Name": "Amina Hassan", "Math": 91, "English": 85, "Kiswahili": 89, "Biology": 92, "ICT": 94},
        {"Index No": "20401105/002", "Student Name": "Levis Wafula", "Math": 84, "English": 78, "Kiswahili": 81, "Biology": 86, "ICT": 90},
        {"Index No": "20401105/003", "Student Name": "Brian Ochieng", "Math": 42, "English": 72, "Kiswahili": 68, "Biology": 48, "ICT": 55},
        {"Index No": "20401105/004", "Student Name": "Dennis Kiprop", "Math": 35, "English": 49, "Kiswahili": 52, "Biology": 39, "ICT": 44}
    ]
    edited_df = st.data_editor(st.session_state.get("photo_graded_df", pd.DataFrame(sample_multi)), num_rows="dynamic", use_container_width=True)

    num_cols = [c for c in edited_df.columns if c not in ["Rank", "Index No", "Student Name", "Score", "Grade", "Anti-Cheating Status", "Weakness Detected", "AI Remark"]]
    if num_cols:
        calc_df = edited_df.copy()
        for col in num_cols:
            calc_df[col] = pd.to_numeric(calc_df[col], errors="coerce").fillna(0)
        calc_df["Mean (%)"] = (calc_df[num_cols].sum(axis=1) / len(num_cols)).round(1)
        calc_df["Overall Grade"] = calc_df["Mean (%)"].apply(lambda x: get_curriculum_grade(x, country, edu_level))
        calc_df = calc_df.sort_values(by="Mean (%)", ascending=False).reset_index(drop=True)
        if "Rank" not in calc_df.columns:
            calc_df.insert(0, "Rank", calc_df.index + 1)

        m1, m2, m3 = st.columns(3)
        m1.metric("🏆 Top Student", f"{calc_df.iloc[0]['Student Name']} ({calc_df.iloc[0]['Mean (%)']}%)")
        m2.metric("📈 Class Mean Score", f"{calc_df['Mean (%)'].mean():.1f}%")
        subj_avgs = calc_df[num_cols].mean()
        m3.metric("⚠️ Weakest Subject", f"{subj_avgs.idxmin()} ({subj_avgs.min():.1f}%)")

        st.markdown("#### 📈 Principal's Subject Performance Chart")
        st.bar_chart(subj_avgs)

        st.markdown("---")
        st.markdown("#### 📄 Official Printable Report Card + Parent SMS + Career Advisor")
        sel_rep_stu = st.selectbox("👤 Chagua Mwanafunzi wa Kutengenezea Report Card & SMS ya Mzazi:", calc_df["Student Name"].tolist())
        if st.button(f"✨ Tengeneza Official Report Card, Parent SMS & Career Advice kwa {sel_rep_stu}", use_container_width=True):
            s_data = calc_df[calc_df["Student Name"] == sel_rep_stu].iloc[0].to_dict()
            rep_prompt = f"You are the Principal at {st.session_state.school_name} ({country} - {edu_level}, Class: {class_name}). Student Record: {s_data}. Class Size: {len(calc_df)}. Generate 3 clear sections: 1. OFFICIAL STUDENT REPORT CARD (Index No, Class Teacher Remark, Principal Remark, subjects to improve). 2. PARENT SMS / WHATSAPP ALERT (short 160-char SMS showing {sel_rep_stu}'s Index No, Mean Score, Grade, Rank). 3. NATIONAL UNIVERSITY & TVET CAREER GUIDANCE ({active_c_key}) recommending top 3 courses they qualify for."
            with st.spinner("AI inaandaa Report Card, SMS ya mzazi na ushauri wa kozi..."):
                rr = client.chat.completions.create(model="openai/gpt-oss-120b", messages=[{"role": "user", "content": rep_prompt}], temperature=0.3, max_tokens=1400)
                st.session_state.rep_card_out = rr.choices[0].message.content
                st.session_state.rep_stu_name = sel_rep_stu

        if "rep_card_out" in st.session_state:
            st.success(f"🪪 Official Report Card & Parent SMS — {st.session_state.get('rep_stu_name', '')}")
            st.markdown(st.session_state.rep_card_out)
            st.download_button("🖨️ Pakua Official Report Card & Parent SMS (.TXT)", data=st.session_state.rep_card_out.encode("utf-8"), file_name=f"{st.session_state.get('rep_stu_name', 'Student')}_ReportCard.txt", mime="text/plain", use_container_width=True)
with tab4:
    st.subheader(f"🗂️ Mitihani & Matokeo Yaliyohifadhiwa ({st.session_state.school_name})")
    my_exams = get_teacher_exams(st.session_state.login_id)
    if not my_exams:
        st.info("Bado hujahifadhi mitihani wala matokeo.")
    else:
        for ex_id, ex_title, ex_json in my_exams:
            with st.expander(f"📄 {ex_title} (#{ex_id})"):
                df_saved = pd.read_json(io.StringIO(ex_json))
                if "Exam_Paper" in df_saved.columns:
                    st.markdown(df_saved.iloc[0]["Exam_Paper"])
                else:
                    st.dataframe(df_saved, use_container_width=True)
                if st.button(f"🗑️ Futa '{ex_title}'", key=f"del_{ex_id}"):
                    delete_teacher_exam(ex_id, st.session_state.login_id)
                    st.rerun()
with tab5:
    st.subheader("👨‍🎓 Sajili Wanafunzi & Auto-Generate School Index Numbers")
    all_stus = get_students(st.session_state.login_id)
    next_seq = f"{len(all_stus) + 1:03d}"
    sc_code, sc_a, sc_b, sc_c = st.columns(4)
    with sc_code:
        school_code = st.text_input("🏛️ School Exam / KNEC Code:", value="20401105")
    with sc_a:
        s_adm = st.text_input("🆔 Auto Index / Reg No:", value=f"{school_code.strip()}/{next_seq}")
    with sc_b:
        s_name = st.text_input("👤 Jina la Mwanafunzi:", placeholder="Mfano: James Ochieng")
    with sc_c:
        s_lvl = st.text_input("🎓 Darasa / Ngazi:", value=class_name)
    s_pic = st.file_uploader("📸 Picha ya Mwanafunzi:", type=["jpg", "jpeg", "png"], key="stu_pic")

    if st.button("➕ Hifadhi Mwanafunzi & Index Number Yake", use_container_width=True):
        if s_adm and s_name:
            add_student_profile(st.session_state.login_id, s_adm, s_name, s_lvl, process_avatar(s_pic))
            st.success(f"✅ Mwanafunzi {s_name} amepewa Index Number: {s_adm}!")
            st.rerun()
        else:
            st.warning("⚠️ Weka Jina la Mwanafunzi.")

    if all_stus:
        st.write(f"Orodha ya Wanafunzi ({len(all_stus)}):")
        for sid, sadm, sname, slvl, sphoto in all_stus:
            st.write(f"**{sname}** | Index No: `{sadm}` | Ngazi: {slvl}")
with tab6:
    st.subheader(f"🎙️ AI Voice & Step-by-Step Assistant — Karibu {st.session_state.full_name}")
    if "voice_chat_history" not in st.session_state:
        st.session_state.voice_chat_history = []
    lang_map = {
        "🇰🇪🇹🇿 Kiswahili": ("sw", "sw-KE"),
        "🌍 English (Kenya / UK / USA / Nigeria / SA)": ("en", "en-GB"),
        "🇺🇬 Luganda (Uganda)": ("en", "en-UG"),
        "🇳🇬 Hausa (Nigeria)": ("ha", "ha-NG"),
        "🇳🇬 Yorùbá (Nigeria)": ("yo", "yo-NG"),
        "🇳🇬 Igbo (Nigeria)": ("ig", "ig-NG"),
        "🇿🇦 isiZulu (South Africa)": ("zu", "zu-ZA"),
        "🇿🇦 Afrikaans (South Africa)": ("af", "af-ZA"),
        "🇨🇦 Français (French)": ("fr", "fr-FR"),
        "🇨🇳 普通话 (Mandarin Chinese)": ("zh", "zh-CN"),
        "🇮🇳 हिन्दी (Hindi)": ("hi", "hi-IN"),
        "🇸🇦 العربية (Arabic)": ("ar", "ar-SA"),
        "🇪🇸 Español (Spanish)": ("es", "es-ES")
    }
    selected_lang_label = st.selectbox("🗣️ Chagua Lugha Yako:", list(lang_map.keys()))
    whisper_iso, tts_locale = lang_map[selected_lang_label]
    audio_clip = st.audio_input(f"🎤 Gusa hapa uzungumze kwa {selected_lang_label}:")
    typed_msg = st.chat_input(f"Au andika ujumbe wako hapa ({selected_lang_label})...")
    user_spoken_text = typed_msg.strip() if typed_msg else None

    if audio_clip is not None:
        audio_bytes = audio_clip.getvalue()
        if st.session_state.get("last_audio_len") != len(audio_bytes):
            st.session_state.last_audio_len = len(audio_bytes)
            try:
                trans = client.audio.transcriptions.create(
                    file=("teacher_voice.wav", audio_bytes),
                    model="whisper-large-v3-turbo",
                    language=whisper_iso,
                    response_format="json"
                )
                heard = trans.text.strip() if hasattr(trans, "text") else ""
                if len(heard) < 2:
                    st.warning("🔇 Sijasikia vizuri ulichosema. Tafadhali rudia.")
                else:
                    user_spoken_text = heard
            except Exception:
                st.warning("🔇 Sijasikia vizuri au sauti haikufika.")

    if user_spoken_text:
        st.session_state.voice_chat_history.append({"role": "user", "content": user_spoken_text})
        sys_voice_prompt = f"You are the personal AI Teaching Co-Pilot for {st.session_state.full_name} at {st.session_state.school_name} ({country} - {edu_level}, Class: {class_name}). PREFERRED LANGUAGE: {selected_lang_label}. Always respond fluently in {selected_lang_label}. Remember everything discussed earlier. If unclear, say 'Sijasikia vizuri, tafadhali rudia'. If unsure of a fact, say 'Sijui kwa uhakika kuhusu hilo' and never guess."
        msgs = [{"role": "system", "content": sys_voice_prompt}] + st.session_state.voice_chat_history[-10:]
        vr = client.chat.completions.create(model="openai/gpt-oss-120b", messages=msgs, temperature=0.2, max_tokens=1500)
        st.session_state.voice_chat_history.append({"role": "assistant", "content": vr.choices[0].message.content})

    for m in st.session_state.voice_chat_history:
        with st.chat_message(m["role"], avatar="👨‍🏫" if m["role"] == "user" else "🤖"):
            st.markdown(m["content"])
        
    

                 
