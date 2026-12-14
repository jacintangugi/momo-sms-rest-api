# XML parser for modified_sms_v2.xml to JSON
import xml.etree.ElementTree as ET
import json
import re
from datetime import datetime, timezone
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent  # momo-sms-rest-api/
AMOUNT_RE = re.compile(r"([\d,]+(?:\.\d+)?)\s*RWF")
TS_RE = re.compile(r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})")




def classify(body: str) -> str:
    b = body.lower()
    if "you have received" in b:
        return "received"
    if "bank deposit" in b:
        return "deposit"
    if "transferred to" in b:
        return "transfer"
    if "your payment of" in b:
        return "payment"
    return "other"




def extract_fields(body: str, kind: str):
    """Return (amount, sender, receiver) pulled out of the message body."""
    m = AMOUNT_RE.search(body)
    amount = float(m.group(1).replace(",", "")) if m else 0.0
    sender, receiver = "N/A", "N/A"
    if kind == "received":
        m = re.search(r"from (.+?) \(", body)
        sender = m.group(1) if m else "N/A"
        receiver = "me"
    elif kind == "payment":
        m = re.search(r"payment of [\d,]+ RWF to (.+?)(?: \d+)? has been", body)
        receiver = m.group(1) if m else "N/A"
        sender = "me"
    elif kind == "transfer":
        m = re.search(r"transferred to (.+?) \(", body)
        receiver = m.group(1) if m else "N/A"
        sender = "me"
    elif kind == "deposit":
        sender, receiver = "bank", "me"
    return amount, sender, receiver




def parse_sms_xml(xml_file: str, json_file: str) -> list[dict]:
    tree = ET.parse(xml_file)
    root = tree.getroot()
    records = []


    for idx, sms in enumerate(root.findall("sms"), start=1):
        body = sms.get("body", "")
        kind = classify(body)
        amount, sender, receiver = extract_fields(body, kind)


        ts = TS_RE.search(body)
        if ts:
            timestamp = ts.group(1)
        else:
            raw = sms.get("date", "")
            timestamp = (
                datetime.fromtimestamp(int(raw) / 1000, tz=timezone.utc)
                .strftime("%Y-%m-%d %H:%M:%S") if raw.isdigit() else ""
            )


        records.append({
            "id": idx,
            "type": kind,
            "amount": amount,
            "sender": sender,
            "receiver": receiver,
            "timestamp": timestamp,
            "body": body,
        })


    with open(json_file, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)
    return records




if __name__ == "__main__":
    project_root = Path(__file__).resolve().parent.parent
    xml_path = project_root / "data" / "modified_sms_v2.xml"
    json_path = project_root / "data" / "sms_records.json"


    recs = parse_sms_xml(str(xml_path), str(json_path))
    print(f"Total SMS records parsed: {len(recs)}")
    print("First two parsed JSON objects:")
    print(json.dumps(recs[:2], indent=2, ensure_ascii=False))








