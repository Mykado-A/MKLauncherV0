import os
import secrets
import threading
import urllib.parse
from dotenv import load_dotenv
from typing import override
from http.server import BaseHTTPRequestHandler, HTTPServer

REDIRECT_HOST = "localhost"
REDIRECT_PORT = 8080
REDIRECT_URI = f"http://{REDIRECT_HOST}:{REDIRECT_PORT}"

load_dotenv()

class _CallbackHandler(BaseHTTPRequestHandler):
    """Handles the result of the connection request.

    Attributes:
        expected_state (str): safe token that gets sent back by Microsoft.
        result (dict): result of the connection request, either the code, or an error code.
        done: state of the connection request, set if done, not set if not.
    """

    expected_state: str = ""
    result: dict = {}
    done = threading.Event()

    def do_GET(self):
        """Handles GET requests."""
        parsed = urllib.parse.urlparse(self.path) # Parses the requested url.
        params = urllib.parse.parse_qs(parsed.query) # Parses the url with the query parameters.

        if params.get("state", [""])[0] != self.expected_state:
            _CallbackHandler.result = {"error": "state_mismatch"} # Error if safe token is not same.
        elif "error" in params:
            _CallbackHandler.result = {
                "error": params["error"][0],
                "description": params.get("error_description", [""])[0],
            }
        elif "code" in params:
            _CallbackHandler.result = {"code": params["code"][0]} # Auth code!
        else:
            _CallbackHandler.result = {"error": "no_code"} # In case it doesn't send back anything (it shouldn't).

        body = (
            "<html><body><h2>Finished connecting</h2>"
            "<p>You can close this window and come back to the launcher.</p>"
            "</body></html>"
        ).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        _CallbackHandler.done.set()

    @override
    def log_message(self, format, *args):
        pass  # Will write someting when I look up how to format this stuff


def build_auth_url(client_id: str, state: str) -> str:
    """Builds the authorization URL.

    Args:
        client_id (str): Client Identifier.
        state (str): Safe token.

    Returns:
        String of the auth URL.
    """
    params = {
        "client_id": client_id,
        "response_type": "code",
        "redirect_uri": REDIRECT_URI,
        "scope": "XboxLive.signin offline_access",
        "state": state,
        "prompt": "select_account",
    }
    base = "https://login.microsoftonline.com/consumers/oauth2/v2.0/authorize"
    return f"{base}?{urllib.parse.urlencode(params)}"


def wait_for_auth_code(client_id: str, timeout: float = 300.0) -> str:
    """Starts localhost, waits for redirection and sends back auth code.

    Args:
        client_id (str): Client Identifier.
        timeout (float): Timeout in seconds.

    Returns:
        String of the auth code.

    Raises:
        TimeoutError: if timeout is reached.
        RuntimeError: if other error occurs.
    """

    state = secrets.token_urlsafe(32) # Safe token gen.
    _CallbackHandler.expected_state = state
    _CallbackHandler.result = {}
    _CallbackHandler.done = threading.Event()

    server = HTTPServer((REDIRECT_HOST, REDIRECT_PORT), _CallbackHandler) # Localhost startup.
    server.timeout = timeout

    thread = threading.Thread(target=server.handle_request, daemon=True) # Thread that listens to HTTP request.
    thread.start()

    import webbrowser # Only imports here so that we only import it if we need auth code.
    webbrowser.open(build_auth_url(client_id, state))

    if not _CallbackHandler.done.wait(timeout):
        server.server_close()
        raise TimeoutError("No answer from Microsoft. Try again.")

    # Closes both localhost and the daemon thread safely.
    thread.join(timeout=5)
    server.server_close()

    result = _CallbackHandler.result
    if "error" in result:
        raise RuntimeError(f"Connection failure : {result}")
    return result["code"]

# Tests :
print(wait_for_auth_code(os.getenv("AZURE_CLIENT_ID")))