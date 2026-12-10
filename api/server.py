import base64
import binascii
import hmac
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

VALID_USER = os.getenv("API_USER", "admin")
VALID_PASS = os.getenv("API_PASSWORD", "password123")
DATA_FILE = Path("Data/sms_records.json")

transactions_list: list[dict] = [
    {
        "id": 1,
        "type": "received",
        "amount": 2000.0,
        "sender": "Jane Smith",
        "receiver": "me",
        "timestamp": "2024-05-10 16:30:51",
        "body": "You have received 2000 RWF from Jane Smith (*********013) on your mobile money account at 2024-05-10 16:30:51.",
    }
]
transactions_dict: dict[int, dict] = {1: transactions_list[0]}


def load_data() -> None:
    global transactions_list, transactions_dict
    if DATA_FILE.exists():
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            transactions_list = json.load(f)
        transactions_dict = {int(item["id"]): item for item in transactions_list}


def save_data() -> None:
    if DATA_FILE.parent.exists():
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(transactions_list, f, indent=2, ensure_ascii=False)


def check_auth(handler: BaseHTTPRequestHandler) -> bool:
    auth_header = handler.headers.get("Authorization", "")
    if not auth_header.startswith("Basic "):
        return False
    try:
        encoded = auth_header.split(" ", 1)[1].strip()
        decoded = base64.b64decode(encoded, validate=True).decode("utf-8")
        username, password = decoded.split(":", 1)
        return (
            hmac.compare_digest(username, VALID_USER)
            and hmac.compare_digest(password, VALID_PASS)
        )
    except (ValueError, UnicodeDecodeError, binascii.Error):
        return False


class MoMoAPIHandler(BaseHTTPRequestHandler):
    def _send_json(self, status_code: int, payload: dict | list, extra_headers: dict | None = None) -> None:
        body = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _authenticate(self) -> bool:
        if not check_auth(self):
            self._send_json(
                401,
                {"error": "Unauthorized", "message": "Invalid or missing Basic Authentication credentials."},
                extra_headers={"WWW-Authenticate": 'Basic realm="MoMo SMS API"'},
            )
            return False
        return True

    def _parse_route(self) -> tuple[str, int | None]:
        clean_path = urlparse(self.path).path.rstrip("/")
        parts = [p for p in clean_path.split("/") if p]
        if len(parts) == 1 and parts[0] == "transactions":
            return "collection", None
        if len(parts) == 2 and parts[0] == "transactions" and parts[1].isdigit():
            return "item", int(parts[1])
        return "not_found", None

    def _read_json_body(self) -> dict | None:
        content_length = int(self.headers.get("Content-Length", 0))
        if content_length == 0:
            return None
        try:
            data = json.loads(self.rfile.read(content_length).decode("utf-8"))
            return data if isinstance(data, dict) else None
        except (json.JSONDecodeError, UnicodeDecodeError):
            return None

    def do_GET(self) -> None:
        if not self._authenticate():
            return
        route, tx_id = self._parse_route()
        if route == "collection":
            self._send_json(200, transactions_list)
        elif route == "item":
            record = transactions_dict.get(tx_id)
            if record is None:
                self._send_json(404, {"error": "Not Found", "message": f"Transaction {tx_id} not found."})
            else:
                self._send_json(200, record)
        else:
            self._send_json(404, {"error": "Not Found", "message": "Endpoint not found."})

    def do_POST(self) -> None:
        if not self._authenticate():
            return
        route, _ = self._parse_route()
        if route != "collection":
            self._send_json(404, {"error": "Not Found", "message": "Use POST /transactions."})
            return

        payload = self._read_json_body()
        if payload is None:
            self._send_json(400, {"error": "Bad Request", "message": "Invalid or empty JSON body."})
            return

        required = ("type", "amount", "sender", "receiver", "timestamp")
        missing = [k for k in required if k not in payload]
        if missing:
            self._send_json(400, {"error": "Bad Request", "message": f"Missing fields: {', '.join(missing)}"})
            return

        new_id = max(transactions_dict.keys(), default=0) + 1
        new_record = {
            "id": new_id,
            "type": str(payload["type"]),
            "amount": float(payload["amount"]),
            "sender": str(payload["sender"]),
            "receiver": str(payload["receiver"]),
            "timestamp": str(payload["timestamp"]),
            "body": str(payload.get("body", "")),
        }
        transactions_list.append(new_record)
        transactions_dict[new_id] = new_record
        save_data()
        self._send_json(201, new_record)

    def do_PUT(self) -> None:
        if not self._authenticate():
            return
        route, tx_id = self._parse_route()
        if route != "item":
            self._send_json(404, {"error": "Not Found", "message": "Valid transaction ID required."})
            return

        existing = transactions_dict.get(tx_id)
        if existing is None:
            self._send_json(404, {"error": "Not Found", "message": f"Transaction {tx_id} not found."})
            return

        payload = self._read_json_body()
        if payload is None:
            self._send_json(400, {"error": "Bad Request", "message": "Invalid or empty JSON body."})
            return

        for key in ("type", "amount", "sender", "receiver", "timestamp", "body"):
            if key in payload:
                existing[key] = float(payload[key]) if key == "amount" else str(payload[key])

        save_data()
        self._send_json(200, existing)

    def do_DELETE(self) -> None:
        if not self._authenticate():
            return
        route, tx_id = self._parse_route()
        if route != "item":
            self._send_json(404, {"error": "Not Found", "message": "Valid transaction ID required."})
            return

        existing = transactions_dict.pop(tx_id, None)
        if existing is None:
            self._send_json(404, {"error": "Not Found", "message": f"Transaction {tx_id} not found."})
            return

        transactions_list[:] = [item for item in transactions_list if int(item["id"]) != tx_id]
        save_data()
        self._send_json(200, {"message": f"Transaction {tx_id} deleted successfully"})


if __name__ == "__main__":
    load_data()
    server = ThreadingHTTPServer(("127.0.0.1", 8000), MoMoAPIHandler)
    print("MoMo SMS REST API running on http://127.0.0.1:8000 ...")
    server.serve_forever()
