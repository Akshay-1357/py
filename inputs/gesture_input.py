
import cv2
import mediapipe as mp
import threading
import time
from config import *
from core.event_bus import event_bus
from ui.dashboard_server import update_camera_frame, update_dashboard_state 

class GestureInput:
    def __init__(self, state_machine):
        self.state_machine = state_machine
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self):
        print("[GESTURE] Initializing MediaPipe...", flush=True)
        mp_hands = mp.solutions.hands
        hands = mp_hands.Hands(
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7
        )
        mp_face = mp.solutions.face_detection
        face_detection = mp_face.FaceDetection(min_detection_confidence=0.5)
        mp_draw = mp.solutions.drawing_utils

        # Use CAP_DSHOW for Windows to direct access hardware
        print("[GESTURE] Opening Camera...", flush=True)
        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
        if not cap.isOpened():
             print("[GESTURE] ⚠️ Camera Failed to Open!", flush=True)
             # Try default backend if DSHOW fails
             cap = cv2.VideoCapture(0)
        
        last_event_time = 0
        COOLDOWN = 1.0

        print("[GESTURE] Camera Loop Starting...", flush=True)

        while self.running:
            try:
                ret, frame = cap.read()
                if not ret:
                    print("[GESTURE] ⚠️ Frame read failed", flush=True)
                    time.sleep(0.5)
                    continue

                frame = cv2.flip(frame, 1)
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

                # Face Detection
                face_results = face_detection.process(rgb)
                face_detected = bool(face_results.detections)
                self.state_machine.handle_face(face_detected)
                
                # Hand Detection
                hand_results = hands.process(rgb)
                event = None
                
                if hand_results.multi_hand_landmarks:
                    for hand_landmarks in hand_results.multi_hand_landmarks:
                        mp_draw.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)
                        
                        fingers = self._get_fingers(hand_landmarks)
                        
                        if all(fingers): 
                            event = EVENT_PALM_OPEN
                            cv2.putText(frame, "PALM: CONTROL", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                        elif not any(fingers): 
                            event = EVENT_FIST
                            cv2.putText(frame, "FIST", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
                        
                        if event:
                            now = time.time()
                            if now - last_event_time > COOLDOWN:
                                event_bus.put(event)
                                last_event_time = now
                                print(f"[GESTURE] Event: {event}", flush=True)
                
                if face_detected:
                    cv2.putText(frame, "FACE DETECTED", (10, 450), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)

                # Send frame to dashboard server
                update_camera_frame(frame)
                
                time.sleep(0.01) # Small sleep to prevent CPU hogging

            except Exception as e:
                print(f"[GESTURE] Error: {e}", flush=True)
                time.sleep(1)

        cap.release()
        print("[GESTURE] Camera Released", flush=True)

    def _get_fingers(self, hand):
        fingers = []
        # Thumb
        if hand.landmark[4].x < hand.landmark[3].x: 
            fingers.append(True)
        else:
            fingers.append(False)
        
        # Fingers
        tips = [8, 12, 16, 20]
        pips = [6, 10, 14, 18]
        for tip, pip in zip(tips, pips):
            if hand.landmark[tip].y < hand.landmark[pip].y:
                fingers.append(True)
            else:
                fingers.append(False)
        return fingers

    def stop(self):
        self.running = False
