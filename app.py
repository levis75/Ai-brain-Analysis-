import streamlit as st
from groq import Groq
import pandas as pd
from PIL import Image
import io, base64, json, sqlite3, hashlib

st.set_page_config(page_title="AI Brain Analytics — Secure School Portal", page_icon="🔐", layout="wide")
st.markdown("""
<style>
.stApp {
    background-color: #0B132B;
    background-image: linear-gradient(rgba(8, 14, 32, 0.72), rgba(15, 23, 42, 0.80)),
                      url("data:image/svg+xml;utf8,<svg xmlns='http://w3.org' viewBox='0 0 1200 800'><rect width='1200' height='800' fill='%23162447'/><rect x='220' y='90' width='760' height='310' rx='16' fill='%230F5132' stroke='%23D97706' stroke-width='14'/><text x='320' y='195' fill='%23FFFFFF' font-family='Arial' font-size='38' font-weight='bold'>KENYAN SCHOOL ANALYTICS</text><text x='350' y='265' fill='%23A7F3D0' font-family='Arial' font-size='28'>A+  |  CBC  |  KCSE  |  EXCELLENCE</text><circle cx='180' cy='360' r='48' fill='%2392400E'/><rect x='125' y='415' width='110' height='220' rx='24' fill='%230284C7'/><line x1='235' y1='450' x2='340' y2='330' stroke='%2392400E' stroke-width='18' stroke-linecap='round'/><rect x='0' y='620' width='1200' height='180' fill='%231E293B'/><circle cx='520' cy='530' r='36' fill='%2378350F'/><rect x='475' y='570' width='90' height='130' rx='16' fill='%23F59E0B'/><circle cx='720' cy='530' r='36' fill='%2392400E'/><rect x='675' y='570' width='90' height='130' rx='16' fill='%2310B981'/><circle cx='920' cy='530' r='36' fill='%2378350F'/><rect x='875' y='570' width='90' height='130' rx='16' fill='%23EC4899'/></svg>");
    background-size: cover;
    background-position: center;
    background-attachment: fixed;
    color: #FFFFFF;
}
h1, h2, h3, label, p { color: #FFFFFF !important; text-shadow: 0 2px 5px rgba(0,0,0,0.85); }
h1, h2 { color: #38BDF8 !important; }
div.stButton > button { background: linear-gradient(90deg, #0284C7, #4F46E5); color: white; border: none; border-radius: 12px; font-weight: bold; }
.teacher-card { background: rgba(15, 23, 42, 0.85); backdrop-filter: blur(8px); border: 1px solid #38BDF8; border-radius: 14px; padding: 14px 18px; margin-bottom: 12px; }
</style>
""", unsafe_allow_html=True)
client = Groq(api_key=st.secrets["GROQ_API_KEY"])

# 1. HIFADHIDHATA YA WALIMU & MATOKEO BINAFSI (SQLITE)
def init_db():
    conn = sqlite3.connect("school_analytics_secure.db")
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS teachers (
        username TEXT PRIMARY KEY,
        full_name TEXT,
        school_name TEXT,
        password_hash TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS saved_exams (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        exam_title TEXT,
        results_json TEXT
    )""")
    conn.commit()
    conn.close()

def hash_pw(pw):
    return hashlib.sha256(pw.encode("utf-8")).hexdigest()

def register_teacher(uname, fname, sname, pw):
    conn = sqlite3.connect("school_analytics_secure.db")
    c = conn.cursor()
    try:
        c.execute("INSERT INTO teachers VALUES (?, ?, ?, ?)", (uname.lower().strip(), fname.strip(), sname.strip(), hash_pw(pw)))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        conn.close()
        return False

def login_teacher(uname, pw):
    conn = sqlite3.connect("school_analytics_secure.db")
    c = conn.cursor()
    c.execute("SELECT full_name, school_name FROM teachers WHERE username=? AND password_hash=?", (uname.lower().strip(), hash_pw(pw)))
    row = c.fetchone()
    conn.close()
    return row

def save_exam_record(uname, title, df):
    conn = sqlite3.connect("school_analytics_secure.db")
    c = conn.cursor()
    c.execute("INSERT INTO saved_exams (username, exam_title, results_json) VALUES (?, ?, ?)", (uname, title, df.to_json(orient="records")))
    conn.commit()
    conn.close()

def get_teacher_exams(uname):
    conn = sqlite3.connect("school_analytics_secure.db")
    c = conn.cursor()
    c.execute("SELECT id, exam_title, results_json FROM saved_exams WHERE username=? ORDER BY id DESC", (uname,))
    rows = c.fetchall()
    conn.close()
    return rows

def delete_teacher_exam(exam_id, uname):
    conn = sqlite3.connect("school_analytics_secure.db")
    c = conn.cursor()
    c.execute("DELETE FROM saved_exams WHERE id=? AND username=?", (exam_id, uname))
    conn.commit()
    conn.close()

init_db()

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

# 2. UKURASA WA LOGIN & USAJILI WA MWALIMU
if not st.session_state.logged_in:
    st.title("🔐 AI Brain Analytics — Kenyan Teacher Portal")
    st.caption("Ingia na Akaunti Yako ya Mwalimu • Kila Mwalimu Anaona na Kuhifadhi Matokeo ya Darasa Lake Pekee")

    t_login, t_reg = st.tabs(["🔑 Ingia (Teacher Login)", "📝 Jisajili Mwalimu Mpya (Create Account)"])

    with t_login:
        l_user = st.text_input("👤 Username (Jina la Kuingia):", key="l_u")
        l_pass = st.text_input("🔒 Password:", type="password", key="l_p")
        if st.button("🚀 Ingia Kwenye Portal", use_container_width=True):
            user_data = login_teacher(l_user, l_pass)
            if user_data:
                st.session_state.logged_in = True
                st.session_state.username = l_user.lower().strip()
                st.session_state.full_name = user_data[0]
                st.session_state.school_name = user_data[1]
                st.rerun()
            else:
                st.error("❌ Username au Password si sahihi. Jaribu tena au jisajili kwenye kichupo cha pili.")

    with t_reg:
        r_name = st.text_input("👨‍🏫 Jina Kamili la Mwalimu (Full Name):", placeholder="Mfano: Tr. Levis Wafula")
        r_school = st.text_input("🏫 Jina la Shule:", placeholder="Mfano: Karen High / Junior School")
        r_user = st.text_input("👤 Chagua Username (bila nafasi):", placeholder="Mfano: levis75")
        r_pass = st.text_input("🔒 Weka Password Yako:", type="password")
        if st.button("✅ Fungua Akaunti ya Mwalimu", use_container_width=True):
            if r_name and r_school and r_user and len(r_pass) >= 4:
                if register_teacher(r_user, r_name, r_school, r_pass):
                    st.success("🎉 Akaunti imeundwa! Sasa nenda kwenye kichupo cha 'Ingia (Teacher Login)' uingie.")
                else:
                    st.warning("⚠️ Username hiyo tayari imetumiwa. Chagua jina lingine.")
            else:
                st.warning("⚠️ Jaza sehemu zote na hakikisha password ina herufi 4 au zaidi.")
    st.stop()

# 3. DASHBOARD YA MWALIMU ALIYEINGIA (PRIVATE WORKSPACE)
top1, top2 = st.columns([4, 1])
with top1:
    st.markdown(f"""
    <div class="teacher-card">
        <h3 style="margin:0;">📊 AI Brain Analytics — {st.session_state.school_name}</h3>
        <p style="margin:4px 0 0 0; color:#93C5FD !important;">👨‍🏫 Mwalimu: <b>{st.session_state.full_name}</b> (@{st.session_state.username}) • 🔒 Private Class Workspace</p>
    </div>
    """, unsafe_allow_html=True)
with top2:
    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.logged_in = False
        st.rerun()

def get_grade(score, is_kcse=True):
    if is_kcse:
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
    else:
        if score >= 80: return "EE (Exceeding)"
        elif score >= 60: return "ME (Meeting)"
        elif score >= 40: return "AE (Approaching)"
        else: return "BE (Below)"

def img_to_b64(uploaded_file):
    img = Image.open(uploaded_file).convert("RGB")
    img.thumbnail((1200, 1200))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode("utf-8")

def grade_single_paper(b64_img, idx_num, subject_s, max_marks, scheme_txt):
    prompt = f"""
    You are an expert Kenyan school examiner marking a student exam paper for {subject_s} (Out of {max_marks} marks).
    Answer Key: {scheme_txt if scheme_txt else "Use standard Kenyan KCSE/CBC syllabus answers."}
    Read the student's name (if unreadable, use "Student {idx_num}"), mark every visible question, calculate raw score out of {max_marks} and percentage (0-100), list right/wrong questions, and write a 2-sentence Report Card Remark.
    Return ONLY valid JSON:
    {{"student_name": "Name", "raw_score": 35, "max_marks": {max_marks}, "percentage": 70, "marking_breakdown": "Q1 correct...", "report_remark": "Good effort..."}}
    """
    for m_id in ["meta-llama/llama-4-scout-17b-16e-instruct", "qwen/qwen3.8-27b", "meta-llama/llama-4-maverick-17b-128e-instruct"]:
        try:
            res = client.chat.completions.create(
                model=m_id,
                messages=[{"role": "user", "content": [{"type": "text", "text": prompt}, {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}}]}],
                temperature=0.2, max_tokens=900
            )
            raw = res.choices[0].message.content.strip()
            if "```json" in raw: raw = raw.split("```json")[1].split("```")[0].strip()
            elif "```" in raw: raw = raw.split("```")[1].split("```")[0].strip()
            return json.loads(raw)
        except Exception:
            continue
    return {"student_name": f"Student {idx_num}", "raw_score": 0, "max_marks": max_marks, "percentage": 0, "marking_breakdown": "Image unclear.", "report_remark": "Re-upload clearer photo."}

c1, c2 = st.columns(2)
with c1:
    class_name = st.text_input("🎓 Darasa (Class):", value="Grade 8 / Form 3 East")
with c2:
    curriculum = st.selectbox("📚 Mfumo wa Alama:", ["🇰🇪 KCSE Grading (A to E)", "🇰🇪 CBC Assessment (EE, ME, AE, BE)"])

tab1, tab2, tab3 = st.tabs(["📸 1. AI Auto-Mark Photos (Hadi 50)", "📊 2. Multi-Subject Ranking", "🗂️ 3. Matokeo Yangu Yaliyohifadhiwa"])

with tab1:
    sc1, sc2 = st.columns(2)
    with sc1:
        exam_subject = st.text_input("📘 Somo la Mtihani:", value="Mathematics")
    with sc2:
        total_out_of = st.number_input("💯 Jumla ya Alama (Out of):", min_value=10, max_value=200, value=50)

    marking_scheme = st.text_area("📝 Optional: Bandika Majibu Sahihi (Marking Scheme):", height=80)
    exam_photos = st.file_uploader("📷 Chagua Picha za Mitihani (Hadi 50):", type=["jpg", "jpeg", "png"], accept_multiple_files=True)

    if exam_photos and st.button(f"🤖 Sahihisha Karatasi {len(exam_photos)} & Tengeneza Report!", use_container_width=True):
        results = []
        prog = st.progress(0)
        is_kcse = "KCSE" in curriculum
        for i, photo in enumerate(exam_photos[:50]):
            graded = grade_single_paper(img_to_b64(photo), i + 1, exam_subject, total_out_of, marking_scheme)
            pct = float(graded.get("percentage", 0))
            results.append({
                "Student Name": graded.get("student_name", f"Student {i+1}"),
                "Score": f"{graded.get('raw_score', 0)}/{total_out_of}",
                "Percentage (%)": round(pct, 1),
                "Grade": get_grade(pct, is_kcse),
                "Breakdown": graded.get("marking_breakdown", ""),
                "AI Remark": graded.get("report_remark", "")
            })
            prog.progress((i + 1) / len(exam_photos))
        res_df = pd.DataFrame(results).sort_values(by="Percentage (%)", ascending=False).reset_index(drop=True)
        res_df.insert(0, "Rank", res_df.index + 1)
        st.session_state.photo_graded_df = res_df
        save_exam_record(st.session_state.username, f"{class_name} - {exam_subject}", res_df)
        st.success("✅ Yamesahihishwa na kuhifadhiwa kwenye akaunti yako binafsi!")

    if "photo_graded_df" in st.session_state:
        gdf = st.session_state.photo_graded_df
        st.dataframe(gdf, use_container_width=True)
        st.download_button("📥 Pakua Matokeo (.CSV)", data=gdf.to_csv(index=False).encode("utf-8"), file_name=f"{class_name}_{exam_subject}.csv", mime="text/csv", use_container_width=True)

with tab2:
    sample_data = [
        {"Student Name": "Faith Wanjiku", "Math": 84, "English": 78, "Kiswahili": 81, "Science": 88, "Humanities": 79},
        {"Student Name": "Brian Ochieng", "Math": 46, "English": 72, "Kiswahili": 68, "Science": 51, "Humanities": 74},
        {"Student Name": "Amina Hassan", "Math": 91, "English": 85, "Kiswahili": 89, "Science": 92, "Humanities": 87},
    ]
    edited_df = st.data_editor(pd.DataFrame(sample_data), num_rows="dynamic", use_container_width=True)
    if st.button("🚀 Panga Nafasi & Hifadhi Kwenye Akaunti Yangu", use_container_width=True):
        scols = [c for c in edited_df.columns if c != "Student Name"]
        mdf = edited_df.copy()
        for c in scols: mdf[c] = pd.to_numeric(mdf[c], errors="coerce").fillna(0)
        mdf["Mean (%)"] = (mdf[scols].sum(axis=1) / len(scols)).round(1)
        mdf["Grade"] = mdf["Mean (%)"].apply(lambda x: get_grade(x, "KCSE" in curriculum))
        mdf = mdf.sort_values(by="Mean (%)", ascending=False).reset_index(drop=True)
        mdf.insert(0, "Rank", mdf.index + 1)
        save_exam_record(st.session_state.username, f"{class_name} - Multi-Subject", mdf)
        st.success("✅ Matokeo yamepangwa na kuhifadhiwa kwako pekee!")
        st.dataframe(mdf, use_container_width=True)

with tab3:
    st.subheader(f"🗂️ Matokeo Yaliyohifadhiwa na {st.session_state.full_name} Pekee")
    my_exams = get_teacher_exams(st.session_state.username)
    if not my_exams:
        st.info("Bado hujahifadhi matokeo yoyote. Ukisahihisha au kupanga alama, yatahifadhiwa hapa kiotomatiki.")
    else:
        for ex_id, ex_title, ex_json in my_exams:
            with st.expander(f"📄 {ex_title} (ID #{ex_id})"):
                st.dataframe(pd.read_json(io.StringIO(ex_json)), use_container_width=True)
                if st.button(f"🗑️ Futa '{ex_title}'", key=f"del_{ex_id}"):
                    delete_teacher_exam(ex_id, st.session_state.username)
                    st.rerun()
    
