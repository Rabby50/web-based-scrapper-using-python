import os, threading, webbrowser
import uvicorn
from dotenv import load_dotenv

load_dotenv()
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))

if __name__ == "__main__":
    from server.main import app
    threading.Timer(1.5, lambda: webbrowser.open(f"http://{HOST}:{PORT}")).start()
    # NOTE: reload=True dio na. Windows-e Playwright-er sathe shomossha kore.
    uvicorn.run(app, host=HOST, port=PORT)
