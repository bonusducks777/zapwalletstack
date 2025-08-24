# Payment Terminal RGB Firebase Integration

This folder contains everything you need to:
- Run a Python script that listens for transaction state changes on your smart contract using web3.py
- Relay the LED state to Firebase Realtime Database
- Use an ESP32/ESP8266 with a Firebase library to read the LED state and control the RGB LED

## Folder Contents
- `firebase-setup.md`: Instructions for setting up Firebase for this project
- `listener.py`: Python script to monitor contract and update Firebase
- `esp-led.ino`: Example Arduino sketch for ESP to read LED state from Firebase

---

## Quick Start
1. Follow `firebase-setup.md` to create your Firebase project and get credentials.
2. Install Python dependencies (`web3`, `firebase-admin`).
3. Edit `listener.py` with your contract and Firebase details.
4. Run `listener.py` on your server/PC.
5. Flash `esp-led.ino` to your ESP device (with your WiFi and Firebase details).

---

See each file for more details and configuration steps.
