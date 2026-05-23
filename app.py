from flask import Flask, render_template, request, jsonify, Response, send_file
import os
import csv
import threading
import queue
import json
from scraper_engine import RGPVScraper

app = Flask(__name__)

# Configuration
UPLOAD_FOLDER = 'uploads'
RESULTS_FOLDER = 'results'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(RESULTS_FOLDER, exist_ok=True)

# Global queue for event streaming
msg_queue = queue.Queue()

# Global state to prevent concurrent runs (simple version)
is_running = False

def run_scraper_thread(csv_path, semester):
    global is_running
    output_filename = f"Result_Sem_{semester}.csv"
    output_path = os.path.join(RESULTS_FOLDER, output_filename)
    
    scraper = RGPVScraper()
    
    # Read roll numbers
    roll_numbers = []
    try:
        with open(csv_path, 'r') as f:
            reader = csv.reader(f)
            for row in reader:
                if row and row[0].strip():
                    roll_numbers.append(row[0].strip())
    except Exception as e:
        msg_queue.put({"type": "error", "message": f"Failed to read CSV: {e}"})
        is_running = False
        return

    # Run scraping process
    for update in scraper.process_students(roll_numbers, semester, output_path):
        msg_queue.put(update)
    
    msg_queue.put({"type": "done", "download_url": f"/download/{output_filename}"})
    is_running = False

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/start', methods=['POST'])
def start_scraping():
    global is_running
    if is_running:
        return jsonify({"status": "error", "message": "A scraping process is already running."}), 400

    semester = request.form.get('semester')
    file = request.files.get('file')

    if not semester or not file:
        return jsonify({"status": "error", "message": "Missing semester or file."}), 400

    # Save uploaded file
    file_path = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(file_path)

    # Start thread
    is_running = True
    thread = threading.Thread(target=run_scraper_thread, args=(file_path, semester))
    thread.daemon = True
    thread.start()

    return jsonify({"status": "success", "message": "Started processing."})

@app.route('/stream')
def stream():
    def event_stream():
        while True:
            try:
                # Wait for new message
                message = msg_queue.get(timeout=20) 
                yield f"data: {json.dumps(message)}\n\n"
            except queue.Empty:
                # Send keep-alive to avoid connection timeout
                yield f"data: {json.dumps({'type': 'ping'})}\n\n"

    return Response(event_stream(), mimetype="text/event-stream")

@app.route('/download/<filename>')
def download_file(filename):
    return send_file(os.path.join(RESULTS_FOLDER, filename), as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
