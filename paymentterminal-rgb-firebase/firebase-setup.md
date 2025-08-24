# Firebase Setup for Payment Terminal RGB

## 1. Create a Firebase Project
- Go to https://console.firebase.google.com/
- Click "Add project" and follow the steps.

## 2. Add a Realtime Database
- In your Firebase project, go to "Build" > "Realtime Database".
- Click "Create Database" and choose a location.
- Start in test mode (for development) or set rules as needed.

## 3. Get Service Account Credentials (for Python)
- Go to "Project Settings" > "Service Accounts".
- Click "Generate new private key" and download the JSON file.
- Save this file as `serviceAccountKey.json` in the same folder as `listener.py`.

## 4. Database Structure
The Python script will write to a path like `/ledState`:
```
{
  "ledState": "off" // or "pending", "paid", "cancelled"
}
```
You can change the path in the script if needed.

## 5. ESP Setup
- You will need the database URL (e.g. `https://your-project-id.firebaseio.com/`).
- You will need a database secret or set up authentication for your ESP device.
- For test/dev, you can use open rules:
```
{
  "rules": {
    ".read": true,
    ".write": true
  }
}
```
- For production, secure your database!

---

See the other files for Python and ESP code examples.
