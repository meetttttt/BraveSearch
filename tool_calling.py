import os
from flask import Flask, request, jsonify
import requests
from dotenv import load_dotenv

load_dotenv()

AZURE_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
AZURE_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
AZURE_DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT")
AZURE_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")
BRAVE_API_KEY = os.getenv("BRAVE_API_KEY")

app = Flask(__name__)


# Define the Brave Search tool/function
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
    return "Brave Search failed."


# Function spec as per OpenAI's function calling schema
function_schema = [
    {
        "name": "brave_search",
        "description": "Searches the web using Brave Search engine",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query to find up-to-date information"
                }
            },
            "required": ["query"]
        }
    }
]


def chat_with_function_calling(user_input):
    headers = {
        "api-key": AZURE_API_KEY,
        "Content-Type": "application/json"
    }

    url = f"{AZURE_ENDPOINT}openai/deployments/{AZURE_DEPLOYMENT}/chat/completions?api-version={AZURE_API_VERSION}"

    initial_payload = {
        "messages": [{"role": "user", "content": user_input}],
        "tools": [{"type": "function", "function": fn} for fn in function_schema],
        "tool_choice": "auto"
    }

    # Step 1: Initial call, see if model wants to use a function
    res = requests.post(url, headers=headers, json=initial_payload)
    res.raise_for_status()
    response_json = res.json()
    choice = response_json['choices'][0]

    if choice['finish_reason'] == "tool_calls":
        tool_call = choice['message']['tool_calls'][0]
        function_name = tool_call['function']['name']
        function_args = eval(tool_call['function']['arguments'])

        if function_name == "brave_search":
            search_result = brave_search(function_args['query'])

            # Step 2: Send tool result back to model
            tool_payload = {
                "messages": [
                    {"role": "user", "content": user_input},
                    {
                        "role": "assistant",
                        "tool_calls": [tool_call]
                    },
                    {
                        "role": "tool",
                        "tool_call_id": tool_call['id'],
                        "name": function_name,
                        "content": search_result
                    }
                ],
                "tool_choice": "none"
            }

            # Step 3: Final call with context
            final_res = requests.post(url, headers=headers, json=tool_payload)
            final_res.raise_for_status()
            return final_res.json()['choices'][0]['message']['content']

    # No function used; return regular model response
    return choice['message']['content']


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json()
    user_input = data.get("message", "")

    if not user_input:
        return jsonify({"error": "Missing 'message' field"}), 400

    try:
        reply = chat_with_function_calling(user_input)
        return jsonify({"reply": reply})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True)
