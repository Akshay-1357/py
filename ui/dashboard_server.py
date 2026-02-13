
from flask import Flask, render_template, Response, jsonify, request
import threading
import os
import cv2
import time
from core.event_bus import event_bus
from config import EVENT_RESET, EVENT_VOICE_EMERGENCY

# Point to existing dashboard templates/static
template_dir = os.path.abspath(os.path.join(os.getcwd(), 'dashboard/templates'))
static_dir = os.path.abspath(os.path.join(os.getcwd(), 'dashboard/static'))

app = Flask(__name__, template_folder=template_dir, static_folder=static_dir)

# --- Shared State ---
# This dictionary will be updated by the main loop/inputs
current_status = {
    "state": "OFF",
    "voice_status": "Listening", 
    "last_events": [], 
    "face_detected": False
}

frame_buffer = None
frame_lock = threading.Lock()

def update_dashboard_state(state=None, voice_status=None, face_detected=None):
    global current_status
    if state: current_status["state"] = state
    if voice_status: current_status["voice_status"] = voice_status
    if face_detected is not None: current_status["face_detected"] = face_detected

def add_dashboard_event(message):
    global current_status
    timestamp = time.strftime("%H:%M:%S")
    entry = f"[{timestamp}] {message}"
    current_status["last_events"].insert(0, entry)
    if len(current_status["last_events"]) > 20:
        current_status["last_events"].pop()

def update_camera_frame(frame):
    global frame_buffer
    if frame is None: return
    with frame_lock:
        frame_buffer = frame.copy()

# --- Routes ---

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/state')
def get_state():
    return jsonify(current_status)

@app.route('/api/override', methods=['POST'])
def manual_override():
    data = request.json
    action = data.get("action")
    
    if action == "RESET":
        event_bus.put(EVENT_RESET)
        add_dashboard_event("Manual RESET triggered")
        return jsonify({"status": "ok", "message": "Reset signal sent"})
    
    elif action == "READY" or action == "CLAP":
        from config import EVENT_DOUBLE_CLAP
        event_bus.put(EVENT_DOUBLE_CLAP)
        add_dashboard_event(f"Manual {action} triggered")
        return jsonify({"status": "ok", "message": f"{action.capitalize()} signal sent"})

    elif action == "START":

        from config import EVENT_PALM_OPEN
        event_bus.put(EVENT_PALM_OPEN)
        add_dashboard_event("Manual START triggered")
        return jsonify({"status": "ok", "message": "Start signal sent"})

    elif action == "EMERGENCY":


        event_bus.put(EVENT_VOICE_EMERGENCY) 
        add_dashboard_event("Manual EMERGENCY triggered")
        return jsonify({"status": "ok", "message": "Emergency signal sent"})
        
    return jsonify({"status": "error", "message": "Invalid action"}), 400

def generate_frames():
    """Generator for video streaming"""
    while True:
        with frame_lock:
            if frame_buffer is None:
                # wait a bit if no frame
                time.sleep(0.05)
                continue
            
            try:
                ret, buffer = cv2.imencode('.jpg', frame_buffer)
                if not ret:
                    continue
                frame_bytes = buffer.tobytes()
            except Exception as e:
                print(f"Frame encoding error: {e}")
                continue

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
        
        # Limit streaming FPS to save bandwidth/CPU
        time.sleep(0.04) 

@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

def start_background_server():
    # use_reloader=False is crucial for threading
    thread = threading.Thread(target=lambda: app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False), daemon=True)
    thread.start()
