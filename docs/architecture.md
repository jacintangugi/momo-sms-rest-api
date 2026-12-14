
# MoMo SMS REST API – System Architecture

## Architecture Overview

The system processes MoMo SMS backup records, converts
the XML data into structured JSON records, and exposes
the transactions through a secured Python REST API.

```mermaid
flowchart TD
    A["MoMo SMS XML Backup"] --> B["Python XML Parser"]
    B --> C["xml.etree.ElementTree"]
    C --> D["Structured Transaction Records"]
    D --> E[("Data/sms_records.json")]
    E <--> F["Python REST API Server"]
    F --> G["Basic Authentication"]
    G --> H{"Credentials Valid?"}
    H -->|Yes| I["API Endpoints"]
    H -->|No| J["401 Unauthorized"]
    I --> K["GET - Retrieve Transactions"]
    I --> L["POST - Create Transaction"]
    I --> M["PUT - Update Transaction"]
    I --> N["DELETE - Remove Transaction"]
    K --> O["JSON HTTP Response"]
    L --> O
    M --> O
    N --> O
    O --> P["API Client / Postman"]
```

## Main Components

1. **MoMo SMS XML Backup:** Contains the original transaction messages.
2. **Python XML Parser:** Uses xml.etree.ElementTree to extract transaction data.
3. **JSON Dataset:** Stores structured transaction records.
4. **REST API Server:** Uses Python's http.server module to handle HTTP requests.
5. **Authentication:** Basic Authentication verifies client credentials.
6. **API Endpoints:** Support GET, POST, PUT and DELETE operations.
7. **API Client:** Sends requests and receives JSON responses.

## Data Flow

The original MoMo SMS XML backup is parsed into structured
transaction records and stored in JSON format. The Python
REST API loads the JSON dataset and provides authenticated
access to transaction records through HTTP endpoints.
Changes made through the API are saved to the dataset.
