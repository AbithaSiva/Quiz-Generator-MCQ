import os
import re
import fitz  # PyMuPDF
from pptx import Presentation
import nltk
from nltk.tokenize import sent_tokenize
from nltk.corpus import stopwords
from nltk import pos_tag, word_tokenize
from transformers import pipeline
import json
from config import HF_TOKEN

if HF_TOKEN:
    try:
        from huggingface_hub import login
        login(token=HF_TOKEN)
        print("HF_TOKEN authenticated successfully.")
    except Exception as e:
        # If the token is invalid, we'll just ignore it and proceed unauthenticated
        print(f"Warning: HF_TOKEN login failed ({e}). Proceeding unauthenticated.")
        os.environ.pop("HF_TOKEN", None) # Remove invalid token from env to prevent further errors

# Ensure NLTK data is downloaded
try:
    nltk.download('punkt_tab', quiet=True)
    nltk.download('stopwords', quiet=True)
    nltk.download('averaged_perceptron_tagger_eng', quiet=True)
except:
    pass

class NLPEngine:
    def __init__(self):
        self.summarizer = None
        self.qg_pipeline = None
        
    def extract_text_from_pdf(self, file_path):
        text = ""
        try:
            doc = fitz.open(file_path)
            for page in doc:
                text += page.get_text()
            doc.close()
        except Exception as e:
            print(f"Error extracting PDF: {e}")
        return text

    def extract_text_from_ppt(self, file_path):
        text = ""
        try:
            prs = Presentation(file_path)
            for slide in prs.slides:
                for shape in slide.shapes:
                    if hasattr(shape, "text"):
                        text += shape.text + "\n"
        except Exception as e:
            print(f"Error extracting PPT: {e}")
        return text

    def extract_text_from_txt(self, file_path):
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            print(f"Error extracting TXT: {e}")
            return ""

    def clean_text(self, text):
        # Remove extra whitespaces
        text = re.sub(r'\s+', ' ', text).strip()
        # Remove special characters/noise if needed
        # text = re.sub(r'[^\x00-\x7F]+', ' ', text)
        return text

    def split_into_chunks(self, text, max_chars=1000):
        # Basic chunking by sentences to avoid cutting mid-sentence using NLTK
        sentences = sent_tokenize(text)
        chunks = []
        current_chunk = ""
        
        for sent in sentences:
            if len(current_chunk) + len(sent) < max_chars:
                current_chunk += sent + " "
            else:
                chunks.append(current_chunk.strip())
                current_chunk = sent + " "
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        return chunks

    def get_keywords(self, text, num_keywords=10):
        # Extract keywords using NLTK (Nouns/Proper Nouns)
        try:
            tokens = word_tokenize(text)
            tagged = pos_tag(tokens)
            stop_words = set(stopwords.words('english'))
            
            keywords = [word for word, pos in tagged if pos in ("NN", "NNP", "NNS", "NNPS") and word.lower() not in stop_words and len(word) > 2]
            
            from collections import Counter
            most_common = Counter(keywords).most_common(num_keywords)
            return [kw[0] for kw in most_common]
        except Exception as e:
            print(f"Error extracting keywords with NLTK: {e}")
            return ["Topic"]

    def load_models(self):
        """Loads the transformer models for summarization and QG."""
        # Using 'text-generation' task as it is confirmed available in the environment
        if not self.summarizer:
            try:
                import streamlit as st
                st.info("Loading AI models (this may take a moment)...")
            except:
                pass
            # Using flan-t5-small which works well with prompts and fits in memory
            self.summarizer = pipeline("text-generation", model="gpt2") # Fallback to a base gen model
            
        if not self.qg_pipeline:
            self.qg_pipeline = self.summarizer # Reuse or use same task

    def generate_questions(self, text, num_questions=5, q_types=["MCQ"], difficulty="medium"):
        self.load_models()
        questions = []
        
        # 1. Use a sample of the text for context (avoid prompt length issues)
        context = text[:1000]

        # 2. Extract keywords for MCQ options
        keywords = self.get_keywords(text, num_keywords=20)
        
        chunks = self.split_into_chunks(text, max_chars=800)
        
        for i in range(min(num_questions, len(chunks))):
            chunk = chunks[i]
            q_type = q_types[i % len(q_types)]
            
            # Use prompt-based generation
            try:
                # Format prompt for text-generation
                prompt = f"Context: {chunk[:400]}\nQuestion based on context:"
                generated_list = self.qg_pipeline(prompt, max_new_tokens=40, num_return_sequences=1)
                generated = generated_list[0]['generated_text'].replace(prompt, "").strip()
            except Exception as e:
                print(f"Generation error: {e}")
                generated = f"What is a key detail regarding {keywords[0] if keywords else 'this topic'}?"

            if q_type == "MCQ":
                correct = keywords[min(i, len(keywords)-1)] if keywords else "Core Concept"
                distractors = [kw for kw in keywords if kw != correct][:3]
                while len(distractors) < 3:
                    distractors.append(f"Distractor {len(distractors)+1}")
                
                import random
                options = [correct] + distractors
                random.shuffle(options)
                
                questions.append({
                    "question": generated if "?" in generated else f"{generated}?",
                    "options": options,
                    "correct_answer": correct,
                    "type": "MCQ",
                    "difficulty": difficulty
                })
            elif q_type == "True-False":
                 questions.append({
                    "question": f"Is it true that: {generated if '?' not in generated else generated.replace('?', '')}",
                    "correct_answer": "True",
                    "type": "True-False",
                    "difficulty": difficulty
                })
            else:
                questions.append({
                    "question": generated if "?" in generated else f"{generated}?",
                    "correct_answer": "Detailed explanation based on the source text.",
                    "type": "Short Answer",
                    "difficulty": difficulty
                })
                
        return questions

if __name__ == "__main__":
    engine = NLPEngine()
    test_text = "Python is an interpreted, high-level, general-purpose programming language. Created by Guido van Rossum and first released in 1991."
    print("Keywords:", engine.get_keywords(test_text))
    print("Questions:", engine.generate_questions(test_text, num_questions=2))
