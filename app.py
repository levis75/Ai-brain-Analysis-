import streamlit as st
from groq import Groq
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
import io, base64, json, sqlite3, hashlib, os

st.set_page_config(page_title="AI Brain Analytics — Complete School & Exam Suite", page_icon="🎓", layout="wide")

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
    background: rgba(15, 23, 42, 0.38);
    backdrop-filter: blur(3px);
    border-radius: 20px;
    padding: 1.8rem;
    margin-top: 1rem;
    border: 1px solid rgba(56, 189, 248, 0.55);
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.55);
}}
h1, h2, h3, label, p {{ color: #F8FAFC !important; text-shadow: 0 1px 4px rgba(0,0,0,0.85); }}
h1, h2 {{
    background: linear-gradient(90deg, #38BDF8, #818CF8, #FBBF24);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    text-shadow: none !important;
    font-weight: 800 !important;
}}
div.stButton > button {{
    background: linear-gradient(135deg, #0284C7 0%, #4F46E5 50%, #7C3AED 100%);
    color: #FFFFFF !important;
    border: 1px solid rgba(255, 255, 255, 0.25);
    border-radius: 14px;
    font-weight: 700;
}}
.teacher-card {{
    background: rgba(15, 23, 42, 0.75);
    border: 1px solid rgba(56, 189, 248, 0.45);
    border-left: 5px solid #F59E0B;
    border-radius: 16px;
    padding: 16px 20px;
    margin-bottom: 14px;
}}
</style>
""", unsafe_allow_html=True)
def make_school_banner():
    img = Image.new("RGB", (900, 200), (15, 23, 42))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 900, 150], fill=(20, 35, 65))
    d.rectangle([0, 150, 900, 200], fill=(30, 41, 59))
    d.rectangle([220, 14, 680, 135], fill=(15, 81, 50), outline=(245, 158, 11), width=6)
    d.text((260, 42), "AI BRAIN SCHOOL ANALYTICS & EXAM SUITE", fill=(255, 255, 255))
    d.text((255, 80), "EXAMS • AUTO-MARK • REPORT CARDS • PARENT SMS", fill=(167, 243, 208))
    d.ellipse([90, 50, 140, 100], fill=(146, 64, 14))
    d.rounded_rectangle([75, 104, 155, 194], radius=18, fill=(2, 132, 199))
    d.line([165, 124, 215, 76], fill=(146, 64, 14), width=10)
    for idx, col in enumerate([(245, 158, 11), (16, 185, 129), (236, 72, 153)]):
        x = 705 + idx * 60
        d.ellipse([x, 80, x + 36, 116], fill=(120, 53, 15))
        d.rounded_rectangle([x - 4, 120, x + 40, 194], radius=14, fill=col)
    return img

st.image(make_school_banner(), use_container_width=True)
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
    st.title("🔐 AI Brain Analytics — Educator & Principal Portal")
    st.caption("Ingia na Email au Namba Yako ya Simu • Kila Mwalimu Ana Akaunti Yake na Wanafunzi Wake")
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
        r_name = st.text_input("👨‍🏫 Jina Kamili (Hata kama linafanana na wengine):", placeholder="Mfano: Tr. Levis Wafula")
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

def get_exam_board_info(country_str, level_str):
    boards = {"Kenya": "KNEC (KCSE / KPSEA / KJSEA / TVET)", "Uganda": "UNEB (PLE / UCE / UACE)", "Tanzania": "NECTA (PSLE / CSEE / ACSEE)", "Nigeria": "WAEC / NECO", "South Africa": "DBE (NSC / CAPS)", "UK": "UK GCSE / A-LEVEL", "USA": "USA COMMON CORE / AP", "China": "CHINA GAOKAO STANDARD", "India": "CBSE / ICSE BOARD", "Canada": "CANADIAN PROVINCIAL BOARD"}
    b = next((v for k, v in boards.items() if k in country_str), "OFFICIAL EXAMINATION BOARD")
    return f"UNIVERSITY SENATE EXAM ({b})" if "University" in level_str else f"{b} — {level_str.upper()}"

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

def draw_exam_diagram(board_title, subject_txt, topic_txt):
    img = Image.new("RGB", (900, 440), (248, 250, 252))
    d = ImageDraw.Draw(img)
    try:
        font_lg = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
        font_md = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16)
    except Exception:
        font_lg = ImageFont.load_default()
        font_md = ImageFont.load_default()

    d.rectangle([12, 12, 888, 428], outline=(15, 23, 42), width=4)
    d.rectangle([12, 12, 888, 56], fill=(15, 23, 42))
    d.text((28, 22), f"{board_title[:42]} — {subject_txt.upper()}", fill=(255, 255, 255), font=font_md)

    subj_low = (subject_txt + " " + topic_txt).lower()
    if any(k in subj_low for k in ["ict", "comp", "hard", "soft", "net", "tech", "syst"]):
        d.rounded_rectangle([210, 85, 490, 265], radius=14, fill=(30, 41, 59), outline=(15, 23, 42), width=4)
        d.rectangle([228, 102, 472, 245], fill=(56, 189, 248))
        d.rectangle([325, 265, 375, 305], fill=(71, 85, 105))
        d.rounded_rectangle([280, 302, 420, 318], radius=6, fill=(30, 41, 59))
        d.rounded_rectangle([535, 85, 675, 335], radius=12, fill=(51, 65, 85), outline=(15, 23, 42), width=4)
        d.rectangle([555, 108, 655, 132], fill=(148, 163, 184))
        d.rectangle([555, 145, 655, 168], fill=(148, 163, 184))
        d.ellipse([592, 265, 618, 291], fill=(34, 197, 94), outline=(255, 255, 255), width=2)
        d.rounded_rectangle([210, 330, 490, 375], radius=8, fill=(100, 116, 139), outline=(15, 23, 42), width=3)
        for kx in range(225, 470, 26):
            d.rectangle([kx, 340, kx + 18, 350], fill=(226, 232, 240))
            d.rectangle([kx, 355, kx + 18, 365], fill=(226, 232, 240))
        d.line([(125, 165), (210, 165)], fill=(220, 38, 38), width=4)
        d.ellipse([78, 142, 124, 188], fill=(220, 38, 38))
        d.text((92, 152), "X", fill=(255, 255, 255), font=font_lg)
        d.line([(765, 195), (675, 195)], fill=(220, 38, 38), width=4)
        d.ellipse([766, 172, 812, 218], fill=(220, 38, 38))
        d.text((781, 182), "Y", fill=(255, 255, 255), font=font_lg)
        d.line([(125, 352), (210, 352)], fill=(220, 38, 38), width=4)
        d.ellipse([78, 329, 124, 375], fill=(220, 38, 38))
        d.text((93, 339), "Z", fill=(255, 255, 255), font=font_lg)
    elif any(k in subj_low for k in ["bio", "cell", "plant", "heart", "digest", "resp", "eye", "tooth"]):
        d.ellipse([260, 85, 620, 345], outline=(22, 101, 52), width=7, fill=(220, 252, 231))
        d.ellipse([282, 105, 598, 325], outline=(21, 128, 61), width=3)
        d.ellipse([400, 175, 485, 250], fill=(185, 28, 28), outline=(127, 29, 29), width=3)
        d.ellipse([320, 150, 380, 195], fill=(234, 179, 8), outline=(161, 98, 7), width=2)
        d.ellipse([505, 240, 560, 280], fill=(37, 99, 235), outline=(30, 64, 175), width=2)
        d.line([(155, 145), (305, 155)], fill=(220, 38, 38), width=4)
        d.ellipse([108, 122, 154, 168], fill=(220, 38, 38))
        d.text((123, 132), "X", fill=(255, 255, 255), font=font_lg)
        d.line([(725, 212), (485, 212)], fill=(220, 38, 38), width=4)
        d.ellipse([726, 189, 772, 235], fill=(220, 38, 38))
        d.text((741, 199), "Y", fill=(255, 255, 255), font=font_lg)
        d.line([(725, 285), (555, 265)], fill=(220, 38, 38), width=4)
        d.ellipse([726, 262, 772, 308], fill=(220, 38, 38))
        d.text((741, 272), "Z", fill=(255, 255, 255), font=font_lg)
    else:
        d.polygon([(450, 85), (270, 335), (630, 335)], outline=(30, 58, 138), fill=(219, 234, 254), width=5)
        d.line([(450, 85), (450, 335)], fill=(220, 38, 38), width=4)
        d.ellipse([160, 160, 206, 206], fill=(220, 38, 38))
        d.text((175, 170), "X", fill=(255, 255, 255), font=font_lg)
        d.line([(206, 183), (365, 195)], fill=(220, 38, 38), width=4)
        d.ellipse([690, 190, 736, 236], fill=(220, 38, 38))
        d.text((705, 200), "Y", fill=(255, 255, 255), font=font_lg)
        d.line([(690, 213), (450, 213)], fill=(220, 38, 38), width=4)
        d.ellipse([690, 290, 736, 336], fill=(220, 38, 38))
        d.text((705, 300), "Z", fill=(255, 255, 255), font=font_lg)
        d.line([(690, 313), (610, 313)], fill=(220, 38, 38), width=4)

    d.text((28, 395), "Study the labeled diagram above carefully and answer the sub-questions.", fill=(30, 41, 59), font=font_md)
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
    Read the student's name (if unreadable, use "Student {idx_num}"), mark every question, calculate raw score out of {max_marks} and percentage (0-100), extract written answers summary, check if copied word-for-word from textbook ("Textbook/AI Copy" or "Original"), identify weak topic, and write a 2-sentence remark.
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
    check_prompt = f"Compare these students' exam answers to detect copying from each other:\n{roster_txt}\nReturn ONLY valid JSON mapping Student Name to 'Clean (Original)' or '⚠️ COPIED WITH [Name]':\n{{\"Student A\": \"Clean (Original)\"}}"
    try:
        cr = client.chat.completions.create(model="openai/gpt-oss-120b", messages=[{"role": "user", "content": check_prompt}], temperature=0.1, max_tokens=800)
        flags = parse_json_clean(cr.choices[0].message.content)
        for r in results_list:
            r["Anti-Cheating Status"] = f"{flags.get(r['Student Name'], 'Clean (Original)')} | {r['_tb']}"
    except Exception:
        for r in results_list:
            r["Anti-Cheating Status"] = r["_tb"]
    return results_list

c1, c2, c3 = st.columns(3)
with c1:
    country = st.selectbox("🌍 Nchi:", ["🇰🇪 Kenya (CBC / KCSE / Uni)", "🇺🇬 Uganda (UNEB / Uni)", "🇹🇿 Tanzania (NECTA / Uni)", "🇳🇬 Nigeria (WAEC / Uni)", "🇿🇦 South Africa (CAPS)", "🇬🇧 UK (GCSE / Uni)", "🇺🇸 USA (GPA)", "🇨🇳 China (Gaokao)", "🇮🇳 India (CBSE)", "🇨🇦 Canada (Levels 1-4)"])
with c2:
    edu_level = st.selectbox("🎓 Ngazi ya Elimu:", ["1. Primary School", "2. Junior Secondary", "3. High School", "4. TVET / College", "5. University"])
with c3:
    class_name = st.text_input("🏫 Darasa / Kozi:", value="Form 4 / TVET Year 1")

tab1, tab2, tab3, tab4, tab5 = st.tabs(["📝 1. Exam & Practicals", "📸 2. Auto-Mark & Copy Check", "📊 3. Principal Analytics, Report Card & SMS", "🗂️ 4. Matokeo Yangu", "👨‍🎓 5. Student Profiles"])
def draw_exam_diagram(board_title, subject_txt, topic_txt):
    img = Image.new("RGB", (880, 360), (255, 255, 255))
    d = ImageDraw.Draw(img)
    try:
        font_lg = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
        font_md = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
    except Exception:
        font_lg = ImageFont.load_default()
        font_md = ImageFont.load_default()

    q_txt = (subject_txt + " " + topic_txt).lower()
    if any(k in q_txt for k in ["neur", "nerv", "coord", "sens", "brain"]):
        d.ellipse([140, 115, 230, 205], fill=(241, 245, 249), outline=(15, 23, 42), width=3)
        d.ellipse([172, 147, 198, 173], fill=(15, 23, 42))
        d.line([(230, 160), (640, 160)], fill=(15, 23, 42), width=4)
        for bx in range(255, 620, 95):
                    
            d.rounded_rectangle([bx, 144, bx + 75, 176], radius=12, fill=(226, 232, 240), outline=(15, 23, 42), width=3)
        d.line([(640, 160), (710, 115)], fill=(15, 23, 42), width=3)
        d.line([(640, 160), (710, 205)], fill=(15, 23, 42), width=3)
        d.text((718, 150), "Effector dendrites", fill=(15, 23, 42), font=font_md)
        pts = [("A", (445, 255), (445, 160)), ("B", (385, 70), (395, 144))]
    elif any(k in q_txt for k in ["bone", "skel", "vert", "locom", "support"]):
        d.rectangle([185, 70, 215, 230], fill=(254, 243, 199), outline=(120, 53, 15), width=3)
        d.ellipse([155, 220, 245, 275], fill=(253, 230, 138), outline=(120, 53, 15), width=3)
        d.text((145, 290), "Anterior view of bone A", fill=(15, 23, 42), font=font_md)
        d.polygon([(380, 140), (490, 115), (510, 185), (395, 205)], fill=(254, 243, 199), outline=(120, 53, 15), width=3)
        d.text((375, 290), "Dorsal lateral view of Bone B", fill=(15, 23, 42), font=font_md)
        d.rectangle([665, 85, 705, 265], fill=(254, 243, 199), outline=(120, 53, 15), width=3)
        d.ellipse([645, 65, 725, 105], fill=(253, 230, 138), outline=(120, 53, 15), width=3)
        d.text((625, 290), "Anterior view of bone C", fill=(15, 23, 42), font=font_md)
        pts = []
    elif any(k in q_txt for k in ["ict", "comp", "hard", "net", "tech"]):
        d.rounded_rectangle([190, 65, 460, 235], radius=12, fill=(30, 41, 59), outline=(15, 23, 42), width=4)
        d.rectangle([208, 82, 442, 215], fill=(56, 189, 248))
        d.rounded_rectangle([510, 65, 645, 285], radius=10, fill=(51, 65, 85), outline=(15, 23, 42), width=4)
        d.rounded_rectangle([190, 265, 460, 305], radius=8, fill=(100, 116, 139), outline=(15, 23, 42), width=3)
        pts = [("A", (110, 145), (190, 145)), ("B", (730, 175), (645, 175)), ("C", (110, 285), (190, 285))]
    else:
        d.rectangle([380, 110, 500, 265], fill=(224, 242, 254), outline=(15, 23, 42), width=4)
        d.rectangle([395, 85, 485, 110], fill=(148, 163, 184), outline=(15, 23, 42), width=3)
        d.line([(420, 45), (420, 175)], fill=(15, 23, 42), width=4)
        d.line([(460, 45), (460, 135)], fill=(15, 23, 42), width=4)
        pts = [("A", (280, 75), (420, 75)), ("B", (600, 190), (500, 190))]

    for lbl, (lx, ly), (tx, ty) in pts:
        d.line([(lx, ly), (tx, ty)], fill=(15, 23, 42), width=3)
        d.text((lx - 14, ly - 12), lbl, fill=(15, 23, 42), font=font_lg)
    return img
with tab1:
    st.subheader("📝 Global & National Exam Generator (KNEC TVET, KCSE, CBC, UNEB, NECTA, WAEC...)")
    
    ex_c1, ex_c2 = st.columns(2)
    with ex_c1:
        custom_exam_name = st.text_input("🏆 Jina la Mtihani:", value="END OF TERM / MODULE EXAMINATION")
    with ex_c2:
        exam_format_choice = st.selectbox("🏛️ Chagua Mfumo / Baraza la Mtihani:", [
            f"AUTO-CURRICULUM ({country} — Fuata Mtaala & Mpangilio Halisi wa Nchi Hii)",
            "KNEC TVET / Diploma / Certificate (Section A: 40 Marks, Section B: 60 Marks)",
            "CDACC / CBET Competency Assessment (Written + Practical Performance Tasks)",
            "KCSE High School — Paper 1 (80 Marks • Short Structured Questions)",
            "KCSE High School — Paper 2 (80 Marks • Section A Structured + Section B Essays/Data)",
            "KCSE / College — Paper 3 PRACTICAL EXAM (Lab/Workshop Apparatus & Observation Table • 40 Marks)",
            "KCSE English 101/3 (Imaginative Composition & Set Books: The Samaritan, Silent Song, Parliament of Owls)",
            "KCSE Kiswahili 102/3 Fasihi (Ushairi, Nguu za Jadi, Bembea ya Maisha, Mapambazuko ya Machweo)",
            "CBC Primary / Junior School — KPSEA / KJSEA (Competency-Based Tasks & Scenarios)",
            "University Senate Examination (Question 1 Compulsory 30 Marks + Section B Choose 2 of 3)"
        ])

    ex_c3, ex_c4, ex_c5 = st.columns(3)
    with ex_c3:
        gen_subj = st.text_input("📘 Somo / Course Unit:", value="ICT / Computer Applications", key="g_sub")
    with ex_c4:
        paper_code = st.text_input("🔢 Unit / Subject Code:", value="ICT-101")
    with ex_c5:
        exam_duration = st.text_input("⏱️ Muda (Duration):", value="2 HOURS")

    gen_topic = st.text_area("🎯 Mada Ulizofundisha (Topics Covered — Mtihani utatoka hapa):", value="1. Computer Hardware & Software\n2. Operating Systems\n3. Word Processing & Spreadsheets", height=85)

    opt1, opt2, opt3 = st.columns(3)
    with opt1:
        gen_q_count = st.slider("🔢 Idadi ya Maswali:", 4, 25, 10)
    with opt2:
        include_diagram = st.checkbox("🖼️ Weka Mchoro / Setup Kwenye Mtihani", value=True)
    with opt3:
        diag_q_num = st.number_input("📍 Mchoro Ukae Swali Namba:", min_value=1, max_value=25, value=3)

    students_db = get_students(st.session_state.login_id)
    stu_options = ["General Class Paper (Mistari Tupu ya Kujaza)"] + [f"{s[2]} | Index/Adm: {s[1]}" for s in students_db]
    selected_stu_label = st.selectbox("👨‍🎓 Chagua Mwanafunzi (au General):", stu_options)

    b_col1, b_col2 = st.columns(2)
    gen_single_btn = b_col1.button("✨ Tengeneza Mtihani Kulingana na Mada Zangu", use_container_width=True)
    gen_auto_btn = b_col2.button(f"⚡ AUTO-GENERATE DARASA ZIMA ({len(students_db)} Students)", use_container_width=True)

    if gen_single_btn or gen_auto_btn:
        target_q = min(int(diag_q_num), int(gen_q_count))
        max_sc = "100" if ("TVET" in exam_format_choice or "University" in exam_format_choice or "CDACC" in exam_format_choice) else ("40" if "PRACTICAL" in exam_format_choice else "80")

        country_blueprints = {
            "Kenya": "Follow official KNEC / KICD (CBC, KCSE, or TVET) exam structure, Kenyan context/examples, and KNEC marking rubrics.",
            "Uganda": "Follow official UNEB (PLE, UCE, or UACE) exam format with Section A (Short/Objective) and Section B (Structured/Analytical) and Ugandan context.",
            "Tanzania": "Follow official NECTA (PSLE, CSEE, or ACSEE) exam structure divided into Sehemu A, Sehemu B, and Sehemu C (in Kiswahili if Kiswahili/Civics/History, or English for Science/Math).",
            "Nigeria": "Follow official WAEC / NECO (WASSCE) exam structure with Paper 1 (Objective A-D) and Paper 2 (Theory/Essay) using Nigerian/West African context.",
            "South Africa": "Follow official DBE (CAPS / NSC) exam paper format with Question 1 Multiple Choice followed by structured data-response questions.",
            "UK": "Follow official UK GCSE / A-Level (AQA/Edexcel) structure with command words (State, Describe, Explain, Evaluate [6 marks]) and level-based mark schemes.",
            "USA": "Follow official USA Common Core / AP exam format with Part I Multiple Choice and Part II Free-Response Questions (FRQ).",
            "China": "Follow official China National Curriculum / Gaokao style with Section I Multiple Choice (选择题) and Section II Analytical Problem Solving (解答题).",
            "India": "Follow official CBSE / ICSE board pattern: Section A (MCQs & Assertion-Reasoning), Section B (Short Answer), Section C (Long Answer), Section D (Case-Study based).",
            "Canada": "Follow official Canadian Provincial Curriculum assessment structure covering Knowledge/Understanding, Thinking, Communication, and Application."
        }
        c_key = next((k for k in country_blueprints if k in country), "Kenya")
        selected_blueprint = country_blueprints[c_key]

        diag_rule = f"Write Questions 1 through {target_q - 1} first. Immediately BEFORE Question {target_q}, put `[[DIAGRAM_HERE]]` on its own line, then write Question {target_q} asking students to identify labeled parts (A, B, C), state their functions/uses, and explain practical applications based on the topics covered." if include_diagram else ""

        exam_prompt = f"""
        You are a Senior National Examiner setting an official examination for **{st.session_state.school_name}** ({country} — {edu_level}), prepared by **{st.session_state.full_name}**.
        Exam Title: **{custom_exam_name}** | Format/Board: **{exam_format_choice}**
        Subject / Course Unit: **{gen_subj}** ({paper_code}) | Duration: **{exam_duration}**
        NATIONAL CURRICULUM STANDARD: {selected_blueprint}
        TOPICS COVERED BY TEACHER (Set ALL questions strictly from these topics):
        {gen_topic}

        STRICT FORMATTING RULES:
        1. Do NOT print the top name/school header (the app renders the official exam header box automatically). Start directly from the first Section or Question 1!
        2. Strictly follow the selected format **{exam_format_choice}** and the **{c_key}** curriculum standard above.
        3. Include dotted answer lines (`................................................................................`) where candidates write answers, and show exact marks at the right margin like `(2 marks)` or `(4 marks)`.
        4. {diag_rule}
        5. Total Questions: {gen_q_count}. At the very bottom after `---`, provide a detailed **OFFICIAL MARKING SCHEME** with clear point-by-point mark allocation.
        """
        with st.spinner(f"AI inatunga mtihani wa {gen_subj} ({c_key} Standard)..."):
            er = client.chat.completions.create(model="openai/gpt-oss-120b", messages=[{"role": "user", "content": exam_prompt}], temperature=0.4, max_tokens=2600)
            st.session_state.generated_exam_txt = er.choices[0].message.content
            st.session_state.last_scheme = er.choices[0].message.content
            st.session_state.has_diag = include_diagram
            st.session_state.active_board = exam_format_choice.split("(")[0].strip()
            st.session_state.diag_q_saved = target_q
            st.session_state.saved_max_sc = max_sc
            st.session_state.auto_batch_mode = gen_auto_btn
            if gen_auto_btn:
                st.success(f"⚡ AUTOMATION KAMILI! Karatasi {max(1, len(students_db))} za wanafunzi wote zimezalishwa!")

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
        q_num_disp = st.session_state.get("diag_q_saved", 3)
        if st.session_state.get("has_diag") and "[[DIAGRAM_HERE]]" in exam_body:
            part_before, part_after = exam_body.split("[[DIAGRAM_HERE]]", 1)
            st.markdown(part_before)
            st.image(draw_exam_diagram(st.session_state.get("active_board", ""), gen_subj, gen_topic), caption=f"Fig. 1 (Question {q_num_disp}): Study the diagram above carefully.", use_container_width=True)
            
            st.markdown(part_after)
        else:
            if st.session_state.get("has_diag"):
                st.image(draw_exam_diagram(st.session_state.get("active_board", exam_board), gen_subj, gen_topic), caption=f"Fig. 1 (Question {q_num_disp}): Study the diagram above carefully.", use_container_width=True)
            st.markdown(exam_body.replace("[[DIAGRAM_HERE]]", ""))

        clean_html_body = exam_body.replace("[[DIAGRAM_HERE]]", f"[SEE FIG. 1 DIAGRAM FOR QUESTION {q_num_disp}]").replace("\n", "<br>")
        printable_html = f"<html><head><meta charset='utf-8'><style>body{{font-family:Arial,sans-serif;padding:30px;color:#111827;line-height:1.6;}}.header{{background:{c_hex};color:white;padding:20px;border-radius:10px;text-align:center;border-bottom:5px solid #F59E0B;}}.meta{{border:1px solid #CBD5E1;padding:12px;margin:15px 0;background:#F8FAFC;font-weight:bold;}}</style></head><body><div class='header'><h1>{st.session_state.school_name.upper()}</h1><h2>{c_title.upper()}</h2><p>{gen_subj.upper()} — {p_t}</p></div><div class='meta'>Candidate Name: ____________________________ &nbsp;&nbsp; Adm/Index No: ______________ &nbsp;&nbsp; Date: ____________</div><div>{clean_html_body}</div></body></html>"
        dl1, dl2 = st.columns(2)
        dl1.download_button("🖨️ Pakua Karatasi Yenye Rangi Tayari Ku-Print (.HTML)", data=printable_html.encode("utf-8"), file_name=f"{gen_subj}_ColoredExam.html", mime="text/html", use_container_width=True)
        dl2.download_button("📄 Pakua Nakala ya Maandishi (.TXT)", data=exam_body.replace("[[DIAGRAM_HERE]]", f"[FIG. 1 DIAGRAM Q{q_num_disp}]").encode("utf-8"), file_name=f"{gen_subj}_Exam.txt", mime="text/plain", use_container_width=True)
        

        if "General" not in selected_stu_label:
            idx_s = stu_options.index(selected_stu_label) - 1
            s_rec = students_db[idx_s]
            h1, h2 = st.columns([1, 4])
            with h1:
                if s_rec[4]:
                    st.image(base64.b64decode(s_rec[4]), width=95)
            with h2:
                st.info(f"🪪 **CANDIDATE:** {s_rec[2]} | **ADM/REG NO:** {s_rec[1]} | **CLASS:** {s_rec[3]}")

        exam_body = st.session_state.generated_exam_txt
        q_num_disp = st.session_state.get("diag_q_saved", 2)
with tab2:
    st.subheader("📸 Sahihisha Picha (Hadi 50) + Gundua Waliocopy (Levis vs James) au Kitabuni")
    sc1, sc2 = st.columns(2)
    with sc1:
        exam_subject = st.text_input("📘 Somo:", value="Biology / ICT", key="m_sub")
    with sc2:
        total_out_of = st.number_input("💯 Jumla ya Alama:", min_value=10, max_value=200, value=50)
    marking_scheme = st.text_area("📝 Marking Scheme:", value=st.session_state.get("last_scheme", "")[:1500], height=80)
    exam_photos = st.file_uploader("📷 Chagua Picha za Mitihani (Hadi 50):", type=["jpg", "jpeg", "png"], accept_multiple_files=True)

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
        save_exam_record(st.session_state.login_id, f"[{country.split()[0]}] {class_name} - {exam_subject}", res_df)
        st.success("✅ Zimesahihishwa na kukaguliwa wizi wa mtihani!")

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
        st.markdown("#### 📄 Official Printable Report Card + Parent SMS + CBC/KUCCPS Career Advisor")
        sel_rep_stu = st.selectbox("👤 Chagua Mwanafunzi wa Kutengenezea Report Card & SMS ya Mzazi:", calc_df["Student Name"].tolist())
        if st.button(f"✨ Tengeneza Official Report Card, Parent SMS & Career Advice kwa {sel_rep_stu}", use_container_width=True):
            s_data = calc_df[calc_df["Student Name"] == sel_rep_stu].iloc[0].to_dict()
            rep_prompt = f"""
            You are the Principal & Academic Director at {st.session_state.school_name} ({country} — {edu_level}, Class: {class_name}).
            Student Record: {s_data}. Class Size: {len(calc_df)}.
            Generate 3 clear sections:
            1. **OFFICIAL STUDENT REPORT CARD:** Include Index No, Class Teacher's Remark, Principal's Remark, and subjects to improve.
            2. **PARENT SMS / WHATSAPP ALERT (Zeraki SMS Style):** A short, polite 160-character SMS to the parent showing {sel_rep_stu}'s Index No, Mean Score, Grade, Rank, and a brief note.
            3. **CBC PATHWAY / KUCCPS UNIVERSITY & TVET CAREER GUIDANCE:** Recommend the top 3 career paths/degree/diploma courses they qualify for!
            """
            with st.spinner("AI inaandaa Report Card, SMS ya mzazi na ushauri wa kozi..."):
                rr = client.chat.completions.create(model="openai/gpt-oss-120b", messages=[{"role": "user", "content": rep_prompt}], temperature=0.5, max_tokens=1400)
                st.session_state.rep_card_out = rr.choices[0].message.content
                st.session_state.rep_stu_name = sel_rep_stu

        if "rep_card_out" in st.session_state:
            st.success(f"🪪 Official Report Card & Parent SMS — {st.session_state.get('rep_stu_name', '')}")
            st.markdown(st.session_state.rep_card_out)
            st.download_button("🖨️ Pakua Official Report Card & Parent SMS (.TXT)", data=st.session_state.rep_card_out.encode("utf-8"), file_name=f"{st.session_state.get('rep_stu_name', 'Student')}_ReportCard.txt", mime="text/plain", use_container_width=True)

    st.markdown("---")
    if st.button("🧠 Tambua Udhaifu wa Darasa Zima & Tengeneza Kazi ya Ziada (Remedial Homework)", use_container_width=True):
        diag_prompt = f"As an educational coach for {st.session_state.full_name} at {st.session_state.school_name} ({country}, {edu_level}), analyze these scores:\n{edited_df.to_string(index=False)}\nGive: 1. Weakness Diagnosis 2. Teacher Advice 3. 6-question Remedial Homework with answers."
        with st.spinner("AI inachambua..."):
            dr = client.chat.completions.create(model="openai/gpt-oss-120b", messages=[{"role": "user", "content": diag_prompt}], temperature=0.6, max_tokens=1600)
            st.session_state.remedial_output = dr.choices[0].message.content
    if "remedial_output" in st.session_state:
        st.markdown(st.session_state.remedial_output)

with tab4:
    st.subheader(f"🗂️ Matokeo Yaliyohifadhiwa ({st.session_state.school_name})")
    my_exams = get_teacher_exams(st.session_state.login_id)
    if not my_exams:
        st.info("Bado hujahifadhi matokeo.")
    else:
        for ex_id, ex_title, ex_json in my_exams:
            with st.expander(f"📄 {ex_title} (#{ex_id})"):
                st.dataframe(pd.read_json(io.StringIO(ex_json)), use_container_width=True)
                if st.button(f"🗑️ Futa '{ex_title}'", key=f"del_{ex_id}"):
                    delete_teacher_exam(ex_id, st.session_state.login_id)
                    st.rerun()

with tab5:
    st.subheader("👨‍🎓 Sajili Wanafunzi & Auto-Generate School Index Numbers")
    st.caption("Weka Msimbo wa Shule (mfano KNEC Code '20401105' au 'KTTI/2026') na mfumo utampa kila mwanafunzi Index Number yake kiotomatiki.")
    all_stus = get_students(st.session_state.login_id)
    next_seq = f"{len(all_stus) + 1:03d}"

    sc_code, sc_a, sc_b, sc_c = st.columns([2, 2, 2, 2])
    with sc_code:
        school_code = st.text_input("🏛️ School Exam / KNEC Code:", value="20401105")
    with sc_a:
        auto_index = f"{school_code.strip()}/{next_seq}"
        s_adm = st.text_input("🆔 Auto Index / Reg No:", value=auto_index)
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

    st.markdown("---")
    if all_stus:
        st.write(f"Orodha ya Wanafunzi ({len(all_stus)}):")
        for sid, sadm, sname, slvl, sphoto in all_stus:
            st.write(f"**{sname}** | Index No: `{sadm}` | Ngazi: {slvl}")

    st.markdown("---")
    st.subheader("👨‍🏫 Badilisha Picha Yako ya Mwalimu")
    new_av = st.file_uploader("📸 Picha Mpya ya Mwalimu:", type=["jpg", "jpeg", "png"], key="upd_av2")
    if new_av and st.button("💾 Sasisha Picha Yangu"):
        b64_n = process_avatar(new_av)
        update_teacher_avatar(st.session_state.login_id, b64_n)
        st.session_state.avatar_b64 = b64_n
        st.rerun()

        
                                                                        
