import requests
import json
import time

url = "http://127.0.0.1:8000/chat/"
headers = {"Content-Type": "application/json"}

def send_message(message, session_id):
    payload = {"message": message, "session_id": session_id}
    try:
        response = requests.post(url, json=payload, headers=headers)
        print(f"Session: {session_id} | Message: {message}")
        print(f"Response: {response.json().get('response', 'Error')}\n")
    except Exception as e:
        print(f"Error: {e}")

print("--- Testing Memory ---")
# Session 1: Teach name
send_message("Hi, my name is Ahmed.", "session_1")
time.sleep(1)
# Session 1: Ask name (should remember)
send_message("What is my name?", "session_1")
time.sleep(1)
# Session 2: Ask name (should NOT know)
send_message("What is my name?", "session_2")
