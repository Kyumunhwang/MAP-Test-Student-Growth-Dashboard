import os
import json
from typing import Dict, Any, Optional

# Default database file path
DEFAULT_DB_PATH = os.path.join("data", "map_test_results.json")

def load_database(file_path: str = DEFAULT_DB_PATH) -> Dict[str, Any]:
    """
    Loads the student Map Test database from a local JSON file.
    If the file does not exist, returns a dictionary with empty student records.
    
    Args:
        file_path (str): Path to the JSON database file.
        
    Returns:
        Dict[str, Any]: The loaded database structure.
    """
    try:
        if not file_path:
            file_path = DEFAULT_DB_PATH
            
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        if os.path.exists(file_path):
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if "students" not in data:
                    data["students"] = {}
                return data
        return {"students": {}}
    except Exception as e:
        print(f"Error loading database from {file_path}: {e}")
        return {"students": {}}

def save_database(data: Dict[str, Any], file_path: str = DEFAULT_DB_PATH) -> bool:
    """
    Saves the student Map Test database to a local JSON file.
    
    Args:
        data (Dict[str, Any]): The database to save.
        file_path (str): Path to the JSON database file.
        
    Returns:
        bool: True if save succeeded, False otherwise.
    """
    try:
        if not file_path:
            file_path = DEFAULT_DB_PATH
            
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"Error saving database to {file_path}: {e}")
        return False

def merge_student_record(
    db: Dict[str, Any],
    student_id: str,
    name: str,
    grade: str,
    test_date: str,
    subject: str,
    score_data: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Merges or inserts a student test record into the loaded database.
    
    Args:
        db (Dict[str, Any]): The loaded database.
        student_id (str): Unique identifier of the student.
        name (str): Name of the student.
        grade (str): Grade level of the student.
        test_date (str): Date of the test (YYYY-MM-DD format).
        subject (str): The subject of the test (mathematics, reading, or language_usage).
        score_data (Dict[str, Any]): Specific scores and details for the test.
        
    Returns:
        Dict[str, Any]: The updated database dictionary.
    """
    if "students" not in db:
        db["students"] = {}
        
    # Clean inputs
    student_id = str(student_id).strip()
    name = str(name).strip()
    grade = str(grade).strip()
    test_date = str(test_date).strip()
    subject = str(subject).strip().lower()
    
    # Initialize student record if it does not exist
    if student_id not in db["students"]:
        db["students"][student_id] = {
            "id": student_id,
            "name": name,
            "grade": grade,
            "tests": {}
        }
    else:
        # Keep name and grade updated to the latest parsed version
        db["students"][student_id]["name"] = name
        db["students"][student_id]["grade"] = grade
        
    # Initialize specific test date if it does not exist
    if test_date not in db["students"][student_id]["tests"]:
        db["students"][student_id]["tests"][test_date] = {}
        
    # Set the score details for the subject
    db["students"][student_id]["tests"][test_date][subject] = score_data
    
    return db
