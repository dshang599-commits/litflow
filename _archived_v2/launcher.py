"""LitFlow launcher — packaged entry point that starts Streamlit and opens browser."""
import os
import sys
import subprocess
import threading
import webbrowser
import time


def open_browser(port: int):
    time.sleep(3)
    webbrowser.open(f"http://localhost:{port}")


def main():
    port = 8501

    # Check port availability
    import socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    while True:
        result = sock.connect_ex(('127.0.0.1', port))
        if result != 0:
            break
        port += 1
    sock.close()

    # Determine app directory (works both in dev and PyInstaller bundle)
    if getattr(sys, 'frozen', False):
        app_dir = sys._MEIPASS
    else:
        app_dir = os.path.dirname(os.path.abspath(__file__))

    app_path = os.path.join(app_dir, 'app.py')

    threading.Thread(target=open_browser, args=(port,), daemon=True).start()

    # Run streamlit
    args = [
        sys.executable, '-m', 'streamlit', 'run', app_path,
        '--server.port', str(port),
        '--server.headless', 'true',
        '--browser.serverAddress', 'localhost',
        '--server.enableCORS', 'false',
        '--server.enableXsrfProtection', 'false',
    ]
    subprocess.run(args)


if __name__ == '__main__':
    main()
