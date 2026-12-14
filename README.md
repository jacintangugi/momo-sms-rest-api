# MoMo SMS REST API  Group D

A plain-Python RESTful API (`http.server`) with XML-to-JSON parsing, HTTP Basic Authentication, and Data Structures & Algorithms (DSA) search benchmarking for MTN Mobile Money (MoMo) SMS transaction records.

- **GitHub Repository:** [jacintangugi/momo-sms-rest-api](https://github.com/jacintangugi/momo-sms-rest-api.git)
- **Team Participation Sheet:** [Group D Participation & Meeting Log](https://docs.google.com/spreadsheets/d/1aBY-V-Njd413AxNOZ_egVPxguvHruYdgbBPhg_IXs2U/edit?gid=0#gid=0) 

---

## Project Structure

```text
momo-sms-rest-api/
├── api/
│   └── server.py                   # Plain-Python HTTP server with CRUD endpoints & Basic Auth
├── Data/
│   ├── modified_sms_v2.xml         # Raw MTN MoMo SMS dataset (1,691 records)
│   └── sms_records.json            # Parsed JSON transaction records
├── dsa/
│   ├── xml_parser.py               # ElementTree XML-to-JSON parser
│   └── search_comparison.py        # Linear Search O(n) vs. Dictionary Lookup O(1) benchmark
├── docs/
│   └── api_docs.md                 # Complete REST API endpoint documentation & error codes
├── screenshots/
│   ├── 01_get_authenticated.png    # Successful GET /transactions (200 OK)
│   ├── 02_unauthorized_401.png     # Rejected unauthenticated/invalid request (401 Unauthorized)
│   ├── 03_post_created.png         # Successful POST /transactions (201 Created)
│   ├── 04_put_updated.png          # Successful PUT /transactions/{id} (200 OK)
│   └── 05_delete_removed.png       # Successful DELETE /transactions/{id} (200 OK)
├── README.md                       # Project overview, setup instructions & team contributions
└── Team_Participation_Sheet.xlsx   # Team roles, contributions & meeting log
```

---

## Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com
cd momo-sms-rest-api
```

### 2. Parse the XML Dataset

Ensure **Python 3.10+** is installed (uses Python standard library only—no external `pip` packages required):

```bash
python dsa/xml_parser.py
```

### 3. Start the REST API Server

```bash
python api/server.py
```

The server starts locally at **`http://127.0.0.1:8000`**.

*(Optional)* Configure custom Basic Auth credentials via environment variables before starting:

```powershell
# Windows PowerShell
\$env:API_USER="admin"
\$env:API_PASSWORD="password123"
python api/server.py
```

### 4. Run the DSA Search Efficiency Benchmark

```bash
python dsa/search_comparison.py
```

---

## API Endpoints & Authentication

All endpoints require **HTTP Basic Authentication** (`Authorization: Basic <base64(username:password)>`). Default credentials: `admin` / `password123`.

| Method | Endpoint | Description | Success Code | Error Codes |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/transactions` | Retrieve all parsed MoMo SMS transactions | `200 OK` | `401` |
| `GET` | `/transactions/{id}` | Retrieve a single transaction by ID | `200 OK` | `401`, `404` |
| `POST` | `/transactions` | Create and persist a new transaction record | `201 Created` | `400`, `401` |
| `PUT` | `/transactions/{id}` | Update an existing transaction record | `200 OK` | `400`, `401`, `404` |
| `DELETE` | `/transactions/{id}` | Delete a transaction record by ID | `200 OK` | `401`, `404` |

### Quick Test with `curl`

```bash
# 1. Unauthorized request (returns 401 Unauthorized)
curl -i http://127.0.0

# 2. Authenticated GET all transactions (returns 200 OK)
curl -i -u admin:password123 http://127.0.0

# 3. Authenticated POST new transaction (returns 201 Created)
curl -i -X POST http://127.0.0 \
  -u admin:password123 \
  -H "Content-Type: application/json" \
  -d '{"type":"received","amount":5000,"sender":"Alice","receiver":"me","timestamp":"2026-12-11 14:00:00"}'
```

Full request/response payloads are documented in [`docs/api_docs.md`](docs/api_docs.md).

---

## Security & DSA Design Summary

- **Authentication & Security:** Protected every route with HTTP Basic Authentication using constant-time credential verification (`hmac.compare_digest`) and strict Base64 validation (`validate=True`), returning `401 Unauthorized` with `WWW-Authenticate: Basic realm="MoMo SMS API"` on missing or invalid headers.
- **DSA Lookup Efficiency:** Benchmarked **Linear Search** (`O(n)` list traversal) against **Dictionary Lookup** (`O(1)` hash-table key lookup) across 20+ records, demonstrating why hash-indexed storage scales efficiently for real-time financial queries.

---

## Group D — Team Contributions

| Team Member | Role | Key Contributions |
| :--- | :--- | :--- |
| **Jacinta Wacuka Ngugi** | Repository Lead & CRUD Endpoints | Repository management, `api/server.py` CRUD routing (`GET`, `POST`, `PUT`, `DELETE`) & endpoint test screenshots |
| **Hildegardine Ihirwe** | API Security & Report Finalization | Implemented HTTP Basic Authentication (`check_auth` in `api/server.py`), executed `401 Unauthorized` validation tests (`screenshots/02_unauthorized_401.png`), authored the Basic Auth vs. JWT/OAuth 2.0 security reflection, and compiled the `README.md`, Conclusion, and References |
| **Patience Okyere Agyapong** | XML Data Parsing | `dsa/xml_parser.py` ElementTree parser, regex extraction & `Data/sms_records.json` serialization |
| **Rebecca Adhiambo Oduor** | DSA Benchmarking & Project Tracking | `dsa/search_comparison.py` (`O(n)` vs. `O(1)` efficiency benchmarks), Scrum board & Team Participation Sheet |
| **Divinefavour Joseph Oluwadamilare** | API Documentation & Report Compilation | `docs/api_docs.md` endpoint specifications, request/response schemas, error codes & final PDF report assembly |
