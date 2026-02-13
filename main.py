
import time
import threading
from config import *
from core.event_bus import event_bus
from core.state_machine import StateMachine
from core.timers import InactivityTimer
from inputs.gesture_input import GestureInput
from inputs.voice_input import VoiceInput
from inputs.voice_input import VoiceInput

from outputs.arduino_output import ArduinoOutput
from outputs.dashboard_output import DashboardOutput
from outputs.whatsapp_output import WhatsAppOutput # New import
from ui.dashboard_server import start_background_server

def main():
    print("🚀 System Starting...", flush=True)

    # 1. Start UI Server
    start_background_server()
    print("✅ Dashboard Server Started", flush=True)

    # 2. Initialize Outputs
    arduino = ArduinoOutput()
    dashboard = DashboardOutput()
    whatsapp = WhatsAppOutput() # Init Whatsapp
    
    # 3. Initialize Core Logic
    timer = InactivityTimer(event_bus)
    state_machine = StateMachine(arduino, dashboard, timer, whatsapp) # Pass to SM

    # 4. Initialize Inputs
    # They start their own threads upon init
    gesture = None
    voice = None
    
    try:
        print("[INIT] Starting GestureInput...", flush=True)
        gesture = GestureInput(state_machine) 
        time.sleep(1) # Delay between hardware init
        
        print("[INIT] Starting VoiceInput...", flush=True)
        voice = VoiceInput()
        time.sleep(1)
        
        print("✅ Inputs Initialized", flush=True)
    except Exception as e:
        print(f"❌ Input Init Failed: {e}", flush=True)

    print("✅ System READY. Loop running at ~10 FPS.", flush=True)
    
    loop_count = 0
    try:
        while True:
            loop_count += 1
            if loop_count % 100 == 0:
                print(f"[DEBUG] Main loop heartbeat {loop_count}", flush=True)
            
            # 1. Collect Events
            event = event_bus.get()
            
            # 2. Process Timer
            timer.check()
            
            # 3. Process State Machine
            while event:
                print(f"[MAIN] Processing Event: {event}", flush=True)
                state_machine.process_event(event)
                event = event_bus.get() 
            
            # Sleep to maintain loop rate
            time.sleep(0.1)

    except KeyboardInterrupt:
        print("\n🛑 System Stopping...", flush=True)
    except Exception as e:
        import traceback
        print(f"\n❌ CRITICAL CRASH: {e}", flush=True)
        traceback.print_exc()
    finally:
        if gesture: gesture.stop()
        if voice: voice.stop()

        print("✅ Shutdown Complete", flush=True)

if __name__ == "__main__":
    main()