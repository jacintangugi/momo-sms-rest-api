
import base64
import binascii
import hmac
import json
import math
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

# API configuration
VALID_USER = os.getenv("API_USER", "admin")
VALID_PASS = os.getenv("API_PASSWORD", "password123")

# Locate the dataset relative to the project folder
PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = PROJECT_DIR / "Data" / "sms_records.json"

transactions_list = []
transactions_dict = {}


def load_data():
    """Load MoMo SMS transaction records from the JSON dataset."""
    global transactions_list, transactions_dict

    if not DATA_FILE.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_FILE}")

    with open(DATA_FILE, "r", encoding="utf-8") as file:
        records = json.load(file)

    if not isinstance(records, list):
        raise ValueError("The dataset must contain a JSON list.")

    transactions_list = records
    transactions_dict = {int(item["id"]): item for item in records}


def save_data():
    """Save transaction changes to the JSON dataset."""
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)

    temporary_file = DATA_FILE.with_suffix(".tmp")

    with open(temporary_file, "w", encoding="utf-8") as file:
        json.dump(
            transactions_list,
            file,
            indent=2,
            ensure_ascii=False
        )

    temporary_file.replace(DATA_FILE)


def check_auth(handler):
    """Verify HTTP Basic Authentication credentials."""
    auth_header = handler.headers.get("Authorization", "")

    if not auth_header.startswith("Basic "):
        return False

    try:
        encoded = auth_header.split(" ", 1)[1].strip()
        decoded = base64.b64decode(
            encoded,
            validate=True
        ).decode("utf-8")

        username, password = decoded.split(":", 1)

        return (
            hmac.compare_digest(username, VALID_USER)
            and hmac.compare_digest(password, VALID_PASS)
        )

    except (ValueError, UnicodeDecodeError, binascii.Error):
        return False


class MoMoAPIHandler(BaseHTTPRequestHandler):

    def _send_json(self, status_code, payload, extra_headers=None):
        """Send a JSON response with the appropriate HTTP status."""
        body = json.dumps(
            payload,
            indent=2,
            ensure_ascii=False
        ).encode("utf-8")

        self.send_response(status_code)
        self.send_header(
            "Content-Type",
            "application/json; charset=utf-8"
        )
        self.send_header("Content-Length", str(len(body)))

        if extra_headers:
            for key, value in extra_headers.items():
                self.send_header(key, value)

        self.end_headers()
        self.wfile.write(body)

    def _authenticate(self):
        """Reject requests with missing or incorrect credentials."""
        if not check_auth(self):
            self._send_json(
                401,
                {
                    "error": "Unauthorized",
                    "message": "Invalid or missing Basic Authentication credentials."
                },
                {
                    "WWW-Authenticate": 'Basic realm="MoMo SMS API"'
                }
            )
            return False

        return True

    def _parse_route(self):
        """Identify collection and individual transaction endpoints."""
        path = urlparse(self.path).path.rstrip("/")
        parts = [part for part in path.split("/") if part]

        if parts == ["transactions"]:
            return "collection", None

        if (
            len(parts) == 2
            and parts[0] == "transactions"
            and parts[1].isdigit()
        ):
            return "item", int(parts[1])

        return "not_found", None

    def _read_json_body(self):
        """Read and validate an incoming JSON object."""
        try:
            length = int(self.headers.get("Content-Length", "0"))

            if length <= 0:
                return None

            if length > 1_000_000:
                return None

            data = json.loads(
                self.rfile.read(length).decode("utf-8")
            )

            if not isinstance(data, dict):
                return None

            return data

        except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
            return None

    def _valid_amount(self, value):
        """Check that an amount is a valid finite number."""
        try:
            amount = float(value)
            return amount if math.isfinite(amount) else None
        except (TypeError, ValueError):
            return None

    def do_GET(self):
        """Retrieve all transactions or one transaction."""
        if not self._authenticate():
            return

        route, tx_id = self._parse_route()

        if route == "collection":
            self._send_json(200, transactions_list)

        elif route == "item":
            record = transactions_dict.get(tx_id)

            if record is None:
                self._send_json(
                    404,
                    {"error": "Not Found", "message": "Transaction not found."}
                )
            else:
                self._send_json(200, record)

        else:
            self._send_json(
                404,
                {"error": "Not Found", "message": "Endpoint not found."}
            )

    def do_POST(self):
        """Create a new MoMo transaction."""
        if not self._authenticate():
            return

        route, _ = self._parse_route()

        if route != "collection":
            self._send_json(404, {"error": "Not Found"})
            return

        payload = self._read_json_body()

        if payload is None:
            self._send_json(400, {"error": "Invalid or empty JSON body."})
            return

        required = (
            "type", "amount", "sender", "receiver", "timestamp"
        )

        missing = [key for key in required if key not in payload]

        if missing:
            self._send_json(
                400,
                {"error": "Missing required fields", "fields": missing}
            )
            return

        amount = self._valid_amount(payload["amount"])

        if amount is None:
            self._send_json(400, {"error": "Amount must be a valid number."})
            return

        new_id = max(transactions_dict.keys(), default=0) + 1

        new_record = {
            "id": new_id,
            "type": str(payload["type"]),
            "amount": amount,
            "sender": str(payload["sender"]),
            "receiver": str(payload["receiver"]),
            "timestamp": str(payload["timestamp"]),
            "body": str(payload.get("body", ""))
        }

        transactions_list.append(new_record)
        transactions_dict[new_id] = new_record

        save_data()
        self._send_json(201, new_record)

    def do_PUT(self):
        """Update an existing transaction."""
        if not self._authenticate():
            return

        route, tx_id = self._parse_route()

        if route != "item":
            self._send_json(404, {"error": "Valid transaction ID required."})
            return

        existing = transactions_dict.get(tx_id)

        if existing is None:
            self._send_json(404, {"error": "Transaction not found."})
            return

        payload = self._read_json_body()

        if payload is None:
            self._send_json(400, {"error": "Invalid or empty JSON body."})
            return

        allowed = (
            "type", "amount", "sender", "receiver", "timestamp", "body"
        )

        if not any(key in payload for key in allowed):
            self._send_json(400, {"error": "No valid fields supplied."})
            return

        updated = existing.copy()

        for key in allowed:
            if key in payload:
                if key == "amount":
                    amount = self._valid_amount(payload[key])

                    if amount is None:
                        self._send_json(400, {"error": "Invalid amount."})
                        return

                    updated[key] = amount
                else:
                    updated[key] = str(payload[key])

        existing.update(updated)
        save_data()

        self._send_json(200, existing)

    def do_DELETE(self):
        """Delete an existing transaction."""
        if not self._authenticate():
            return

        route, tx_id = self._parse_route()

        if route != "item":
            self._send_json(404, {"error": "Valid transaction ID required."})
            return

        existing = transactions_dict.pop(tx_id, None)

        if existing is None:
            self._send_json(404, {"error": "Transaction not found."})
            return

        transactions_list[:] = [
            item for item in transactions_list
            if int(item["id"]) != tx_id
        ]

        save_data()

        self._send_json(
            200,
            {"message": f"Transaction {tx_id} deleted successfully."}
        )


if __name__ == "__main__":
    load_data()

    server = ThreadingHTTPServer(
        ("127.0.0.1", 8000),
        MoMoAPIHandler
    )

    print("MoMo SMS REST API running on http://127.0.0.1:8000")
    print(f"Loaded {len(transactions_list)} MoMo transactions.")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nAPI server stopped.")
        server.server_close()
