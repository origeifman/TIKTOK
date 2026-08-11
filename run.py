"""AirControl launcher - this is the file you run.

    python run.py

It does nothing except start the app, so that the real code can live inside the
`aircontrol/` package (which keeps things tidy as the project grows).
"""

from aircontrol.app import main

if __name__ == "__main__":
    # Ctrl+C in the terminal should stop the app quietly, not print a scary
    # 20-line traceback.
    try:
        main()
    except KeyboardInterrupt:
        print("\n[run] Interrupted with Ctrl+C. Bye.")
