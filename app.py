import streamlit as st
from groq import Groq
import pandas as pd
from PIL import Image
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
    uploaded_file.seek(0)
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
        l_id = st.text_input("📧 Email au Namba ya Simu:", key="l_id")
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
        r_name = st.text_input("👨‍🏫 Jina Kamili:")
        r_school = st.text_input("🏫 Jina la Shule / Chuo:")
        r_dept = st.text_input("📘 Idara / Masomo:")
        r_id = st.text_input("📧 Email au Namba ya Simu:")
        r_pass = st.text_input("🔒 Weka Password:", type="password")
        r_pin = st.text_input("🛡️ Weka 4-Digit Recovery PIN:", max_chars=6)
        r_photo = st.file_uploader("📸 Optional: Picha Yako ya Wasifu:", type=["jpg", "jpeg", "png", "webp"])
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

def img_to_b64(uploaded_file):
    uploaded_file.seek(0)
    img = Image.open(uploaded_file).convert("RGB")
    img.thumbnail((1024, 1024))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=80)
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

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "📝 1. Exam & Practicals",
    "📸 2. Auto-Mark & Copy Check",
    "📊 3. Principal Analytics, Report Card & SMS",
    "🗂️ 4. Matokeo Yangu",
    "👨‍🎓 5. Student Profiles",
    "🎙️ 6. AI Voice Assistant"
])
with tab1:
    st.subheader("📝 Global & National Exam Generator (First-Principles AI • Zero Templates)")
    country_formats = {
        "Kenya": [
            "KNEC KCSE / College — PRACTICAL EXAM (Science Lab / ICT / Agriculture / Home Science • 40 Marks)",
            "KNEC TVET / Diploma / Certificate — Written Theory (Section A: 40 Marks, Section B: 60 Marks)",
            "CDACC / CBET Practical & Competency Assessment (Workshop / Lab Observation + Oral)",
            "KCSE High School — Paper 1 (80 Marks • Short Structured)",
            "KCSE High School — Paper 2 (80 Marks • Structured + Essays)",
            "KCSE English 101/3 & Kiswahili 102/3 (Composition / Insha & Set Books)",
            "CBC Primary / Junior School — KPSEA / KJSEA (Written + Practical Tasks)",
            "University Senate Exam (Theory & Practical Lab Paper • 100 Marks)"
        ],
        "Uganda": [
            "UNEB UCE / UACE — Paper 3 PRACTICAL EXAM (Biology, Chemistry, Physics, ICT, Agriculture • 40 Marks)",
            "UNEB UCE / UACE — Paper 1 & 2 Theory (80 Marks)",
            "UNEB PLE Primary Leaving Examination (100 Marks)",
            "UBTEB Uganda TVET / Technical Workshop Practical & Theory Exam (100 Marks)",
            "Uganda University Senate Examination (Makerere / Kyambogo Standard)"
        ],
        "Tanzania": [
            "NECTA CSEE / ACSEE — Paper 2/3 PRACTICAL EXAM (Science Lab / ICT / Agriculture • 50 Marks)",
            "NECTA CSEE / ACSEE — Sehemu A, B & C Theory (100 Marks)",
            "NECTA PSLE Primary Examination (50 Marks)",
            "VETA / NACTE Tanzania TVET Workshop Practical & Assessment (100 Marks)",
            "Tanzania University Examination (UDSM Standard • 100 Marks)"
        ],
        "Nigeria": [
            "WAEC / NECO WASSCE — Paper 3 PRACTICAL / Alternative to Practical (Science, ICT, Agric • 50 Marks)",
            "WAEC / NECO WASSCE — Paper 1 (Objective) & Paper 2 (Theory/Essay)",
            "BECE Junior Secondary Examination",
            "NBTE Nigerian Polytechnic / TVET Practical & Theory Exam (100 Marks)",
            "Nigerian University Examination (NUC Standard • 100 Marks)"
        ],
        "South Africa": [
            "DBE CAPS Practical Assessment Task (PAT / Science, CAT, IT, Engineering Lab Exam • 50 Marks)",
            "DBE National Senior Certificate (NSC / CAPS — Paper 1 & 2 • 150 Marks)",
            "DHET TVET College NATED (N1–N6) Practical & Theory Exam (100 Marks)",
            "South African University Examination (100 Marks)"
        ],
        "UK": [
            "UK GCSE / A-Level Required Practical & Lab Skills Paper (AQA / Edexcel • 60 Marks)",
            "UK GCSE / IGCSE Theory Paper (Foundation & Higher Tier • 80 Marks)",
            "UK BTEC / Pearson Vocational Practical & Technical Assessment",
            "UK University Honours Degree Examination (100 Marks)"
        ],
        "USA": [
            "USA AP / High School Lab Practical & Experimental Design Assessment (50 Points)",
            "USA Common Core / State Standardized Assessment (MCQs + Constructed Response)",
            "USA Community College / University Midterm & Final Exam (100 Points)"
        ],
        "China": [
            "China National Experimental / Lab Practical Examination (实验操作考试 • 50 Marks)",
            "China Gaokao / Zhongkao National Style Paper (100 Marks)",
            "China University / Polytechnic Examination (100 Marks)"
        ],
        "India": [
            "CBSE / ICSE Board Practical Examination (Lab Experiment, Spotting, Viva Voce • 30 Marks)",
            "CBSE / ICSE Board Theory Pattern (Section A MCQs, B Short, C Long, D Case-Study • 80 Marks)",
            "AICTE / Indian University Semester Examination (100 Marks)"
        ],
        "Canada": [
            "Canadian Provincial Science / Tech Lab Practical & Inquiry Assessment (50 Marks)",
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
        gen_subj = st.text_input("📘 Somo / Course Unit:", value="Biology", key="g_sub")
    with ex_c4:
        paper_code = st.text_input("🔢 Unit / Subject Code:", value="BIO-231/3")
    with ex_c5:
        exam_duration = st.text_input("⏱️ Muda (Duration):", value="2 HOURS")

    gen_topic = st.text_area("🎯 Mada Ulizofundisha (Topics Covered — Mtihani utatoka hapa):", value="Food Tests, Enzyme Action, and Osmosis in Plant Tissues", height=85)

    text_only_subjects = ["eng", "kisw", "composition", "insha", "fasihi", "lit", "hist", "cre", "ire", "law", "relig", "french", "german", "arabic"]
    is_text_subject = any(w in (gen_subj + " " + exam_format_choice).lower() for w in text_only_subjects)

    opt1, opt2 = st.columns(2)
    with opt1:
        gen_q_count = st.slider("🔢 Idadi ya Maswali / Practical Tasks:", 2, 25, 3 if "PRACTICAL" in exam_format_choice.upper() else 10)
    with opt2:
        include_diagram = st.checkbox("🖼️ Weka Michoro / Apparatus Diagrams Kwenye Maswali", value=(not is_text_subject))

    students_db = get_students(st.session_state.login_id)
    stu_options = ["General Class Paper (Mistari Tupu ya Kujaza)"] + [f"{s[2]} | Index/Adm: {s[1]}" for s in students_db]
    selected_stu_label = st.selectbox("👨‍🎓 Chagua Mwanafunzi (au General):", stu_options)

    b_col1, b_col2 = st.columns(2)
    gen_single_btn = b_col1.button("✨ Tengeneza Mtihani & Answer Script", use_container_width=True)
    gen_auto_btn = b_col2.button(f"⚡ AUTO-GENERATE DARASA ZIMA ({len(students_db)} Students)", use_container_width=True)

    if gen_single_btn or gen_auto_btn:
        is_practical = any(k in (exam_format_choice + " " + custom_exam_name).upper() for k in ["PRACTICAL", "PAT", "LAB", "WORKSHOP", "CDACC", "实验"])
        max_sc = "40" if ("40" in exam_format_choice) else ("50" if ("50" in exam_format_choice or is_practical) else ("30" if "30" in exam_format_choice else "100"))
        practical_rule = "THIS IS AN OFFICIAL PRACTICAL EXAMINATION: You MUST include (1) CONFIDENTIAL LIST OF APPARATUS, REAGENTS & MATERIALS REQUIRED, (2) Step-by-step experimental/practical procedures, (3) Blank Markdown Observation/Data Recording Tables for candidates to fill in during the practical, and (4) Analysis, calculations, and conclusion questions." if is_practical else "Provide structured questions with dotted answer lines (................................................................................) and right-margin marks."
        diag_rule = f"Where a visual diagram or apparatus setup genuinely tests the specific question you just wrote on ({gen_topic}), synthesize a clean inline SVG (width='620' height='260' viewBox='0 0 620 260') on a white canvas (<rect width='620' height='260' fill='#ffffff' stroke='#000000' stroke-width='2'/>) wrapped strictly between [[SVG_START]] and [[SVG_END]] immediately BEFORE its question." if include_diagram else "DO NOT include any [[SVG_START]] tags or diagrams."

        exam_prompt = f"You are a Senior National Examiner setting an original, zero-error examination for {st.session_state.school_name} ({country} - {edu_level}), prepared by {st.session_state.full_name}. Exam Title: {custom_exam_name} | Board/Format: {exam_format_choice} | Subject: {gen_subj} ({paper_code}) | Duration: {exam_duration}. Teacher's Covered Topics (Derive ALL questions strictly from these topics): {gen_topic}. RULES: 1. Think from first principles for 100% accuracy. 2. Output clean Unicode math symbols directly without raw LaTeX backslashes. 3. Do NOT print the top candidate/school header box; begin directly at Question 1. 4. {practical_rule} 5. {diag_rule} 6. Total Questions/Tasks: {gen_q_count}. 7. At the very end, output '===ANSWER_SCRIPT===' on its own line, followed by a complete, step-by-step **OFFICIAL ANSWER SCRIPT & MARKING SCHEME** (including expected practical results/table values and exact mark allocation)."
        with st.spinner(f"AI inatunga mtihani wa {active_c_key} — {gen_subj}..."):
            try:
                er = client.chat.completions.create(model="openai/gpt-oss-120b", messages=[{"role": "user", "content": exam_prompt}], temperature=0.2, max_tokens=3000)
                st.session_state.generated_exam_txt = er.choices[0].message.content
                st.session_state.last_scheme = er.choices[0].message.content
                st.session_state.active_board = exam_format_choice.split("(")[0].strip()
                st.session_state.saved_max_sc = max_sc
                st.session_state.auto_batch_mode = gen_auto_btn
                exam_df_save = pd.DataFrame([{"Subject": gen_subj, "Code": paper_code, "Country": active_c_key, "Level": edu_level, "Exam_Paper": st.session_state.generated_exam_txt}])
                save_exam_record(st.session_state.login_id, f"📝 [{active_c_key}] {gen_subj} ({paper_code}) - {custom_exam_name}", exam_df_save)
                st.success(f"✅ Mtihani wa {active_c_key} umetengenezwa na kuhifadhiwa kwenye 'Tab 4: Matokeo Yangu'!")
            except Exception as e:
                st.error(f"⚠️ Tatizo la mtandao/API: {e}")

    if "generated_exam_txt" in st.session_state:
        c_name_val = "____________________________________"
        c_idx_val = "__________________"
        if "General" not in selected_stu_label:
            idx_s = stu_options.index(selected_stu_label) - 1
            s_rec = students_db[idx_s]
            c_name_val = s_rec[2]
            c_idx_val = s_rec[1]

        st.markdown(f"""
        <div style="background:#FFFFFF; color:#000000; padding:22px; border:2px solid #000000; border-radius:6px; font-family:'Times New Roman', Times, serif;">
            <p style="margin:0; font-size:14px; color:#000000 !important; text-shadow:none !important;"><b>CANDIDATE NAME:</b> {c_name_val} &nbsp;&nbsp;&nbsp; <b>ADM / INDEX NO:</b> {c_idx_val} &nbsp;&nbsp;&nbsp; <b>CLASS:</b> {class_name}</p>
            <p style="margin:6px 0 12px 0; font-size:14px; color:#000000 !important; text-shadow:none !important;"><b>DATE:</b> ______________ &nbsp;&nbsp; <b>SIGNATURE:</b> ______________ &nbsp;&nbsp; <b>TIME:</b> {exam_duration}</p>
            <h3 style="text-align:center; color:#000000 !important; text-shadow:none !important; margin:6px 0;">{st.session_state.school_name.upper()}</h3>
            <p style="text-align:center; margin:0; font-weight:bold; color:#000000 !important; text-shadow:none !important;">{custom_exam_name.upper()} — {st.session_state.get('active_board', '')}</p>
            <p style="text-align:center; margin:4px 0 10px 0; color:#000000 !important; text-shadow:none !important;"><b>UNIT / SUBJECT:</b> {paper_code} — {gen_subj.upper()} &nbsp;|&nbsp; <b>EXAMINER:</b> {st.session_state.full_name}</p>
        </div>
        """, unsafe_allow_html=True)

        exam_body = st.session_state.generated_exam_txt
        clean_body = exam_body.replace(r"\angle", "∠").replace(r"\circ", "°").replace(r"\theta", "θ").replace(r"\text{", "").replace("}", "")
        if "===ANSWER_SCRIPT===" in clean_body:
            paper_only, answer_script_only = clean_body.split("===ANSWER_SCRIPT===", 1)
        elif "---" in clean_body:
            paper_only, answer_script_only = clean_body.split("---", 1)
        else:
            paper_only, answer_script_only = clean_body, "Marking scheme included in paper."

        svg_parts = re.split(r"(\[\[SVG_START\]\].*?\[\[SVG_END\]\])", paper_only, flags=re.DOTALL)
        html_with_imgs = ""
        for part in svg_parts:
            if part.startswith("[[SVG_START]]") and part.endswith("[[SVG_END]]"):
                svg_code = part.replace("[[SVG_START]]", "").replace("[[SVG_END]]", "").strip()
                st.markdown(f'<div style="background:#FFFFFF; padding:10px; border-radius:8px; text-align:center; margin:10px 0;">{svg_code}</div>', unsafe_allow_html=True)
                html_with_imgs += f'<div style="text-align:center; margin:12px 0;">{svg_code}</div>'
            else:
                st.markdown(part)
                html_with_imgs += part.replace("\n", "<br>")

        with st.expander("🔑 Angalia Official Answer Script & Marking Scheme (Siri ya Mwalimu)", expanded=False):
            st.markdown(answer_script_only)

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
        ans_html_body = answer_script_only.replace("\n", "<br>")
        ans_doc = f"<html><head><meta charset='utf-8'></head><body style='font-family: Times New Roman, serif; padding: 30px; color: #000;'><div style='border: 2px solid #000; padding: 15px; margin-bottom: 20px;'><h2 style='text-align:center; margin:0;'>{st.session_state.school_name.upper()}</h2><p style='text-align:center; font-weight:bold;'>OFFICIAL ANSWER SCRIPT & MARKING SCHEME — {paper_code}: {gen_subj.upper()}</p><p style='text-align:center;'>Examiner: {st.session_state.full_name} | {country} ({edu_level})</p></div><div>{ans_html_body}</div></body></html>"

        dl1, dl2 = st.columns(2)
        with dl1:
            st.download_button(f"🖨️ Pakua Karatasi ya Mtihani ({len(target_students)} Papers • .HTML)", data=full_doc.encode("utf-8"), file_name=f"Exam_{paper_code.replace('/','_')}_{gen_subj}.html", mime="text/html", use_container_width=True)
        with dl2:
            st.download_button("🔑 Pakua Official Answer Script (.HTML)", data=ans_doc.encode("utf-8"), file_name=f"AnswerScript_{paper_code.replace('/','_')}_{gen_subj}.html", mime="text/html", use_container_width=True)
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
        s_name = st.text_input("👤 Jina la Mwanafunzi:", placeholder="Jina kamili")
    with sc_c:
        s_lvl = st.text_input("🎓 Darasa / Ngazi:", value=class_name)
    s_pic = st.file_uploader("📸 Picha ya Mwanafunzi:", type=["jpg", "jpeg", "png", "webp"], key="stu_pic")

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
    

            
    
