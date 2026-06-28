# SearchBrave

A Flask chatbot that combines Azure OpenAI with the Brave Search API to answer questions using real-time web data. Two implementations are provided: one using explicit decision logic and one using Azure OpenAI's native function calling.

## Project Structure

```
SearchBrave/
├── main.py           # Explicit decision-based approach
├── tool_calling.py   # Azure OpenAI function calling approach
├── test.py           # Quick Brave Search test via LangChain
├── .env              # API keys and configuration (not committed)
└── requirements.txt  # Python dependencies
```

## Approaches

### `main.py` — Explicit Decision Logic
The model is first asked whether the query requires real-time information (`REALTIME` or `STATIC`). If real-time, Brave Search is called and the results are injected into the final prompt.

```
User Message → Classify (REALTIME/STATIC) → [Brave Search] → Generate Response
```

### `tool_calling.py` — Function Calling
The model decides autonomously whether to invoke the `brave_search` tool using OpenAI's native function/tool calling interface.

```
User Message + Tool Schema → Azure OpenAI → [Brave Search if needed] → Final Response
```

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure environment variables

Create a `.env` file in the project root:

```env
AZURE_OPENAI_API_KEY=your_azure_openai_key
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT=your_deployment_name
BRAVE_API_KEY=your_brave_search_api_key
```

### 3. Run the app

```bash
# Explicit decision approach
python main.py

# Function calling approach
python tool_calling.py
```

The server starts at `http://localhost:5000`.

## API Usage

**Endpoint:** `POST /chat`

**Request:**
```json
{ "message": "What is the latest news about AI?" }
```

**Response:**
```json
{ "reply": "Here is the latest information..." }
```

## Requirements

- Python 3.12+
- Azure OpenAI resource with a deployed model (e.g., `gpt-4o-mini`)
- [Brave Search API key](https://brave.com/search/api/)
