from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime
import json
import os

app = Flask(__name__)
# CORS allows your index.html file to communicate with this Python API safely
CORS(app)

STORAGE_FILE = "deadlines.json"

def calculate_priority(deadline_str):
    """
    Core Python Logic: Converts HTML datetime-local string (YYYY-MM-DDTHH:MM)
    into a Python Datetime Object, calculates remaining hours, and assigns urgency status.
    """
    try:
        deadline_dt = datetime.strptime(deadline_str, "%Y-%m-%dT%H:%M")
        now = datetime.now()
        
        # Calculate time delta
        time_left = deadline_dt - now
        hours_left = time_left.total_seconds() / 3600  # Convert total seconds to hours
        
        # Categorize urgency
        if hours_left <= 0:
            status = "OVERDUE"
        elif hours_left <= 24:
            status = "CRITICAL"  # Less than 24 hours left (Red)
        elif hours_left <= 72:
            status = "WARNING"   # Less than 3 days left (Yellow)
        else:
            status = "SAFE"      # Plenty of time (Green)
            
        return round(hours_left, 1), status
    except Exception as e:
        return 0.0, "UNKNOWN"

# ==========================================
# REST API ENDPOINTS
# ==========================================

@app.route('/add_assignment', methods=['POST'])
def add_assignment():
    data = request.json
    title = data.get('title', 'Untitled')
    subject = data.get('subject', 'General')
    deadline = data.get('deadline') # Expected format from HTML: "2026-06-05T23:59"
    
    hours_left, status = calculate_priority(deadline)
    
    # Read existing tasks from local storage
    assignments = []
    if os.path.exists(STORAGE_FILE):
        try:
            with open(STORAGE_FILE, "r") as f:
                assignments = json.load(f)
        except json.JSONDecodeError:
            assignments = []
            
    # Append the new record structure
    new_task = {
        "title": title,
        "subject": subject,
        "deadline": deadline,
        "hours_left": hours_left,
        "status": status
    }
    assignments.append(new_task)
    
    # Core Python Sorting: Sort array inline so most urgent tasks (lowest hours) are first
    assignments = sorted(assignments, key=lambda x: x['hours_left'])
    
    # Save back to local JSON file (File I/O Persistence)
    with open(STORAGE_FILE, "w") as f:
        json.dump(assignments, f, indent=4)
        
    return jsonify({"status": "success", "data": assignments})

@app.route('/get_assignments', methods=['GET'])
def get_assignments():
    if not os.path.exists(STORAGE_FILE):
        return jsonify([])
        
    try:
        with open(STORAGE_FILE, "r") as f:
            assignments = json.load(f)
    except json.JSONDecodeError:
        return jsonify([])
        
    # Dynamic Recalculation Rule: Update countdown parameters on every page reload
    for task in assignments:
        hours_left, status = calculate_priority(task['deadline'])
        task['hours_left'] = hours_left
        task['status'] = status
        
    # Re-sort in case hours have naturally lapsed over time
    assignments = sorted(assignments, key=lambda x: x['hours_left'])
    
    return jsonify(assignments)

if __name__ == '__main__':
    # Runs local server on port 5000 with hot-reload debugging enabled
    app.run(port=5000, debug=True)