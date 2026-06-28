import os
from flask import Flask, request, jsonify
import requests
from dotenv import load_dotenv

# Load API keys and Azure config
load_dotenv()

AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")  # e.g., https://your-resource-name.openai.azure.com
AZURE_OPENAI_DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT")  # Your custom deployment name
AZURE_OPENAI_API_VERSION = "2024-12-01-preview"

BRAVE_API_KEY = os.getenv("BRAVE_API_KEY")

app = Flask(__name__)


def brave_search(query):
    headers = {
        "Accept": "application/json",
        "X-Subscription-Token": BRAVE_API_KEY
    }
    params = {"q": query, "count": 3}
    response = requests.get("https://api.search.brave.com/res/v1/web/search", headers=headers, params=params)
    if response.status_code == 200:
        results = response.json().get("web", {}).get("results", [])
        return "\n\n".join(
            [f"{item['title']} - {item['url']}" for item in results]) if results else "No recent data found."
    return "Brave search failed."


def azure_chat_completion(messages):
    url = f"{AZURE_OPENAI_ENDPOINT}/openai/deployments/{AZURE_OPENAI_DEPLOYMENT}/chat/completions?api-version={AZURE_OPENAI_API_VERSION}"
    headers = {
        "Content-Type": "application/json",
        "api-key": AZURE_OPENAI_API_KEY
    }
    payload = {
        "messages": messages,
        "temperature": 0.0
    }
    response = requests.post(url, headers=headers, json=payload)
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"].strip()


def decide_query_type(user_message):
    system_msg = {"role": "system",
                  "content": "You're an assistant that determines if a question needs real-time info."}
    user_msg = {"role": "user",
                "content": f'Does the following question need current info? Respond only "REALTIME" or "STATIC":\n\n{user_message}'}
    result = azure_chat_completion([system_msg, user_msg])
    return result


def generate_final_response(user_message, context=None):
    prompt = f"{user_message}" if context is None else f"User asked: {user_message}\n\nReal-time info:\n{context}\n\nAnswer the question using this info:"
    messages = [{"role": "user", "content": prompt}]
    return azure_chat_completion(messages)


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json()
    user_message = data.get("message", "")

    if not user_message:
        return jsonify({"error": "Missing 'message' in request."}), 400

    query_type = decide_query_type(user_message)

    if query_type.strip().upper() == "REALTIME":
        context = brave_search(user_message)
        reply = generate_final_response(user_message, context)
    else:
        reply = generate_final_response(user_message)

    return jsonify({"reply": reply})


if __name__ == "__main__":
    app.run(debug=True)
