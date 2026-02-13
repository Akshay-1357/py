import serial
import threading
import queue
import time
from config import SERIAL_PORT, SERIAL_BAUD

class ArduinoOutput:
    def __init__(self):
        """
        Manages high-reliability serial communication with Arduino.
        Includes a writer queue for outgoing commands and a background 
        reader thread for hardware events (like CLAP).
        """
        self._queue = queue.Queue()
        self._ser = None
        self._ser_lock = threading.Lock()
        
        # Start background threads for bidirectional communication
        self._writer_thread = threading.Thread(target=self._writer_worker, daemon=True)
        self._reader_thread = threading.Thread(target=self._reader_worker, daemon=True)
        
        self._writer_thread.start()
        self._reader_thread.start()

    def send(self, command_char):
        """Queue a single character command ('W', 'S', 'C', 'E', 'R') to be sent."""
        self._queue.put(command_char)

    def _get_serial(self):
        """Thread-safe way to get or reconnect the serial port."""
        with self._ser_lock:
            if self._ser is None or not self._ser.is_open:
                try:
                    # Non-blocking timeout for reading
                    self._ser = serial.Serial(SERIAL_PORT, SERIAL_BAUD, timeout=0.1)
                    time.sleep(2)  # Wait for Arduino reset after connection
                    print(f"✅ Arduino Connected on {SERIAL_PORT}")
                except Exception as e:
                    # Suppress repeated connection warnings to avoid log spam
                    self._ser = None
            return self._ser

    def _writer_worker(self):
        """Thread worker that pulls commands from the queue and sends them via Serial."""
        while True:
            ser = self._get_serial()
            if ser is None:
                time.sleep(2) # Retry connection after delay
                continue

            try:
                # Get command from internal queue
                try:
                    cmd = self._queue.get(timeout=1) # Wake up every 1s to check connection health
                    if cmd:
                        ser.write(cmd.encode())
                        print(f"[ARDUINO] Sent: {cmd}")
                except queue.Empty:
                    pass
            except Exception as e:
                print(f"⚠️ Arduino write failed: {e}")
                self._handle_disconnect()

    def _reader_worker(self):
        """Thread worker that listens for incoming hardware signals (CLAP)."""
        from core.event_bus import event_bus
        from config import EVENT_DOUBLE_CLAP

        while True:
            ser = self._get_serial()
            if ser is None:
                time.sleep(2)
                continue

            try:
                # Non-blocking check for available data
                if ser.in_waiting > 0:
                    line = ser.readline().decode('utf-8', errors='ignore').strip()
                    if line:
                        print(f"[ARDUINO] Received: {line}")
                        if line == "CLAP":
                            print(f"[ARDUINO] Physical clap detected! Feeding {EVENT_DOUBLE_CLAP}")
                            event_bus.put(EVENT_DOUBLE_CLAP)
                else:
                    time.sleep(0.05) # Maintain loop responsiveness without CPU load
            except Exception as e:
                # Errors here are handled via shared reconnect logic
                time.sleep(1)

    def _handle_disconnect(self):
        """Close current connection to force a reconnect attempt."""
        with self._ser_lock:
            if self._ser:
                try:
                    self._ser.close()
                except:
                    pass
            self._ser = None
