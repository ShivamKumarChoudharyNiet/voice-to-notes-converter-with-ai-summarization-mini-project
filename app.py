from flask import Flask, request, jsonify, render_template, send_from_directory
import os
import google.generativeai as genai
import time
import json
from functools import wraps
from datetime import datetime

app = Flask(__name__)
UPLOAD_FOLDER = 'uploads'
NOTES_FILE = 'saved_notes.json'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

API_KEY = "AIzaSyBsHxPYCH9FRX-LHnPfwnuwev2EuXDAUmQ"  # Apni API key yahan rakho
genai.configure(api_key=API_KEY)

last_request_time = 0

def rate_limit(min_interval=3):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            global last_request_time
            current_time = time.time()
            time_since_last = current_time - last_request_time
            if time_since_last < min_interval:
                time.sleep(min_interval - time_since_last)
            last_request_time = time.time()
            return func(*args, **kwargs)
        return wrapper
    return decorator

def load_notes():
    if os.path.exists(NOTES_FILE):
        with open(NOTES_FILE, 'r') as f:
            return json.load(f)
    return []

def save_note(title, transcription, summary):
    notes = load_notes()
    note = {
        "id": int(time.time()),
        "title": title,
        "transcription": transcription,
        "summary": summary,
        "date": datetime.now().strftime("%d %b %Y, %I:%M %p")
    }
    notes.insert(0, note)
    with open(NOTES_FILE, 'w') as f:
        json.dump(notes, f)
    return note

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

@app.route('/static/videos/<filename>')
def serve_video(filename):
    return send_from_directory('static/videos', filename)

@app.route('/get_notes', methods=['GET'])
def get_notes():
    notes = load_notes()
    return jsonify({"success": True, "notes": notes})

@app.route('/delete_note/<int:note_id>', methods=['DELETE'])
def delete_note(note_id):
    notes = load_notes()
    notes = [n for n in notes if n['id'] != note_id]
    with open(NOTES_FILE, 'w') as f:
        json.dump(notes, f)
    return jsonify({"success": True})

@app.route('/process', methods=['POST'])
@rate_limit(min_interval=5)
def process_audio():
    if 'audio_file' not in request.files:
        return jsonify({"success": False, "error": "No file uploaded"})

    file = request.files['audio_file']
    filepath = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(filepath)

    try:
        models = [m.name for m in genai.list_models() if 'generateContent' in m.supported_generation_methods]
        active_model = models[0] if models else "models/gemini-pro"
        model = genai.GenerativeModel(active_model)
        audio_file = genai.upload_file(path=filepath)

        max_wait = 60
        start_time = time.time()
        while audio_file.state.name == "PROCESSING":
            if time.time() - start_time > max_wait:
                return jsonify({"success": False, "error": "Audio processing timeout"})
            time.sleep(2)
            audio_file = genai.get_file(audio_file.name)

        # FIX: Exam-focused, concise summary prompt
        prompt = """Listen to this audio and provide:
1. Full Transcription of what is spoken.
2. A concise exam-oriented summary with only the most important key points — definitions, concepts, and facts that a student must remember for exams. Keep it short, crisp, and to the point. No unnecessary explanation.

Format strictly as:
TRANSCRIPTION: [full transcription here]
SUMMARY:
• [key point 1]
• [key point 2]
• [key point 3]
(maximum 6-7 bullet points only)"""

        response = model.generate_content([prompt, audio_file])

        full_text = response.text
        if "SUMMARY:" in full_text:
            parts = full_text.split("SUMMARY:")
            trans = parts[0].replace("TRANSCRIPTION:", "").strip()
            summ = parts[1].strip()
        else:
            trans = full_text
            summ = "Processed successfully."

        # Auto save note
        title = file.filename.replace('.mp3', '').replace('.wav', '').replace('.m4a', '')
        saved = save_note(title, trans, summ)

        try:
            os.remove(filepath)
        except:
            pass

        return jsonify({"success": True, "transcription": trans, "summary": summ, "note_id": saved['id']})

    except Exception as e:
        error_msg = str(e)
        if "429" in error_msg or "quota" in error_msg.lower():
            return jsonify({"success": False, "error": "API quota exceeded. Please wait 1 hour."})
        return jsonify({"success": False, "error": error_msg})

if __name__ == '__main__':
    app.run(debug=True)