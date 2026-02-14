# User Guide - Sterile Room Interface

This system provides a multi-modal contactless interface using hand gestures, voice commands, and sound detection to control hardware states in a sterile environment.

## 1. Operating States
The system follows a strict state machine to ensure safety and sterile interaction:
- **SYSTEM OFF**: Idle state. Only a double-clap wakes the system.
- **STERILE READY**: Waiting state. Indicated by a **White LED**.
- **CONTROL MODE**: Active operation state. Indicated by a **Yellow LED**.
- **CALLING STAFF**: Temporary 3-second state. Triggers a **WhatsApp alert**.
- **EMERGENCY**: Critical alarm state. Triggers a constant **Buzzer**.

## 2. Interaction Controls

| Action | Input Required | Effect |
| :--- | :--- | :--- |
| **Wake Up** | **Double Clap** | `OFF` → `READY` |
| **Start Control** | **Open Palm** (Hand) | `READY` → `CONTROL` |
| **Stop Control** | **Fist** (Hand) | `CONTROL` → `READY` |
| **Call Staff** | Voice: **"Call Nurse"** | `ANY` → `CALL` (WhatsApp Sent) |
| **Emergency** | Voice: **"Emergency"** | `ANY` → `EMERGENCY` (Buzzer ON) |
| **Reset/Turn Off**| Voice: **"Reset"** | `ANY` → `OFF` |

## 3. Hardware Indicators (Arduino)
- **OLED Display**: Shows centered live status and state labels.
- **White LED (D8)**: `READY` Status.
- **Yellow LED (D9)**: `CONTROL` Status.
- **Buzzer (D10)**: `EMERGENCY` or `CALLING` notification.
- **Clap Sensor (D2)**: Refined with **200ms echo suppression** to prevent false triggers.

## 4. Smart Features
- **Inactivity Timeout**: Automatically returns to `READY` after 10s of no hand detection in `CONTROL` mode.
- **WhatsApp Integration**: Sends an automated alert to the nurse's phone when triggered.
- **Web Dashboard**: Provides a live camera feed and state change log at `http://localhost:5000`.

## 5. Maintenance Tips
- **Clap Timing**: Perform claps approximately 0.5s apart for best results.
- **Voice Calibration**: Stay quiet for 1 second during the initial "System Ready" sequence for optimal microphone sensitivity.
- **Sensitivity**: If the sensor triggers falsely, turn the blue potentiometer **anticlockwise** until it only reacts to loud claps close by.
