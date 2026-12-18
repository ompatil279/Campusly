# Campusly

Source snapshot of the Pact project collaboration marketplace. The FastAPI backend includes project requests, negotiation, messaging and PDF exports. The web directory currently contains only the icon asset. No finished web or mobile interface is included.

## Run locally

Use Python 3.12 and run these commands from the repository root in a virtual environment.

```sh
python -m pip install -r requirements.txt
python -m uvicorn server:app --host 127.0.0.1 --port 8000
```

Open http://localhost:8000/docs for the API. SQLite initializes pact.db from 001.sql at startup. Set DATABASE to override its path. For email delivery configure SMTP_HOST, SMTP_USER and SMTP_PASSWORD in the environment. Keep credentials and local data outside version control.

This is development code. Payment records do not transfer funds.
