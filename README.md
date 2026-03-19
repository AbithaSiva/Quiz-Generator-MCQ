# Intelligent Quiz Generator

An AI-powered application that generates quizzes from PDF, PPTX, and TXT files.

## Features
- Upload PDF, PPTX, or TXT files.
- Choose subject domain, number of questions, and difficulty.
- Generate MCQs, True/False, and Short Answer questions.
- Preview and edit generated questions.
- Export as JSON or PDF.
- Persistent storage using SQLite.

## Setup Instructions

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the Application**:
   ```bash
   streamlit run app.py
   ```

## Folder Structure
- `app.py`: Main Streamlit interface.
- `nlp_engine.py`: Text extraction and AI logic.
- `database.py`: SQLite database operations.
- `config.py`: Local configuration.
- `temp_uploads/`: Directory for temporary file storage.
