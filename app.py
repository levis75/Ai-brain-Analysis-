import streamlit as st
from groq import Groq
import pandas as pd
from PIL import Image
import io, base64, json

st.set_page_config(page_title="AI Brain Exam Grader & Analytics", page_icon="📸", layout="wide")

st.markdown("""
<style>
.stApp { background: linear-gradient(135deg, #0F172A 0%, #1E293B 50%, #0B1120 100%); color: #FFFFFF; }
h1, h2, h3, label, p { color: #FFFFFF !important; }
h1, h2 { color: #38BDF8 !important; }
div.stButton > button { background: linear-gradient(90deg, #0284C7, #2563EB); color: white; border: none; border-radius: 10px; font-weight: bold; }
</style>
""", unsafe_allow_html=True)

st.title("📸 AI Brain Auto-Grader & Class Analytics (Up to 50 Papers)")
st.caption("Piga Picha Mitihani ya Wanafunzi • AI Inasahihisha Yenyewe • Inapanga Nafasi & Kutengeneza Report Cards!")

client = Groq(api_key=st.secrets["GROQ_API_KEY"])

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
    You are an expert Kenyan school examiner marking a handwritten or printed student exam paper for {subject_s} (Out of {max_marks} marks).
    Marking Scheme / Answer Key (if provided): {scheme_txt if scheme_txt else "Use standard Kenyan KCSE/CBC syllabus answers."}
    Carefully read the student's name written on the paper (if unreadable, use "Student {idx_num}"), mark every visible question accurately, calculate the raw score out of {max_marks} and percentage (0-100), list which questions they got right/wrong, and write a 2-sentence Report Card Remark.
    Return ONLY valid JSON with these exact keys:
    {{"student_name": "Name", "raw_score": 35, "max_marks": {max_marks}, "percentage": 70, "marking_breakdown": "Q1 correct, Q2 wrong...", "report_remark": "Good effort..."}}
    """
    vision_models = ["meta-llama/llama-4-scout-17b-16e-instruct", "qwen/qwen3.8-27b", "meta-llama/llama-4-maverick-17b-128e-instruct"]
    for m_id in vision_models:
        try:
            res = client.chat.completions.create(
                model=m_id,
                messages=[{
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}}
                    ]
                }],
                temperature=0.2,
                max_tokens=900
            )
            raw = res.choices[0].message.content.strip()
            if "```json" in raw: raw = raw.split("```json")[1].split("```")[0].strip()
            elif "```" in raw: raw = raw.split("```")[1].split("```")[0].strip()
            return json.loads(raw)
        except Exception:
            continue
    return {"student_name": f"Student {idx_num}", "raw_score": 0, "max_marks": max_marks, "percentage": 0, "marking_breakdown": "Could not read image clearly.", "report_remark": "Please re-upload a clearer photo."}

c1, c2, c3 = st.columns(3)
with c1:
    school_name = st.text_input("🏫 Jina la Shule:", value="Karen High / Junior School")
with c2:
    class_name = st.text_input("🎓 Darasa (Class):", value="Grade 8 / Form 3")
with c3:
    curriculum = st.selectbox("📚 Mfumo wa Alama:", ["🇰🇪 KCSE Grading (A to E)", "🇰🇪 CBC Assessment (EE, ME, AE, BE)"])

tab1, tab2 = st.tabs(["📸 1. AI Auto-Mark Exam Photos (Hadi Wanafunzi 50)", "📊 2. Multi-Subject Class Report & CSV"])

with tab1:
    st.subheader("📸 Pakia Picha za Mitihani ya Wanafunzi (Hadi Karatasi 50 kwa Wakati Mmoja)")
    sc1, sc2 = st.columns(2)
    with sc1:
        exam_subject = st.text_input("📘 Somo la Mtihani (Subject):", value="Mathematics / Science")
    with sc2:
        total_out_of = st.number_input("💯 Jumla ya Alama (Out of):", min_value=10, max_value=200, value=50)

    marking_scheme = st.text_area("📝 Optional: Bandika Majibu Sahihi (Marking Scheme) — au acha wazi AI isahihishe yenyewe:", height=90, placeholder="Mfano: 1. 45cm  2. Photosynthesis  3. x = 12...")
    exam_photos = st.file_uploader("📷 Chagua au Piga Picha za Mitihani ya Wanafunzi (Chagua hadi picha 50):", type=["jpg", "jpeg", "png"], accept_multiple_files=True)

    if exam_photos and st.button(f"🤖 Sahihisha Karatasi {len(exam_photos)} Automatically & Tengeneza Report!", use_container_width=True):
        results = []
        prog = st.progress(0)
        status_txt = st.empty()
        is_kcse = "KCSE" in curriculum

        for i, photo in enumerate(exam_photos[:50]):
            status_txt.info(f"🔍 AI inasahihisha karatasi ya {i+1} kati ya {len(exam_photos)} ({photo.name})...")
            b64 = img_to_b64(photo)
            graded = grade_single_paper(b64, i + 1, exam_subject, total_out_of, marking_scheme)
            pct = float(graded.get("percentage", 0))
            results.append({
                "Student Name": graded.get("student_name", f"Student {i+1}"),
                "Score": f"{graded.get('raw_score', 0)}/{total_out_of}",
                "Percentage (%)": round(pct, 1),
                "Grade / Level": get_grade(pct, is_kcse),
                "Marking Breakdown": graded.get("marking_breakdown", ""),
                "AI Report Card Remark": graded.get("report_remark", "")
            })
            prog.progress((i + 1) / len(exam_photos))

        status_txt.success(f"✅ Karatasi zote {len(results)} zimesahihishwa kikamilifu!")
        res_df = pd.DataFrame(results).sort_values(by="Percentage (%)", ascending=False).reset_index(drop=True)
        res_df.insert(0, "Rank", res_df.index + 1)
        st.session_state.photo_graded_df = res_df

    if "photo_graded_df" in st.session_state:
        gdf = st.session_state.photo_graded_df
        m1, m2, m3 = st.columns(3)
        m1.metric("🏆 Mwanafunzi wa Kwanza", f"{gdf.iloc[0]['Student Name']} ({gdf.iloc[0]['Percentage (%)']}%)")
        m2.metric("📈 Wastani wa Darasa (Mean)", f"{gdf['Percentage (%)'].mean():.1f}%")
        m3.metric("📄 Jumla ya Waliosahihishwa", f"{len(gdf)} Wanafunzi")

        st.dataframe(gdf, use_container_width=True)

        # Report Cards za Kila Mwanafunzi Tayari Kupakua
        full_reports = f"=== {school_name.upper()} | {class_name} | {exam_subject} REPORT CARDS ===\n\n"
        for _, r in gdf.iterrows():
            full_reports += f"RANK #{r['Rank']}: {r['Student Name']} | Score: {r['Score']} ({r['Percentage (%)']}%) | Grade: {r['Grade / Level']}\n"
            full_reports += f"Marking Notes: {r['Marking Breakdown']}\n"
            full_reports += f"Teacher's AI Remark: {r['AI Report Card Remark']}\n" + "-"*55 + "\n"

        d1, d2 = st.columns(2)
        d1.download_button("📥 Pakua Matokeo ya Darasa (.CSV / Excel)", data=gdf.to_csv(index=False).encode("utf-8"), file_name=f"{class_name}_{exam_subject}_Graded.csv", mime="text/csv", use_container_width=True)
        d2.download_button("📄 Pakua Report Cards Zote (.TXT)", data=full_reports.encode("utf-8"), file_name=f"{class_name}_{exam_subject}_ReportCards.txt", mime="text/plain", use_container_width=True)

with tab2:
    st.subheader("📊 Uchambuzi wa Masomo Mengi (Multi-Subject Class Ranking)")
    sample_data = [
        {"Student Name": "Faith Wanjiku", "Math": 84, "English": 78, "Kiswahili": 81, "Science": 88, "Humanities": 79},
        {"Student Name": "Brian Ochieng", "Math": 46, "English": 72, "Kiswahili": 68, "Science": 51, "Humanities": 74},
        {"Student Name": "Amina Hassan", "Math": 91, "English": 85, "Kiswahili": 89, "Science": 92, "Humanities": 87},
    ]
    edited_df = st.data_editor(pd.DataFrame(sample_data), num_rows="dynamic", use_container_width=True)
    if st.button("🚀 Panga Nafasi za Masomo Yote", use_container_width=True):
        scols = [c for c in edited_df.columns if c != "Student Name"]
        mdf = edited_df.copy()
        for c in scols: mdf[c] = pd.to_numeric(mdf[c], errors="coerce").fillna(0)
        mdf["Mean (%)"] = (mdf[scols].sum(axis=1) / len(scols)).round(1)
        mdf["Grade"] = mdf["Mean (%)"].apply(lambda x: get_grade(x, "KCSE" in curriculum))
        mdf = mdf.sort_values(by="Mean (%)", ascending=False).reset_index(drop=True)
        mdf.insert(0, "Rank", mdf.index + 1)
        st.dataframe(mdf, use_container_width=True)
            
