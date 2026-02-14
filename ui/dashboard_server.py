from flask import Flask, render_template, Response, jsonify, request, session, redirect, url_for
from functools import wraps
import threading
import os
import cv2
import time
from core.event_bus import event_bus
from config import EVENT_RESET, EVENT_VOICE_EMERGENCY
from collections import deque

# Point to existing dashboard templates/static
template_dir = os.path.abspath(os.path.join(os.getcwd(), 'dashboard/templates'))
static_dir = os.path.abspath(os.path.join(os.getcwd(), 'dashboard/static'))

app = Flask(__name__, template_folder=template_dir, static_folder=static_dir)
app.secret_key = "synchroforge_secure_key_2026" # Updated for new brand

# --- Shared State ---
# This dictionary will be updated by the main loop/inputs
current_status = {
    "state": "OFF",
    "voice_status": "Listening", 
    "last_event": "None", 
    "face_detected": False,
    "hardware_connected": True,  # Placeholder, usually true if script is running
    "camera_active": True        # Placeholder
}

system_log = deque(maxlen=50)

frame_buffer = None
frame_lock = threading.Lock()

def update_dashboard_state(state=None, voice_status=None, face_detected=None):
    global current_status
    if state: current_status["state"] = state
    if voice_status: current_status["voice_status"] = voice_status
    if face_detected is not None: current_status["face_detected"] = face_detected

def add_dashboard_event(message, state="UNKNOWN"):
    global current_status, system_log
    timestamp = time.strftime("%H:%M:%S")
    current_status["last_event"] = message
    system_log.append({
        "timestamp": timestamp,
        "event": message,
        "state": state
    })

def update_camera_frame(frame):
    global frame_buffer
    if frame is None: return
    with frame_lock:
        frame_buffer = frame.copy()

# --- Auth Decorator ---
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# --- Routes ---

@app.route("/")
def boot_root():
    return render_template("boot.html")

@app.route('/boot')
def boot():
    return render_template('boot.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = request.json.get('username')
        pw = request.json.get('password')
        if user == 'admin' and pw == 'synchro123':
            session['logged_in'] = True
            return jsonify({"status": "success"})
        return jsonify({"status": "error", "message": "Unauthorized access"}), 401
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    return redirect(url_for('login'))

@app.route('/home')
@login_required
def index():
    return render_template('index.html')

@app.route('/control')
@login_required
def control():
    return render_template('control.html')

@app.route('/logs')
@login_required
def logs_page():
    return render_template('logs.html')

@app.route('/api/state')
@login_required
def get_state():
    return jsonify(current_status)

@app.route('/api/status')
@login_required
def get_status():
    """Live status API for showcase homepage"""
    return jsonify({
        "state": current_status["state"],
        "last_event": current_status["last_event"],
        "hardware_connected": current_status["hardware_connected"],
        "camera_active": current_status["camera_active"],
        "face_detected": current_status["face_detected"]
    })

@app.route('/api/logs')
@login_required
def get_logs():
    return jsonify(list(system_log))

@app.route('/api/override', methods=['POST'])
@login_required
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
@login_required
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

def start_background_server():
    # use_reloader=False is crucial for threading
    thread = threading.Thread(target=lambda: app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False), daemon=True)
    thread.start()
