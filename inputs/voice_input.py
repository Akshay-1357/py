
import speech_recognition as sr
import threading
import time
from config import *
from core.event_bus import event_bus
from ui.dashboard_server import update_dashboard_state 

class VoiceInput:
    def __init__(self):
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self):
        print("[VOICE] Initializing...", flush=True)
        recognizer = sr.Recognizer()
        recognizer.energy_threshold = 3000 # Set default to avoid silence blocking
        recognizer.dynamic_energy_threshold = True

        try:
            with sr.Microphone() as source:
                print("🎤 [VOICE] Calibrating (1s max)...", flush=True)
                # Short duration for calibration to prevent hanging
                recognizer.adjust_for_ambient_noise(source, duration=1) 
                print("✅ [VOICE] Calibration Done", flush=True)
        except Exception as e:
             print(f"⚠️ [VOICE] Calibration Error: {e}", flush=True)

        while self.running:
            try:
                update_dashboard_state(voice_status="Listening")
                
                with sr.Microphone() as source:
                    # Listen with shorter timeout to allow loop to check self.running
                    try:
                        audio = recognizer.listen(source, timeout=1, phrase_time_limit=3)
                    except sr.WaitTimeoutError:
                        continue 
                    
                    if not self.running: break

                    update_dashboard_state(voice_status="Processing")
                    try:
                        text = recognizer.recognize_google(audio).lower()
                        print(f"[VOICE] Heard: '{text}'", flush=True)

                        update_dashboard_state(voice_status="Speaking") 
                        
                        if "call" in text or "doctor" in text:
                            event_bus.put(EVENT_VOICE_CALL)
                        elif "emergency" in text or "help" in text:
                            event_bus.put(EVENT_VOICE_EMERGENCY)
                        elif "reset" in text or "stop" in text:
                            event_bus.put(EVENT_RESET)
                            
                    except sr.UnknownValueError:
                        pass
                    except sr.RequestError:
                        print(f"⚠️ [VOICE] API Error", flush=True)

            except Exception as e:
                print(f"⚠️ [VOICE] Loop Error: {e}", flush=True)
                time.sleep(1)

    def stop(self):
        self.running = False
