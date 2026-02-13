
import pyaudio
import numpy as np
import threading
import time
from config import *
from core.event_bus import event_bus

class ClapInput:
    def __init__(self):
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self):
        print("[CLAP] Initializing...", flush=True)
        CHUNK = 1024
        FORMAT = pyaudio.paInt16
        CHANNELS = 1
        RATE = 44100
        THRESHOLD = 4000 # Increased to avoid noise floor issues
        
        p = pyaudio.PyAudio()
        stream = None

        try:
            stream = p.open(format=FORMAT,
                            channels=CHANNELS,
                            rate=RATE,
                            input=True,
                            frames_per_buffer=CHUNK)
            print("✅ [CLAP] Listening", flush=True)
        except OSError as e:
            print(f"⚠️ [CLAP] Mic Busy/Error: {e} (VoiceInput might be using it)", flush=True)
            return
        except Exception as e:
            print(f"⚠️ [CLAP] Mic Access Error: {e}", flush=True)
            return

        last_clap_time = 0
        clap_count = 0 
        DOUBLE_CLAP_WINDOW = 1.0 
        loop_iter = 0

        while self.running:
            try:
                loop_iter += 1
                if loop_iter % 50 == 0:
                    # Minor debug to see if thread is alive
                    pass
                
                data = stream.read(CHUNK, exception_on_overflow=False)
                audio_data = np.frombuffer(data, dtype=np.int16)
                
                # Check peak amplitude
                peak = np.max(np.abs(audio_data))

                if peak > THRESHOLD:
                    now = time.time()
                    if now - last_clap_time > 0.15: # Debounce
                        # print(f"[CLAP] Detected (Peak: {peak})", flush=True)
                        
                        if now - last_clap_time < DOUBLE_CLAP_WINDOW:
                            clap_count += 1
                        else:
                            clap_count = 1
                        
                        last_clap_time = now

                        if clap_count == 2:
                            print("👏👏 [CLAP] Double Clap Detected!", flush=True)
                            event_bus.put(EVENT_DOUBLE_CLAP)
                            clap_count = 0 
                            # Wait to avoid triggering again immediately
                            time.sleep(0.5) 
            except Exception as e:
                # print(f"[CLAP] Error: {e}")
                time.sleep(0.1)

        if stream:
            stream.stop_stream()
            stream.close()
        p.terminate()

    def stop(self):
        self.running = False
