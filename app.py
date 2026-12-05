import streamlit as st
from groq import Groq
import pandas as pd
from PIL import Image, ImageDraw
import io, base64, json, sqlite3, hashlib

st.set_page_config(page_title="AI Brain Analytics — Anti-Cheating & Student Profiles", page_icon="🛡️", layout="wide")

st.markdown("""
<style>
.stApp { background: linear-gradient(135deg, #070B14 0%, #0F172A 55%, #1E1B4B 100%); color: #FFFFFF; }
h1, h2, h3, label, p { color: #FFFFFF !important; }
h1, h2 { color: #38BDF8 !important; }
div.stButton > button { background: linear-gradient(90deg, #0284C7, #4F46E5); color: white; border: none; border-radius: 12px; font-weight: bold; }
.teacher-card { background: rgba(30, 41, 59, 0.85); border: 1px solid #38BDF8; border-radius: 14px; padding: 14px 18px; margin-bottom: 12px; }
</style>
""", unsafe_allow_html=True)

def make_school_banner():
    img = Image.new("RGB", (900, 210), (15, 23, 42))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 900, 155], fill=(20, 35, 65))
    d.rectangle([0, 155, 900, 210], fill=(30, 41, 59))
    d.rectangle([230, 14, 670, 140], fill=(15, 81, 50), outline=(245, 158, 11), width=6)
    d.text((275, 44), "AI BRAIN EXAM & ANTI-CHEATING SUITE", fill=(255, 255, 255))
    d.text((265, 84), "PROFILES • AUTO-MARK • COPY DETECTOR • REMEDIAL", fill=(167, 243, 208))
    d.ellipse([95, 52, 145, 102], fill=(146, 64, 14))
    d.rounded_rectangle([80, 106, 160, 202], radius=18, fill=(2, 132, 199))
    d.line([170, 126, 225, 78], fill=(146, 64, 14), width=10)
    for idx, col in enumerate([(245, 158, 11), (16, 185, 129), (236, 72, 153)]):
        x = 700 + idx * 60
        d.ellipse([x, 82, x + 36, 118], fill=(120, 53, 15))
        d.rounded_rectangle([x - 4, 122, x + 40, 202], radius=14, fill=col)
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
    conn = sqlite3.connect("school_analytics_v5.db")
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS teachers (login_id TEXT PRIMARY KEY, full_name TEXT, school_name TEXT, department TEXT, password_hash TEXT, pin_hash TEXT, avatar_b64 TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS students (id INTEGER PRIMARY KEY AUTOINCREMENT, teacher_id TEXT, adm_no TEXT, student_name TEXT, student_level TEXT, photo_b64 TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS saved_exams (id INTEGER PRIMARY KEY AUTOINCREMENT, login_id TEXT, exam_title TEXT, results_json TEXT)")
    conn.commit()
    conn.close()

def hash_val(val):
    return hashlib.sha256(val.strip().encode("utf-8")).hexdigest()

def register_teacher(lid, fname, sname, dept, pw, pin, av_b64):
    conn = sqlite3.connect("school_analytics_v5.db")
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
    conn = sqlite3.connect("school_analytics_v5.db")
    c = conn.cursor()
    c.execute("SELECT full_name, school_name, department, avatar_b64 FROM teachers WHERE login_id=? AND password_hash=?", (lid.lower().strip(), hash_val(pw)))
    row = c.fetchone()
    conn.close()
    return row

def update_teacher_avatar(lid, av_b64):
    conn = sqlite3.connect("school_analytics_v5.db")
    c = conn.cursor()
    c.execute("UPDATE teachers SET avatar_b64=? WHERE login_id=?", (av_b64, lid))
    conn.commit()
    conn.close()

def reset_teacher_password(lid, pin, new_pw):
    conn = sqlite3.connect("school_analytics_v5.db")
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
    conn = sqlite3.connect("school_analytics_v5.db")
    c = conn.cursor()
    c.execute("INSERT INTO students (teacher_id, adm_no, student_name, student_level, photo_b64) VALUES (?, ?, ?, ?, ?)", (tid, adm.strip(), sname.strip(), slevel.strip(), sb64))
    conn.commit()
    conn.close()

def get_students(tid):
    conn = sqlite3.connect("school_analytics_v5.db")
    c = conn.cursor()
    c.execute("SELECT id, adm_no, student_name, student_level, photo_b64 FROM students WHERE teacher_id=? ORDER BY student_name ASC", (tid,))
    rows = c.fetchall()
    conn.close()
    return rows

def save_exam_record(lid, title, df):
    conn = sqlite3.connect("school_analytics_v5.db")
    c = conn.cursor()
    c.execute("INSERT INTO saved_exams (login_id, exam_title, results_json) VALUES (?, ?, ?)", (lid, title, df.to_json(orient="records")))
    conn.commit()
    conn.close()

def get_teacher_exams(lid):
    conn = sqlite3.connect("school_analytics_v5.db")
    c = conn.cursor()
    c.execute("SELECT id, exam_title, results_json FROM saved_exams WHERE login_id=? ORDER BY id DESC", (lid,))
    rows = c.fetchall()
    conn.close()
    return rows

def delete_teacher_exam(exam_id, lid):
    conn = sqlite3.connect("school_analytics_v5.db")
    c = conn.cursor()
    c.execute("DELETE FROM saved_exams WHERE id=? AND login_id=?", (exam_id, lid))
    conn.commit()
    conn.close()

init_db()

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if not st.session_state.logged_in:
    st.title("🔐 AI Brain Analytics — Educator & Anti-Cheating Portal")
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
        r_school = st.text_input("🏫 Jina la Shule / Chuo:", placeholder="Mfano: Kisumu Boys High School")
        r_dept = st.text_input("📘 Idara / Masomo:", placeholder="Mfano: Mathematics & ICT")
        r_id = st.text_input("📧 Email au Namba ya Simu:", placeholder="Mfano: levis.kisumu@gmail.com")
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
p_col1, p_col2, p_col3 = st.columns([1, 4, 1])
with p_col1:
    if st.session_state.get("avatar_b64"):
        st.image(base64.b64decode(st.session_state.avatar_b64), width=80)
    else:
        st.markdown("### 👨‍🏫")
with p_col2:
    st.markdown(f"""
    <div class="teacher-card">
        <h3 style="margin:0;">🏫 {st.session_state.school_name}</h3>
        <p style="margin:4px 0 0 0; color:#93C5FD !important;">👤 <b>{st.session_state.full_name}</b> • 📘 {st.session_state.department} • 🛡️ Anti-Cheating Active</p>
    </div>
    """, unsafe_allow_html=True)
with p_col3:
    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.logged_in = False
        st.rerun()

def get_curriculum_grade(score, country, level):
    if "University" in level or "TVET" in level:
        if score >= 70: return "A (First Class)"
        elif score >= 60: return "B (Second Upper)"
        elif score >= 50: return "C (Second Lower)"
        elif score >= 40: return "D (Pass)"
        else: return "E/F (Fail)"
    if "Kenya" in country:
        if "Primary" in level or "Junior" in level:
            if score >= 80: return "EE (Exceeding)"
            elif score >= 60: return "ME (Meeting)"
            elif score >= 40: return "AE (Approaching)"
            else: return "BE (Below)"
        else:
            if score >= 80: return "A"
            elif score >= 75: return "A-"
            elif score >= 70: return "B+"
            elif score >= 65: return "B"
            elif score >= 60: return "B-"
            elif score >= 55: return "C+"
            elif score >= 50: return "C"
            elif score >= 45: return "C-"
            elif score >= 40: return "D+"
            elif score >= 35: return "D"
            elif score >= 30: return "D-"
            else: return "E"
    elif "Uganda" in country:
        return "D1" if score >= 80 else "D2" if score >= 75 else "C3-C6" if score >= 55 else "P7-P8" if score >= 45 else "F9"
    elif "Tanzania" in country:
        return "A" if score >= 75 else "B" if score >= 65 else "C" if score >= 45 else "D" if score >= 30 else "F"
    elif "Nigeria" in country:
        return "A1" if score >= 75 else "B2-B3" if score >= 65 else "C4-C6" if score >= 50 else "D7-E8" if score >= 40 else "F9"
    elif "South Africa" in country:
        return "Level 7" if score >= 80 else "Level 6" if score >= 70 else "Level 5" if score >= 60 else "Level 4" if score >= 50 else "Level 1-3"
    elif "UK" in country:
        return "Grade 9 / A*" if score >= 90 else "Grade 8 / A" if score >= 80 else "Grade 7 / A" if score >= 70 else "Grade 6 / B" if score >= 60 else "Grade 4-5 / C" if score >= 40 else "U"
    elif "China" in country:
        return "优秀 (90+)" if score >= 90 else "良好 (80-89)" if score >= 80 else "中等 (70-79)" if score >= 70 else "及格 (60-69)" if score >= 60 else "不及格 (<60)"
    elif "India" in country:
        return "A1" if score >= 91 else "A2" if score >= 81 else "B1" if score >= 71 else "B2" if score >= 61 else "C1-D" if score >= 33 else "E"
    elif "Canada" in country:
        return "Level 4 (A)" if score >= 80 else "Level 3 (B)" if score >= 70 else "Level 2 (C)" if score >= 60 else "Level 1 (D)" if score >= 50 else "R (<50%)"
    else:
        return "A (4.0)" if score >= 90 else "B (3.0)" if score >= 80 else "C (2.0)" if score >= 70 else "D (1.0)" if score >= 60 else "F"

def img_to_b64(uploaded_file):
    img = Image.open(uploaded_file).convert("RGB")
    img.thumbnail((1200, 1200))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode("utf-8")

def grade_single_paper(b64_img, idx_num, subject_s, max_marks, scheme_txt, country, level):
    prompt = f"""
    You are an expert examiner for {st.session_state.school_name} ({country}) marking a {level} exam paper for {subject_s} (Out of {max_marks} marks).
    Answer Key: {scheme_txt if scheme_txt else f"Use standard {country} {level} curriculum answers."}
    1. Read the student's name (if unreadable, use "Student {idx_num}").
    2. Mark every question, calculate raw score out of {max_marks} and percentage (0-100).
    3. Extract a short summary of their exact written answers so we can detect copying between classmates.
    4. Check if the wording looks copied word-for-word from a textbook or AI/internet ("Yes - Textbook/AI style" or "Original student work").
    5. Identify their exact weak topic and write a 2-sentence Report Card remark.
    Return ONLY valid JSON:
    {{"student_name": "Name", "raw_score": 35, "max_marks": {max_marks}, "percentage": 70, "answers_fingerprint": "Q1=45, Q2=photosynthesis is...", "textbook_copy_flag": "Original student work", "weakness_detected": "Struggles with...", "report_remark": "Good effort..."}}
    """
    for m_id in ["meta-llama/llama-4-scout-17b-16e-instruct", "qwen/qwen3.8-27b", "meta-llama/llama-4-maverick-17b-128e-instruct"]:
        try:
            res = client.chat.completions.create(
                model=m_id,
                messages=[{"role": "user", "content": [{"type": "text", "text": prompt}, {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}}]}],
                temperature=0.2, max_tokens=900
            )
            raw = res.choices[0].message.content.strip()
            if "```json" in raw: raw = raw.split("```json")[1].split("```").strip()
            elif "```" in raw: raw = raw.split("```").split("```")[0].strip()
            return json.loads(raw)
        except Exception:
            continue
    return {"student_name": f"Student {idx_num}", "raw_score": 0, "max_marks": max_marks, "percentage": 0, "answers_fingerprint": "", "textbook_copy_flag": "Unknown", "weakness_detected": "Unclear image", "report_remark": "Re-upload clearer photo."}

def detect_peer_copying(results_list):
    if len(results_list) < 2:
        return results_list
    roster_txt = "\n".join([f"- {r['Student Name']} (Score: {r['Percentage (%)']}%): {r['_fp']}" for r in results_list])
    check_prompt = f"""
    Compare these students' exam answers from the same class to detect cheating/copying from each other:
    {roster_txt}
    For each student, state either "Clean (Original)" or "⚠️ COPIED WITH [Classmate Name] (High similarity)".
    Return ONLY valid JSON mapping exact Student Name to status string:
    {{"Student A": "Clean (Original)", "Student B": "⚠️ COPIED WITH Student C"}}
    """
    try:
        cr = client.chat.completions.create(model="openai/gpt-oss-120b", messages=[{"role": "user", "content": check_prompt}], temperature=0.1, max_tokens=800)
        raw = cr.choices[0].message.content.strip()
        if "```json" in raw: raw = raw.split("```json")[1].split("```").strip()
        elif "```" in raw: raw = raw.split("```").split("```")[0].strip()
        flags = json.loads(raw)
        for r in results_list:
            peer_flag = flags.get(r["Student Name"], "Clean (Original)")
            r["Anti-Cheating Status"] = f"{peer_flag} | {r['_tb']}"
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
    class_name = st.text_input("🏫 Darasa / Kozi:", value="Form 3 East / Grade 8")

tab1, tab2, tab3, tab4, tab5 = st.tabs(["📝 1. Student Exam & Print", "📸 2. Auto-Mark & Copy Check", "🧠 3. Weakness & Remedial", "🗂️ 4. Matokeo Yangu", "👨‍🎓 5. Student Profiles & Photo"])

with tab1:
    st.subheader("📝 Tengeneza & Print Mtihani Wenye Jina, Picha & Ngazi ya Mwanafunzi")
    students_db = get_students(st.session_state.login_id)
    stu_options = ["General Class Exam (Bila Mwanafunzi Maalum)"] + [f"{s[2]} (Adm: {s[1]} | {s[3]})" for s in students_db]
    selected_stu_label = st.selectbox("👨‍🎓 Chagua Mwanafunzi wa Kuweka Picha & Jina Kwenye Mtihani:", stu_options)

    g1, g2, g3 = st.columns(3)
    with g1:
        gen_subj = st.text_input("📘 Somo:", value="Mathematics / ICT", key="g_sub")
    with g2:
        gen_topic = st.text_input("🎯 Mada (Topic):", value="Algebra & Problem Solving", key="g_top")
    with g3:
        gen_q_count = st.slider("🔢 Idadi ya Maswali:", 5, 20, 10)

    if st.button("✨ Tengeneza Karatasi ya Mtihani Tayari Ku-Print", use_container_width=True):
        stu_header_info = selected_stu_label if "General" not in selected_stu_label else f"Class: {class_name} | Student Name: ____________________"
        exam_prompt = f"""
        Create a printable {edu_level} exam paper for {st.session_state.school_name} ({country}) prepared by {st.session_state.full_name}.
        Student Details: {stu_header_info}. Subject: {gen_subj} | Topic: {gen_topic} | Questions: {gen_q_count}.
        Include a clean header, questions suited to {edu_level}, and a MARKING SCHEME at the bottom.
        """
        with st.spinner("AI inatayarisha karatasi ya mtihani..."):
            er = client.chat.completions.create(model="openai/gpt-oss-120b", messages=[{"role": "user", "content": exam_prompt}], temperature=0.5, max_tokens=2000)
            st.session_state.generated_exam_txt = er.choices[0].message.content
            st.session_state.last_scheme = er.choices[0].message.content

    if "generated_exam_txt" in st.session_state:
        if "General" not in selected_stu_label:
            idx_s = stu_options.index(selected_stu_label) - 1
            s_rec = students_db[idx_s]
            h1, h2 = st.columns([1, 4])
            with h1:
                if s_rec[4]:
                    st.image(base64.b64decode(s_rec[4]), width=95)
            with h2:
                st.info(f"🪪 **OFFICIAL EXAM PAPER** | **Shule:** {st.session_state.school_name} | **Mwanafunzi:** {s_rec[2]} (Adm: {s_rec[1]}) | **Ngazi:** {s_rec[3]}")
        st.markdown(st.session_state.generated_exam_txt)
        st.download_button("🖨️ Pakua Karatasi ya Mtihani Tayari Ku-Print (.TXT)", data=st.session_state.generated_exam_txt.encode("utf-8"), file_name=f"Exam_{gen_subj}.txt", mime="text/plain", use_container_width=True)

with tab2:
    st.subheader("📸 Sahihisha Picha (Hadi 50) + Gundua Waliocopy (Levis vs James) au Kitabuni")
    sc1, sc2 = st.columns(2)
    with sc1:
        exam_subject = st.text_input("📘 Somo:", value="Mathematics / ICT", key="m_sub")
    with sc2:
        total_out_of = st.number_input("💯 Jumla ya Alama:", min_value=10, max_value=200, value=50)

    marking_scheme = st.text_area("📝 Marking Scheme:", value=st.session_state.get("last_scheme", "")[:1500], height=80)
    exam_photos = st.file_uploader("📷 Chagua Picha za Mitihani (Hadi 50):", type=["jpg", "jpeg", "png"], accept_multiple_files=True)

    if exam_photos and st.button(f"🤖 Sahihisha Karatasi {len(exam_photos)} & Kagua Wizi wa Mtihani", use_container_width=True):
        raw_results = []
        prog = st.progress(0)
        for i, photo in enumerate(exam_photos[:50]):
            graded = grade_single_paper(img_to_b64(photo), i + 1, exam_subject, total_out_of, marking_scheme, country, edu_level)
            pct = float(graded.get("percentage", 0))
            raw_results.append({
                "Student Name": graded.get("student_name", f"Student {i+1}"),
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
        st.download_button("📥 Pakua Matokeo & Ripoti ya Anti-Cheating (.CSV)", data=gdf.to_csv(index=False).encode("utf-8"), file_name=f"{class_name}_{exam_subject}_Results.csv", mime="text/csv", use_container_width=True)

with tab3:
    st.subheader("🧠 AI Teacher Advisor & Remedial Homework Generator")
    sample_data = [{"Student Name": "Levis Wafula", "Math": 84, "ICT": 90}, {"Student Name": "James Ochieng", "Math": 42, "ICT": 48}]
    edited_df = st.data_editor(st.session_state.get("photo_graded_df", pd.DataFrame(sample_data)), num_rows="dynamic", use_container_width=True)
    if st.button("🚀 Tambua Udhaifu, Ushauri & Kazi ya Ziada (Remedial Work)", use_container_width=True):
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
    st.subheader("👨‍🎓 Sajili Wasifu & Picha za Wanafunzi (Student Profiles)")
    st.caption("Weka picha, jina, namba ya usajili (Adm No), na ngazi ya mwanafunzi ili itokee kwenye mitihani na Report Cards.")
    sc_a, sc_b, sc_c = st.columns(3)
    with sc_a:
        s_adm = st.text_input("🆔 Admission / Reg No:", placeholder="Mfano: KSB/2026/014")
    with sc_b:
        s_name = st.text_input("👤 Jina la Mwanafunzi:", placeholder="Mfano: James Ochieng")
    with sc_c:
        s_lvl = st.text_input("🎓 Darasa / Ngazi:", value=class_name)
    s_pic = st.file_uploader("📸 Picha ya Mwanafunzi (Passport / Photo):", type=["jpg", "jpeg", "png"], key="stu_pic")

    if st.button("➕ Hifadhi Wasifu wa Mwanafunzi", use_container_width=True):
        if s_adm and s_name:
            add_student_profile(st.session_state.login_id, s_adm, s_name, s_lvl, process_avatar(s_pic))
            st.success(f"✅ Mwanafunzi {s_name} ({s_adm}) amesajiliwa kwenye {st.session_state.school_name}!")
            st.rerun()
        else:
            st.warning("⚠️ Weka Admission No na Jina la Mwanafunzi.")

    st.markdown("---")
    all_stus = get_students(st.session_state.login_id)
    if all_stus:
        st.write(f"**Wanafunzi Waliosajiliwa ({len(all_stus)}):**")
        for sid, sadm, sname, slvl, sphoto in all_stus:
            c_img, c_txt = st.columns([1, 5])
            with c_img:
                if sphoto:
                    st.image(base64.b64decode(sphoto), width=60)
                else:
                    st.write("👤")
            with c_txt:
                st.write(f"**{sname}** | Adm: `{sadm}` | Ngazi: {slvl}")

    st.markdown("---")
    st.subheader("👨‍🏫 Badilisha Picha Yako ya Mwalimu")
    new_av = st.file_uploader("📸 Picha Mpya ya Mwalimu:", type=["jpg", "jpeg", "png"], key="upd_av2")
    if new_av and st.button("💾 Sasisha Picha Yangu"):
        b64_n = process_avatar(new_av)
        update_teacher_avatar(st.session_state.login_id, b64_n)
        st.session_state.avatar_b64 = b64_n
        st.rerun()
    
