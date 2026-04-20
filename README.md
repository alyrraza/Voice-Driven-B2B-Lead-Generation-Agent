# Voice-Driven B2B Lead Generation Agent

A voice-first agent that collects B2B lead targets (business/industry names) and an email address via real-time audio, confirms the email, and forwards the lead data to a webhook for downstream processing.

## Project structure

- `agent.py` — main agent implementation and entrypoint. Uses LiveKit agent SDKs and plugins to run a realtime voice-driven session.
- `prompts.py` — prompt templates and session instructions used by the agent.
- `requirements.txt` — Python dependencies.
- `test.py` — small script to test webhook calls locally.
- `.env` — environment variables (NOT committed; add your own values).

## Stack & components

- Python 3.10+ (recommended)
- livekit-agents and livekit plugins (Google/Tavus, noise-cancellation)
- aiohttp and requests for webhook/network calls
- python-dotenv for environment variable loading

## Prerequisites

- Install Python 3.10 or newer
- A terminal (PowerShell on Windows recommended)
- Credentials / API keys for any services used (Google, Tavus, LiveKit, webhook URL)

## Setup (Windows / PowerShell)

1. Clone the repo (or create a new folder for the project).
2. Create a virtual environment and activate it:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

3. Install dependencies:

```powershell
pip install --upgrade pip
pip install -r requirements.txt
```

4. Create a `.env` file in the project root with the variables the project expects. Do NOT commit real keys. Example keys expected (fill values):

```
GOOGLE_API_KEY=your_google_api_key
WEBHOOK_URL=https://your-webhook-url.example/path
PERSONA_ID=...
REPLICA_ID=...
TAVUS_API_KEY=...
LIVEKIT_URL=...
LIVEKIT_API_KEY=...
LIVEKIT_API_SECRET=...
```

5. Confirm `WEBHOOK_URL` is reachable by the agent (used by `submit_to_webhook`).

## Running the agent

Run the main script:

```powershell
python agent.py
```

The agent boots an interactive realtime session using LiveKit. The code's `entrypoint` function wires up the LLM avatar and the `LeadAgent` implementation.

## Testing the webhook flow

You can use `test.py` to POST a sample payload to your webhook endpoint (update the URL in `test.py` or set `WEBHOOK_URL` accordingly):

```powershell
python test.py
```

## How the agent works (brief)

- `LeadAgent` (in `agent.py`) prompts the user for industry names, extracts and normalizes them (`extract_industries`), asks for an email, spells it back for confirmation, and then calls `submit_to_webhook`.
- `submit_to_webhook` posts the data to the `WEBHOOK_URL` (asynchronously) and then disconnects the session.
