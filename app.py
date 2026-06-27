import os
import time
import shutil
import pandas as pd
import streamlit as st
import plotly.express as px
from utils.data_store import load_database, save_database, merge_student_record, DEFAULT_DB_PATH
from utils.pdf_extractor import extract_all_students_from_pdf

# Page configuration
st.set_page_config(
    page_title="MAP Test Student Growth Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for Premium Design
st.markdown("""
<style>
    .reportview-container {
        background: #f8f9fa;
    }
    .metric-card {
        background-color: white;
        border-radius: 10px;
        padding: 20px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.05);
        border: 1px solid #e9ecef;
        text-align: center;
    }
    .metric-value {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1a73e8;
    }
    .metric-label {
        font-size: 0.9rem;
        color: #5f6368;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 24px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        white-space: pre-wrap;
        background-color: #f1f3f4;
        border-radius: 4px;
        color: #3c4043;
        font-weight: 500;
        padding: 10px 20px;
    }
    .stTabs [aria-selected="true"] {
        background-color: #1a73e8 !important;
        color: white !important;
    }
</style>
""", unsafe_allow_html=True)

# Application Header
st.title("📈 MAP Test Student Growth Dashboard")
st.markdown("Analyze and visualize individual student academic growth metrics from MAP Test reports.")

# Sidebar Configuration
st.sidebar.header("Configuration & Processing")

# Gemini API Key input
api_key = st.sidebar.text_input("Google Gemini API Key", type="password", help="Required to process PDF files via Gemini Multimodal API")

# Target Directory and PDFs info
pdf_dir = os.path.join("pdf")
st.sidebar.subheader("Target PDF Documents")

pdf_files = []
if os.path.exists(pdf_dir):
    all_files = os.listdir(pdf_dir)
    pdf_names = [f for f in all_files if f.lower().endswith(".pdf")]
    
    if pdf_names:
        for f in sorted(pdf_names):
            f_path = os.path.join(pdf_dir, f)
            st.sidebar.markdown(f"📄 `{f}`")
            pdf_files.append(f_path)
    else:
        st.sidebar.warning("No PDF files found in `pdf/` directory.")
else:
    st.sidebar.error("Directory `pdf/` not found in workspace root.")

# Database control
db = load_database()
students_data = db.get("students", {})

st.sidebar.markdown("---")
st.sidebar.subheader("Database Operations")
if st.sidebar.button("Reset Local Database", type="secondary", help="Clear all stored test results and start fresh"):
    if save_database({"students": {}}):
        st.sidebar.success("Database reset successfully.")
        st.rerun()

# PDF Processing Logic
if st.sidebar.button("Process MAP Test PDFs", type="primary", disabled=not api_key or len(pdf_files) == 0):
    progress_bar = st.progress(0.0)
    status_text = st.empty()
    
    total_steps = len(pdf_files)
    
    try:
        # Loop through each PDF file representing a testing session
        for file_idx, pdf_path in enumerate(pdf_files):
            file_name = os.path.basename(pdf_path)
            pct = (file_idx / total_steps)
            progress_bar.progress(pct)
            status_text.markdown(f"**Analyzing `{file_name}`** ({file_idx+1}/{total_steps})... This may take up to a minute.")
            
            # Extract all students' data from the PDF file at once
            payload = extract_all_students_from_pdf(api_key, pdf_path)
            
            if payload and payload.students:
                status_text.markdown(f"**Saving results** from `{file_name}` ({len(payload.students)} students)...")
                for report in payload.students:
                    # Update database with extracted results
                    db = merge_student_record(
                        db=db,
                        student_id=report.student_id,
                        name=report.name,
                        grade=report.grade,
                        test_date=report.mathematics.test_date, # Use math date as reference test date
                        subject="mathematics",
                        score_data={
                            "test_date": report.mathematics.test_date,
                            "test_during_time": report.mathematics.test_during_time,
                            "score": report.mathematics.score
                        }
                    )
                    db = merge_student_record(
                        db=db,
                        student_id=report.student_id,
                        name=report.name,
                        grade=report.grade,
                        test_date=report.reading.test_date,
                        subject="reading",
                        score_data={
                            "test_date": report.reading.test_date,
                            "test_during_time": report.reading.test_during_time,
                            "score": report.reading.score,
                            "lexile": report.reading.lexile
                        }
                    )
                    db = merge_student_record(
                        db=db,
                        student_id=report.student_id,
                        name=report.name,
                        grade=report.grade,
                        test_date=report.language_usage.test_date,
                        subject="language_usage",
                        score_data={
                            "test_date": report.language_usage.test_date,
                            "test_during_time": report.language_usage.test_during_time,
                            "score": report.language_usage.score,
                            "achievement": report.language_usage.achievement
                        }
                    )
                # Save database to disk
                save_database(db)
            else:
                st.warning(f"Failed to extract records from `{file_name}`. Please verify your API Key and PDF contents.")
                
            # Respect rate limit between files
            if file_idx < total_steps - 1:
                time.sleep(5)
                
        progress_bar.progress(1.0)
        status_text.markdown("✨ **Processing complete!** Database updated successfully.")
        st.success("MAP Test reports parsed successfully!")
        st.rerun()
        
    except Exception as ex:
        st.error(f"Error during PDF processing: {ex}")

# Main Dashboard View
if not students_data:
    # Empty State Dashboard
    st.info("👋 Welcome! Please enter your Gemini API Key in the sidebar and click **Process MAP Test PDFs** to populate the database.")
    
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("💡 What is this system?")
        st.write("""
        This dashboard extracts student scores from Map Test reports:
        * **Common Student Info**: Name, Grade, ID
        * **Mathematics**: Test Date, Test Duration, score
        * **Reading**: Test Date, Test Duration, score, Lexile measure
        * **Language Usage**: Test Date, Test Duration, score, Achievement level
        
        Data is extracted securely from image-scanned PDFs using Google Gemini API.
        """)
    with col2:
        st.subheader("📂 Expected PDF Reports")
        st.write("""
        Save your MAP Test PDF report files in the `pdf` folder at the root of the workspace.
        
        The system dynamically scans the `pdf/` directory and extracts data from all PDF files found.
        You can upload one or multiple PDFs representing different test sessions (e.g., Fall, Winter, Spring).
        """)
else:
    # Loaded State Dashboard
    total_students = len(students_data)
    
    col_header, col_download = st.columns([3, 2])
    with col_header:
        st.markdown(f"### 👥 Total Registered Students: **{total_students}**")
        
    with col_download:
        # Prepare CSV data for export
        csv_records = []
        for sid, sinfo in students_data.items():
            tests = sinfo.get("tests", {})
            for date, subjects in tests.items():
                csv_records.append({
                    "Student ID": sid,
                    "Student Name": sinfo["name"],
                    "Grade": sinfo["grade"],
                    "Test Date": date,
                    "Math Score": subjects.get("mathematics", {}).get("score"),
                    "Math Duration": subjects.get("mathematics", {}).get("test_during_time"),
                    "Reading Score": subjects.get("reading", {}).get("score"),
                    "Reading Duration": subjects.get("reading", {}).get("test_during_time"),
                    "Lexile": subjects.get("reading", {}).get("lexile"),
                    "Language Score": subjects.get("language_usage", {}).get("score"),
                    "Language Duration": subjects.get("language_usage", {}).get("test_during_time"),
                    "Achievement": subjects.get("language_usage", {}).get("achievement")
                })
        
        btn_col1, btn_col2 = st.columns(2)
        if csv_records:
            df_export = pd.DataFrame(csv_records)
            csv_bytes = df_export.to_csv(index=False).encode('utf-8')
            
            with btn_col1:
                st.download_button(
                    label="📥 Download CSV (Excel/Sheets)",
                    data=csv_bytes,
                    file_name="map_test_results.csv",
                    mime="text/csv",
                    use_container_width=True
                )
        
        import json
        json_bytes = json.dumps(db, indent=4, ensure_ascii=False).encode('utf-8')
        with btn_col2:
            st.download_button(
                label="📥 Download JSON",
                data=json_bytes,
                file_name="map_test_results.json",
                mime="application/json",
                use_container_width=True
            )
            
    st.markdown("---")
    
    # Selector for Student
    student_options = {sid: f"{sinfo['name']} ({sid})" for sid, sinfo in students_data.items()}
    selected_student_id = st.selectbox(
        "Select a student to view growth metrics:",
        options=list(student_options.keys()),
        format_func=lambda x: student_options[x]
    )
    
    student_record = students_data[selected_student_id]
    
    st.header(f"🧑‍🎓 {student_record['name']} (ID: {selected_student_id})")
    st.subheader(f"Current Grade: {student_record['grade']}")
    
    tab1, tab2, tab3 = st.tabs(["📊 Growth Analytics", "📝 Detailed Test History", "🌍 Group Summary & Stats"])
    
    # Process student history
    history = []
    tests = student_record.get("tests", {})
    for date, subjects in sorted(tests.items()):
        row = {"Test Date": date}
        
        # Mathematics
        if "mathematics" in subjects:
            row["Math Score"] = subjects["mathematics"].get("score")
            row["Math Duration"] = subjects["mathematics"].get("test_during_time")
        else:
            row["Math Score"] = None
            row["Math Duration"] = None
            
        # Reading
        if "reading" in subjects:
            row["Reading Score"] = subjects["reading"].get("score")
            row["Reading Duration"] = subjects["reading"].get("test_during_time")
            row["Lexile"] = subjects["reading"].get("lexile")
        else:
            row["Reading Score"] = None
            row["Reading Duration"] = None
            row["Lexile"] = None
            
        # Language Usage
        if "language_usage" in subjects:
            row["Language Score"] = subjects["language_usage"].get("score")
            row["Language Duration"] = subjects["language_usage"].get("test_during_time")
            row["Achievement"] = subjects["language_usage"].get("achievement")
        else:
            row["Language Score"] = None
            row["Language Duration"] = None
            row["Achievement"] = None
            
        history.append(row)
        
    df_history = pd.DataFrame(history)
    
    with tab1:
        st.subheader("RIT Score Growth over Time")
        if len(df_history) > 0:
            # Create a long dataframe for plotly
            melted_history = []
            for _, r in df_history.iterrows():
                date = r["Test Date"]
                if pd.notna(r["Math Score"]):
                    melted_history.append({"Date": date, "Subject": "Mathematics", "RIT Score": r["Math Score"]})
                if pd.notna(r["Reading Score"]):
                    melted_history.append({"Date": date, "Subject": "Reading", "RIT Score": r["Reading Score"]})
                if pd.notna(r["Language Score"]):
                    melted_history.append({"Date": date, "Subject": "Language Usage", "RIT Score": r["Language Score"]})
            
            df_melted = pd.DataFrame(melted_history)
            
            if not df_melted.empty:
                # Plotly Chart
                fig = px.line(
                    df_melted, 
                    x="Date", 
                    y="RIT Score", 
                    color="Subject", 
                    markers=True,
                    title="Student Growth Curve (RIT Score)",
                    template="plotly_white",
                    labels={"Date": "Test Date", "RIT Score": "RIT Score"}
                )
                fig.update_layout(
                    font=dict(family="Inter, Roboto, sans-serif"),
                    hovermode="x unified",
                    title_x=0.5
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.warning("No RIT Scores found for selected student.")
                
            # Growth statistics calculations
            st.subheader("Key Achievements & Progression")
            sub_col1, sub_col2, sub_col3 = st.columns(3)
            
            # Mathematics Progression
            with sub_col1:
                math_scores = df_history["Math Score"].dropna().tolist()
                if len(math_scores) >= 2:
                    diff = math_scores[-1] - math_scores[0]
                    symbol = "🔺" if diff > 0 else "🔻"
                    st.metric(label="Mathematics Growth", value=f"{math_scores[-1]} RIT", delta=f"{diff} pts")
                elif len(math_scores) == 1:
                    st.metric(label="Mathematics Score", value=f"{math_scores[0]} RIT")
                else:
                    st.write("No Mathematics score records.")
                    
            # Reading Progression
            with sub_col2:
                reading_scores = df_history["Reading Score"].dropna().tolist()
                if len(reading_scores) >= 2:
                    diff = reading_scores[-1] - reading_scores[0]
                    st.metric(label="Reading Growth", value=f"{reading_scores[-1]} RIT", delta=f"{diff} pts")
                elif len(reading_scores) == 1:
                    st.metric(label="Reading Score", value=f"{reading_scores[0]} RIT")
                else:
                    st.write("No Reading score records.")
                    
            # Language Usage Progression
            with sub_col3:
                lang_scores = df_history["Language Score"].dropna().tolist()
                if len(lang_scores) >= 2:
                    diff = lang_scores[-1] - lang_scores[0]
                    st.metric(label="Language Usage Growth", value=f"{lang_scores[-1]} RIT", delta=f"{diff} pts")
                elif len(lang_scores) == 1:
                    st.metric(label="Language Usage Score", value=f"{lang_scores[0]} RIT")
                else:
                    st.write("No Language Usage score records.")
        else:
            st.warning("No test history found for selected student.")
            
    with tab2:
        st.subheader("Detailed Test Records Table")
        if not df_history.empty:
            # Re-ordering for display
            display_cols = ["Test Date", "Math Score", "Math Duration", "Reading Score", "Reading Duration", "Lexile", "Language Score", "Language Duration", "Achievement"]
            actual_cols = [c for c in display_cols if c in df_history.columns]
            st.dataframe(df_history[actual_cols], use_container_width=True)
        else:
            st.write("No detailed scores available.")
            
    with tab3:
        st.subheader("Global Leaderboard & Averages")
        
        # Aggregate all students scores to compare
        all_records = []
        for sid, sinfo in students_data.items():
            tests = sinfo.get("tests", {})
            for date, subjects in tests.items():
                rec = {
                    "Student ID": sid,
                    "Student Name": sinfo["name"],
                    "Grade": sinfo["grade"],
                    "Test Date": date,
                    "Math Score": subjects.get("mathematics", {}).get("score"),
                    "Reading Score": subjects.get("reading", {}).get("score"),
                    "Language Score": subjects.get("language_usage", {}).get("score")
                }
                all_records.append(rec)
                
        if all_records:
            df_all = pd.DataFrame(all_records)
            
            # Show latest test scores leaderboard
            latest_date = df_all["Test Date"].max()
            st.write(f"Showing performance summary for the latest test date: **{latest_date}**")
            
            df_latest = df_all[df_all["Test Date"] == latest_date]
            st.dataframe(
                df_latest[["Student Name", "Grade", "Math Score", "Reading Score", "Language Score"]].dropna(how="all"),
                use_container_width=True
            )
            
            # Subject average over time
            st.subheader("Class Average Growth Trends")
            df_avg = df_all.groupby("Test Date")[["Math Score", "Reading Score", "Language Score"]].mean().reset_index()
            
            df_avg_melted = pd.melt(
                df_avg, 
                id_vars=["Test Date"], 
                value_vars=["Math Score", "Reading Score", "Language Score"],
                var_name="Subject",
                value_name="Average RIT Score"
            )
            
            fig_avg = px.line(
                df_avg_melted,
                x="Test Date",
                y="Average RIT Score",
                color="Subject",
                markers=True,
                title="Class Average RIT Growth Trend",
                template="plotly_white"
            )
            st.plotly_chart(fig_avg, use_container_width=True)
        else:
            st.write("No class-wide records available.")
