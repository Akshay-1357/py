import serial
import time
import threading

class ArduinoController:
    def __init__(self, port):
        self.port = port
        self.baud = 9600
        self.connection = None
        self.last_sent_time = 0
        self.last_command = None
        self.lock = threading.Lock()
        
        self.connect()

    def connect(self):
        """Attempts to connect to the Arduino."""
        try:
            if self.connection and self.connection.is_open:
                self.connection.close()
            
            self.connection = serial.Serial(self.port, self.baud, timeout=1)
            time.sleep(2)  # Wait for Arduino reset
            print(f"✅ Arduino Connected on {self.port}")
        except Exception as e:
            print(f"⚠️ Arduino connection failed: {e}")
            self.connection = None

    def send(self, command):
        """Sends a single character command to Arduino safely."""
        with self.lock:
            current_time = time.time()
            
            # Debounce: limit same command to once every 0.5s
            if command == self.last_command and (current_time - self.last_sent_time) < 0.5:
                return

            try:
                if not self.connection or not self.connection.is_open:
                    self.connect()
                
                if self.connection and self.connection.is_open:
                    self.connection.write(command.encode())
                    self.last_command = command
                    self.last_sent_time = current_time
                    # print(f"[ARDUINO] Sent: {command}") # Optional debug print
                else:
                    # Fail silently or log if needed, avoid crash
                    pass 
            except Exception as e:
                print(f"⚠️ Arduino send failed: {e}")
                self.connection = None  # Force reconnect next time
