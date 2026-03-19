import streamlit as st
import os
import json
from nlp_engine import NLPEngine
from database import save_file_metadata, save_quiz, get_all_quizzes, get_questions_for_quiz, init_db
from fpdf import FPDF

# Initialize session state
if 'generated_questions' not in st.session_state:
    st.session_state.generated_questions = []
if 'file_id' not in st.session_state:
    st.session_state.file_id = None

# Page Config
st.set_page_config(page_title="Intelligent Quiz Generator", layout="wide")

# Theme / Custom CSS for "Premium" look
st.markdown("""
    <style>
    .main {
        background-color: #f8f9fa;
    }
    .stButton>button {
        width: 100%;
        border-radius: 5px;
        height: 3em;
        background-color: #4CAF50;
        color: white;
        font-weight: bold;
    }
    .stSelectbox, .stNumberInput {
        border-radius: 5px;
    }
    .question-box {
        background-color: white;
        padding: 20px;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        margin-bottom: 20px;
    }
    </style>
    """, unsafe_allow_html=True)

# App Title
st.title("🧠 Intelligent Quiz Generator")
st.markdown("---")

# Sidebar for navigation
menu = st.sidebar.selectbox("Navigation", ["Upload & Generate", "View Saved Quizzes", "Settings"])

nlp_engine = NLPEngine()

if menu == "Upload & Generate":
    st.header("📤 Upload Materials")
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        uploaded_file = st.file_uploader("Choose a file (PDF, PPTX, TXT)", type=["pdf", "pptx", "txt"])
        domain = st.selectbox("Subject Domain", ["Science", "History", "Math", "Computer Science", "General"])
        
    with col2:
        num_questions = st.number_input("Number of Questions", min_value=1, max_value=50, value=5)
        q_types = st.multiselect("Question Types", ["MCQ", "True-False", "Short Answer"], default=["MCQ"])
        difficulty = st.select_slider("Difficulty Level", options=["Easy", "Medium", "Hard"], value="Medium")

    if st.button("🚀 Generate Quiz"):
        if uploaded_file is not None:
            with st.spinner("Processing file..."):
                # Save file temporarily
                temp_dir = "temp_uploads"
                os.makedirs(temp_dir, exist_ok=True)
                file_path = os.path.join(temp_dir, uploaded_file.name)
                with open(file_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())
                
                # Extract text
                file_ext = uploaded_file.name.split('.')[-1].lower()
                text = ""
                if file_ext == "pdf":
                    text = nlp_engine.extract_text_from_pdf(file_path)
                elif file_ext == "pptx":
                    text = nlp_engine.extract_text_from_ppt(file_path)
                elif file_ext == "txt":
                    text = nlp_engine.extract_text_from_txt(file_path)
                
                if text:
                    text = nlp_engine.clean_text(text)
                    st.session_state.file_id = save_file_metadata(uploaded_file.name, file_path, file_ext, domain)
                    
                    with st.status("AI Pipeline in Progress...", expanded=True) as status:
                        st.write("Extracting keywords...")
                        # Pre-loading models and processing
                        st.write("Initializing Transformer models...")
                        nlp_engine.load_models()
                        
                        st.write("Generating questions...")
                        questions = nlp_engine.generate_questions(text, num_questions, q_types, difficulty)
                        
                        st.session_state.generated_questions = questions
                        status.update(label="Quiz Generated!", state="complete", expanded=False)
                    
                    st.success("Quiz Generated Successfully!")
                else:
                    st.error("Could not extract text from file.")
        else:
            st.warning("Please upload a file first.")

    # Preview Screen
    if st.session_state.generated_questions:
        st.markdown("---")
        st.header("📝 Quiz Preview")
        
        updated_questions = []
        for i, q in enumerate(st.session_state.generated_questions):
            with st.container():
                st.markdown(f"**Question {i+1}** ({q['type']})")
                new_q_text = st.text_area(f"Edit Question {i+1}", value=q['question'], key=f"q_{i}")
                
                new_options = []
                if q['type'] == "MCQ":
                    opts = q.get('options', [])
                    cols = st.columns(2)
                    for j, opt in enumerate(opts):
                        new_opt = cols[j%2].text_input(f"Option {j+1}", value=opt, key=f"opt_{i}_{j}")
                        new_options.append(new_opt)
                
                new_ans = st.text_input(f"Correct Answer", value=q['correct_answer'], key=f"ans_{i}")
                
                updated_questions.append({
                    "question": new_q_text,
                    "options": new_options if q['type'] == "MCQ" else None,
                    "correct_answer": new_ans,
                    "type": q['type'],
                    "difficulty": q['difficulty']
                })
        
        if st.button("💾 Save & Export Quiz"):
            quiz_id = save_quiz(st.session_state.file_id, "New Quiz", updated_questions)
            st.success(f"Quiz saved to database with ID: {quiz_id}")
            
            # Export Options
            export_col1, export_col2 = st.columns(2)
            
            # JSON Export
            json_str = json.dumps(updated_questions, indent=2)
            export_col1.download_button("📥 Download JSON", data=json_str, file_name="quiz.json", mime="application/json")
            
            # PDF Export (Simple)
            pdf = FPDF()
            pdf.add_page()
            pdf.set_font("Arial", size=12)
            pdf.cell(200, 10, txt="Generated Quiz", ln=1, align='C')
            for i, q in enumerate(updated_questions):
                pdf.ln(10)
                pdf.multi_cell(0, 10, txt=f"Q{i+1}: {q['question']}")
                if q['options']:
                    for j, opt in enumerate(q['options']):
                        pdf.cell(0, 10, txt=f"   {chr(65+j)}) {opt}", ln=1)
                pdf.cell(0, 10, txt=f"Correct Answer: {q['correct_answer']}", ln=1)
            
            out = pdf.output(dest='S')
            pdf_output = out.encode('latin-1') if isinstance(out, str) else bytes(out)
            export_col2.download_button("📥 Download PDF", data=pdf_output, file_name="quiz.pdf", mime="application/pdf")

elif menu == "View Saved Quizzes":
    st.header("📂 Saved Quizzes")
    quizzes = get_all_quizzes()
    if quizzes:
        for quiz in quizzes:
            with st.expander(f"Quiz {quiz['id']} - {quiz['created_at']}"):
                questions = get_questions_for_quiz(quiz['id'])
                for q in questions:
                    st.write(f"**{q['question_text']}**")
                    if q['options']:
                        st.write(f"Options: {q['options']}")
                    st.write(f"Answer: {q['correct_answer']}")
                    st.write("---")
    else:
        st.write("No saved quizzes found.")

elif menu == "Settings":
    st.header("⚙ Settings")
    st.write("Coming soon: API configurations, Model selection, etc.")

if __name__ == "__main__":
    init_db() # Ensure DB is ready
