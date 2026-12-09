"""Start the dashboard:  python run.py   then open http://127.0.0.1:8000"""
import webbrowser
import threading

import uvicorn

if __name__ == "__main__":
    threading.Timer(1.5, lambda: webbrowser.open("http://127.0.0.1:8000")).start()
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=False)
