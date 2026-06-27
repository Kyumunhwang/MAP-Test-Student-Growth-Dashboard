import os
import time
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
import google.generativeai as genai

class TestScore(BaseModel):
    test_date: str = Field(description="Date of the test in YYYY-MM-DD format.")
    test_during_time: str = Field(description="Duration of the test, specifically look for the value labeled with 'minutes' (e.g., '60 minutes', '45 mins').")
    score: int = Field(description="The RIT score achieved in the test.")

class ReadingScore(TestScore):
    lexile: str = Field(description="The Lexile range or score (e.g., '950L' or 'Lexile: 950L').")

class LanguageUsageScore(TestScore):
    achievement: str = Field(description="Achievement percentile or performance level description.")

class StudentReport(BaseModel):
    name: str = Field(description="Full name of the student.")
    grade: str = Field(description="Grade level of the student (e.g., 'Grade 6').")
    student_id: str = Field(description="Unique Student ID number.")
    mathematics: TestScore = Field(description="Mathematics MAP test details.")
    reading: ReadingScore = Field(description="Reading MAP test details.")
    language_usage: LanguageUsageScore = Field(description="Language Usage MAP test details.")

class MapTestSessionPayload(BaseModel):
    students: List[StudentReport] = Field(description="List of all student reports found in the MAP Test PDF document.")

def extract_all_students_from_pdf(
    api_key: str, 
    pdf_path: str
) -> Optional[MapTestSessionPayload]:
    """
    Uploads the entire MAP Test PDF to Gemini File API and extracts structured details 
    for all students found inside the document.
    
    Args:
        api_key (str): Google Gemini API Key.
        pdf_path (str): Path to the multi-student MAP Test PDF report.
        
    Returns:
        Optional[MapTestSessionPayload]: List of parsed student records, or None if failed.
    """
    uploaded_file = None
    try:
        # Configure the generative AI client
        genai.configure(api_key=api_key)
        
        # Upload the PDF to Gemini File API
        print(f"Uploading entire file {os.path.basename(pdf_path)} to Gemini API...")
        uploaded_file = genai.upload_file(path=pdf_path, mime_type="application/pdf")
        
        # Poll/Wait for file processing status
        # Since this is a larger PDF (20MB+), it's safe to sleep for 5-8 seconds to let Gemini ingest it
        print("Waiting for file ingestion...")
        time.sleep(8)
        
        # Instantiate the model with structured output configuration
        # gemini-2.5-flash is ideal for dense multimodal OCR tasks
        model = genai.GenerativeModel("gemini-2.5-flash")
        
        prompt = (
            "Analyze this MAP Test report PDF. The PDF contains score reports for multiple students "
            "(usually grouped in 6-page increments per student, containing Mathematics, Reading, and Language Usage scores).\n\n"
            "Scan the entire document page-by-page. Identify each student individually. For every student found, extract:\n"
            "1. Common details: Student Name, Grade, Student ID.\n"
            "2. Mathematics page details: Test Date (YYYY-MM-DD), Test Duration (specifically the text showing 'minutes' e.g. '52 minutes'), RIT Score.\n"
            "3. Reading page details: Test Date (YYYY-MM-DD), Test Duration (text showing 'minutes'), RIT Score, Lexile measure (e.g. '950L').\n"
            "4. Language Usage page details: Test Date (YYYY-MM-DD), Test Duration (text showing 'minutes'), RIT Score, Achievement level.\n\n"
            "Important: Do not skip any student. Extract every single student report from this file into the list."
        )
        
        print("Calling Gemini model to analyze all students...")
        response = model.generate_content(
            [uploaded_file, prompt],
            generation_config=genai.GenerationConfig(
                response_mime_type="application/json",
                response_schema=MapTestSessionPayload
            )
        )
        
        # Parse the JSON response
        payload = MapTestSessionPayload.model_validate_json(response.text)
        return payload
        
    except Exception as e:
        print(f"Error extracting student reports from {pdf_path}: {e}")
        return None
    finally:
        # Make sure to clean up the file from Gemini File API
        if uploaded_file:
            try:
                print("Cleaning up file from Gemini File API...")
                uploaded_file.delete()
            except Exception as delete_error:
                print(f"Warning: Failed to delete remote file: {delete_error}")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Test full PDF Extraction using Gemini API.")
    parser.add_argument("--key", required=True, help="Gemini API Key")
    parser.add_argument("--pdf", required=True, help="Path to MAP Test PDF report")
    args = parser.parse_args()
    
    result = extract_all_students_from_pdf(args.key, args.pdf)
    if result:
        print(f"Success! Extracted {len(result.students)} student records:")
        print(result.model_dump_json(indent=2))
    else:
        print("Failed to extract data.")
