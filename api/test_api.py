"""
Automated verification script for the MoMo SMS REST API.

How to run:
  1. Start the server in one terminal:      py api/server.py
  2. In a second terminal (project folder): py api/test_api.py

It sends real HTTP requests to the running API (standard library only)
and checks that every endpoint returns the expected status code.
"""
import base64
import json
import sys
import urllib.error
import urllib.request

BASE_URL = "http://localhost:8000"
GOOD_AUTH = ("admin", "password123")
BAD_AUTH = ("admin", "wrongpassword")

results = []


def send(method, path, auth=GOOD_AUTH, body=None):
    """Send one HTTP request and return (status_code, response_data)."""
    data = json.dumps(body).encode("utf-8") if body is not None else None
    request = urllib.request.Request(BASE_URL + path, data=data, method=method)

    if auth is not None:
        token = base64.b64encode(f"{auth[0]}:{auth[1]}".encode()).decode()
        request.add_header("Authorization", f"Basic {token}")
    if data is not None:
        request.add_header("Content-Type", "application/json")

    try:
        with urllib.request.urlopen(request) as response:
            status, raw = response.status, response.read()
    except urllib.error.HTTPError as error:  # 4xx / 5xx answers land here
        status, raw = error.code, error.read()

    try:
        return status, json.loads(raw or b"null")
    except json.JSONDecodeError:
        return status, raw.decode(errors="replace")


def find_id(obj):
    """Find the 'id' in a response, even if it is nested inside another object."""
    if isinstance(obj, dict):
        if "id" in obj:
            return obj["id"]
        for value in obj.values():
            found = find_id(value)
            if found is not None:
                return found
    return None


def check(name, actual, expected):
    """Record and print one PASS/FAIL line."""
    passed = actual == expected
    results.append(passed)
    label = "PASS" if passed else "FAIL"
    print(f"[{label}] {name}: expected {expected}, got {actual}")


def main():
    # Make sure the server is running before testing anything
    try:
        urllib.request.urlopen(BASE_URL, timeout=3)
    except urllib.error.HTTPError:
        pass  # any HTTP answer means the server is up
    except (urllib.error.URLError, OSError):
        print(f"Cannot reach {BASE_URL}. Start the server first: py api/server.py")
        sys.exit(1)

    print("=== MoMo SMS API verification ===\n")

    # --- Read endpoints ---
    check("GET all transactions (valid login)", send("GET", "/transactions")[0], 200)
    check("GET one transaction (valid login)", send("GET", "/transactions/1")[0], 200)
    check("GET with trailing slash /transactions/1/", send("GET", "/transactions/1/")[0], 200)
    check("GET unknown id returns 404", send("GET", "/transactions/999999")[0], 404)

    # --- Authentication ---
    check("Wrong password is rejected", send("GET", "/transactions", auth=BAD_AUTH)[0], 401)
    check("Missing login is rejected", send("GET", "/transactions", auth=None)[0], 401)

    # --- Create ---
    check("POST with missing fields returns 400",
          send("POST", "/transactions", body={"amount": 100})[0], 400)

    new_record = {
        "type": "transfer",
        "amount": 5000.0,
        "sender": "me",
        "receiver": "Test User",
        "timestamp": "2024-06-01 09:30:00",
    }
    status, created = send("POST", "/transactions", body=new_record)
    check("POST creates a new transaction", status, 201)
    new_id = find_id(created)

    # --- Update and delete the record we just created ---
    if new_id is None:
        print("[SKIP] PUT/DELETE tests: could not read the new record's id")
    else:
        check(f"PUT updates transaction {new_id}",
              send("PUT", f"/transactions/{new_id}", body={"amount": 7500.0})[0], 200)
        check(f"DELETE removes transaction {new_id}",
              send("DELETE", f"/transactions/{new_id}")[0], 200)
        check(f"GET deleted transaction {new_id} returns 404",
              send("GET", f"/transactions/{new_id}")[0], 404)

    check("PUT unknown id returns 404",
          send("PUT", "/transactions/999999", body={"amount": 1.0})[0], 404)

    # --- Summary ---
    passed = sum(results)
    print(f"\n{passed}/{len(results)} checks passed")
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()