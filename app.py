import streamlit as st
from groq import Groq
import pandas as pd

st.set_page_config(page_title="AI Brain Analytics — Kenyan School Exam Analyzer", page_icon="📊", layout="wide")

st.markdown("""
<style>
.stApp { background: linear-gradient(135deg, #0F172A 0%, #1E293B 50%, #0B1120 100%); color: #FFFFFF; }
h1, h2, h3, label, p { color: #FFFFFF !important; }
h1, h2 { color: #38BDF8 !important; }
div.stButton > button { background: linear-gradient(90deg, #0284C7, #2563EB); color: white; border: none; border-radius: 10px; font-weight: bold; }
</style>
""", unsafe_allow_html=True)

st.title("📊 AI Brain Analytics — Kenyan School Exam & Report Card System")
st.caption("Instant Class Ranking • KCSE & CBC Grading • AI Report Card Remarks & Teacher Insights")

client = Groq(api_key=st.secrets["GROQ_API_KEY"])

def get_kcse_grade(score):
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

def get_cbc_level(score):
    if score >= 80: return "EE (Exceeding Expectation)"
    elif score >= 60: return "ME (Meeting Expectation)"
    elif score >= 40: return "AE (Approaching Expectation)"
    else: return "BE (Below Expectation)"

c1, c2, c3 = st.columns(3)
with c1:
    school_name = st.text_input("🏫 School Name:", value="Karen High / Junior School")
with c2:
    class_name = st.text_input("🎓 Class / Grade:", value="Grade 8 / Form 3 East")
with c3:
    curriculum = st.selectbox("📚 Grading System:", ["🇰🇪 KCSE Grading (A to E)", "🇰🇪 CBC Assessment (EE, ME, AE, BE)"])

st.subheader("1️⃣ Enter or Edit Student Exam Marks (Or Upload CSV)")
uploaded_csv = st.file_uploader("📂 Optional: Upload Class Marks CSV (Columns: Student Name, Math, English, Kiswahili, Science, Social/Humanities)", type=["csv"])

if uploaded_csv is not None:
    raw_df = pd.read_csv(uploaded_csv)
else:
    sample_data = [
        {"Student Name": "Faith Wanjiku", "Math": 84, "English": 78, "Kiswahili": 81, "Science": 88, "Humanities": 79},
        {"Student Name": "Brian Ochieng", "Math": 46, "English": 72, "Kiswahili": 68, "Science": 51, "Humanities": 74},
        {"Student Name": "Kevin Kamau", "Math": 65, "English": 61, "Kiswahili": 59, "Science": 67, "Humanities": 63},
        {"Student Name": "Amina Hassan", "Math": 91, "English": 85, "Kiswahili": 89, "Science": 92, "Humanities": 87},
        {"Student Name": "Dennis Kiprop", "Math": 38, "English": 49, "Kiswahili": 52, "Science": 41, "Humanities": 55},
    ]
    raw_df = pd.DataFrame(sample_data)

edited_df = st.data_editor(raw_df, num_rows="dynamic", use_container_width=True)

if st.button("🚀 Analyze Results, Rank Class & Generate AI Report Remarks", use_container_width=True):
    subject_cols = [col for col in edited_df.columns if col != "Student Name"]
    df = edited_df.copy()
    for col in subject_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    df["Total"] = df[subject_cols].sum(axis=1)
    df["Mean (%)"] = (df["Total"] / len(subject_cols)).round(1)
    if "KCSE" in curriculum:
        df["Grade / Level"] = df["Mean (%)"].apply(get_kcse_grade)
    else:
        df["Grade / Level"] = df["Mean (%)"].apply(get_cbc_level)

    df = df.sort_values(by="Mean (%)", ascending=False).reset_index(drop=True)
    df.insert(0, "Rank", df.index + 1)

    st.session_state.analyzed_df = df
    st.session_state.subj_cols = subject_cols

if "analyzed_df" in st.session_state:
    df = st.session_state.analyzed_df
    subj_cols = st.session_state.subj_cols

    st.subheader("2️⃣ Ranked Class Merit List")
    st.dataframe(df, use_container_width=True)

    # Top Metrics
    m1, m2, m3 = st.columns(3)
    m1.metric("🏆 Top Student", f"{df.iloc[0]['Student Name']} ({df.iloc[0]['Mean (%)']}%)")
    m2.metric("📈 Class Mean Score", f"{df['Mean (%)'].mean():.1f}%")
    subj_means = df[subj_cols].mean()
    weakest_subj = subj_means.idxmin()
    m3.metric("⚠️ Lowest Subject", f"{weakest_subj} ({subj_means.min():.1f}%)")

    st.subheader("3️⃣ Subject Performance Overview")
    st.bar_chart(subj_means)

    st.subheader("4️⃣ AI Individual Report Card Remarks & Study Plan")
    selected_student = st.selectbox("👤 Select Student for AI Report Card Comment:", df["Student Name"].tolist())
    stu_row = df[df["Student Name"] == selected_student].iloc[0]

    if st.button(f"✨ Generate Report Card Comment for {selected_student}"):
        scores_summary = ", ".join([f"{s}: {stu_row[s]}%" for s in subj_cols])
        prompt = f"""
        You are an experienced Kenyan high school / junior school class teacher at {school_name} ({class_name}).
        Student: {selected_student} | Rank: {stu_row['Rank']} out of {len(df)} | Mean: {stu_row['Mean (%)']}% | Grade: {stu_row['Grade / Level']}.
        Subject Scores: {scores_summary}.
        Write:
        1. A professional, encouraging 3-sentence Class Teacher's Report Card Remark.
        2. A short 3-bullet Holiday Revision Plan targeting their weakest subjects.
        Keep it clear, practical, and tailored to Kenyan schools.
        """
        with st.spinner("Generating AI Report Card Remarks..."):
            res = client.chat.completions.create(model="openai/gpt-oss-120b", messages=[{"role": "user", "content": prompt}], temperature=0.7, max_tokens=800)
            st.success(f"📄 Official Report Card Remarks for {selected_student}")
            st.markdown(res.choices[0].message.content)

    st.subheader("5️⃣ AI Class Teacher Action Plan (Whole Class Diagnosis)")
    if st.button("🧠 Generate AI Teaching Strategy for Weak Subjects"):
        class_summary = ", ".join([f"{s}: {subj_means[s]:.1f}%" for s in subj_cols])
        p2 = f"""
        As a Kenyan curriculum specialist, analyze these class subject averages for {class_name} at {school_name}: {class_summary}.
        Lowest subject: {weakest_subj}.
        Provide 3 actionable teaching strategies the teacher can use next term to raise the class mean score.
        """
        with st.spinner("Analyzing class performance..."):
            res2 = client.chat.completions.create(model="openai/gpt-oss-120b", messages=[{"role": "user", "content": p2}], temperature=0.7, max_tokens=800)
            st.info("📋 AI Class Improvement Strategy")
            st.markdown(res2.choices[0].message.content)

    csv_export = df.to_csv(index=False).encode("utf-8")
    st.download_button("📥 Download Ranked Merit List (.CSV)", data=csv_export, file_name=f"{class_name}_Ranked_Results.csv", mime="text/csv", use_container_width=True)
      
