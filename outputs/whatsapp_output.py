
import pywhatkit
import threading
import time
from config import EVENT_VOICE_CALL
from core.event_bus import event_bus

class WhatsAppOutput:
    def __init__(self):
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        self.nurse_number = "+919500505066"

    def _run(self):
        print("[WHATSAPP] Service Started", flush=True)
        while self.running:
            # Simple check loop for events from bus? 
            # Actually, main.py consumes events. 
            # I should expose a method to trigger send, or have main.py call it.
            # But the request is "when nurse call command run".
            # The State Machine handles transitions. 
            # I should probably hook this into the State Machine output logic 
            # OR have this module listen to the bus?
            # Main.py drains the bus. So this module essentially needs to be triggered by StateMachine 
            # OR main.py needs to pass the event to shared listeners.
            # Current architecture: Main loop gets event -> State Machine.
            # State Machine -> Outputs.
            # So I should add this to State Machine or Main.
            
            # Let's start with a queue-based trigger to be thread-safe/non-blocking
            time.sleep(1)

    def send_help_message(self):
        """Triggers the message in a separate thread to avoid blocking"""
        threading.Thread(target=self._send, daemon=True).start()

    def _send(self):
        try:
            print(f"---------[WHATSAPP] SENDING MSG TO {self.nurse_number}---------", flush=True)
            # wait_time=10 means it will wait 10s before closing tab? 
            # tab_close=True resets it.
            # sendwhatmsg_instantly(phone_no, message, wait_time=15, tab_close=True, close_time=3)
            pywhatkit.sendwhatmsg_instantly(
                self.nurse_number, 
                "🚨 NURSE CALL: Patient requires assistance! (Auto-Generated)", 
                wait_time=10,
                tab_close=True,
                close_time=3
            )
            print("[WHATSAPP] Message Sent", flush=True)
        except Exception as e:
            print(f"⚠️ [WHATSAPP] Failed: {e}", flush=True)

    def stop(self):
        self.running = False
