# whatsapp_bot_groq_sdk.py

import os
from flask import Flask, request, jsonify
from dotenv import load_dotenv
from groq import Groq
import requests

# ------------------- Load Environment Variables -------------------
load_dotenv()
ACCESS_TOKEN = os.getenv("WHATSAPP_TOKEN")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID")
VERIFY_TOKEN = os.getenv("verify_token")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")  # Ensure this is set in .env

# ------------------- Sample Property Context -------------------
context = """
1. 2BHK semi-furnished flat near World Trade Center, rent ₹28,000/month.
2. 3BHK luxury apartment near EON IT Park, sale price ₹1.2 Cr.
3. 1BHK budget flat near Kharadi bypass, rent ₹15,000/month.
"""

# ------------------- Initialize Groq Client -------------------
client = Groq(api_key=GROQ_API_KEY)

# ------------------- Flask App -------------------
app = Flask(__name__)

def call_groq_sdk(prompt: str) -> str:
    """Generate text using Groq SDK"""
    try:
        completion = client.chat.completions.create(
            model="openai/gpt-oss-20b",  # Replace with your Groq-supported model
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_completion_tokens=1024,  # adjust as needed
            top_p=1,
            reasoning_effort="medium",
            stream=False  # streaming can be True, but here we collect full output
        )

        # Extract text from completion
        text = ""
        for choice in completion.choices:
            text += choice.message.content
        return text.strip()

    except Exception as e:
        print("Error calling Groq SDK:", e)
        return "Sorry, something went wrong while processing your request."

def process(input_text: str) -> str:
    """Prepare prompt and get response"""
    prompt = f"""
You are a helpful real estate assistant for a housing company in Kharadi, Pune.
The company specializes in selling and renting flats and properties.

Context about available properties:
{context}

Customer question: {input_text}

Answer clearly, concisely, and professionally. 
If the question is outside Kharadi real estate, politely say:
"I'm specialized only in real estate for Kharadi, Pune properties. Please ask me something related."
"""
    return call_groq_sdk(prompt)


def send_message(to: str, message: str) -> dict:
    """Send WhatsApp message via WhatsApp Cloud API"""
    
    url = f"https://graph.facebook.com/v20.0/{PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    data = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": message}
    }
    response = requests.post(url, headers=headers, json=data)
    print("Reply status:", response.json())
    return response.json()

# ------------------- Webhook Routes -------------------
@app.route("/webhook", methods=["GET"])
def verify():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")
    if mode and token == VERIFY_TOKEN:
        return challenge, 200
    return "Verification failed", 403

@app.route("/webhook", methods=["POST"])
def webhook():
    from flask import request
    data = request.get_json()
    if data and "entry" in data:
        for entry in data["entry"]:
            for change in entry.get("changes", []):
                messages = change.get("value", {}).get("messages", [])
                for message in messages:
                    sender = message.get("from")
                    text = message.get("text", {}).get("body", "")
                    response_text = process(text)
                    send_message(sender, response_text)
    return jsonify({"status": "ok"})

# ------------------- Run App -------------------
if __name__ == "__main__":
    print("Starting Flask app on port 8000...")
    app.run(port=8000, debug=True)