import json
import time
import xml.etree.ElementTree as ET
from pathlib import Path


def load_transactions(min_records: int = 25) -> list[dict]:
    """Loads parsed JSON transactions or extracts records directly from modified_sms_v2.xml."""
    json_path = Path("Data/sms_records.json")
    xml_path = Path("Data/modified_sms_v2.xml")

    if json_path.exists():
        with open(json_path, "r", encoding="utf-8") as f:
            records = json.load(f)
        if len(records) >= min_records:
            return records

    if xml_path.exists():
        tree = ET.parse(xml_path)
        root = tree.getroot()
        records = []
        for idx, sms in enumerate(root.findall("sms"), start=1):
            records.append(
                {
                    "id": idx,
                    "type": sms.attrib.get("type", "sms"),
                    "address": sms.attrib.get("address", ""),
                    "date": sms.attrib.get("readable_date", ""),
                    "body": sms.attrib.get("body", ""),
                }
            )
        return records

    # Fallback sample dataset (25 records) if Data files are unavailable
    return [
        {
            "id": i,
            "type": "received",
            "amount": 1000.0 * i,
            "sender": f"User_{i}",
            "receiver": "me",
            "timestamp": f"2024-05-10 12:{i:02d}:00",
        }
        for i in range(1, min_records + 1)
    ]


def linear_search(transactions: list[dict], target_id: int) -> dict | None:
    """Scans sequentially through the list to locate a transaction by ID — O(n)."""
    for tx in transactions:
        if int(tx["id"]) == target_id:
            return tx
    return None


def dictionary_lookup(transactions_map: dict[int, dict], target_id: int) -> dict | None:
    """Retrieves a transaction directly by key from a hash-table dictionary — O(1)."""
    return transactions_map.get(target_id)


def run_benchmark(iterations: int = 10000) -> None:
    transactions_list = load_transactions(min_records=25)
    transactions_dict = {int(tx["id"]): tx for tx in transactions_list}

    total_records = len(transactions_list)
    # Test worst-case (last ID) and middle ID across all records
    target_ids = [
        int(transactions_list[0]["id"]),
        int(transactions_list[total_records // 2]["id"]),
        int(transactions_list[-1]["id"]),
    ]

    print(f"Dataset size: {total_records} SMS records (minimum required: 20)")
    print(f"Running {iterations:,} lookup iterations per target ID...\n")

    # Measure Linear Search O(n)
    start_linear = time.perf_counter()
    for _ in range(iterations):
        for tid in target_ids:
            linear_search(transactions_list, tid)
    linear_elapsed = time.perf_counter() - start_linear

    # Measure Dictionary Lookup O(1)
    start_dict = time.perf_counter()
    for _ in range(iterations):
        for tid in target_ids:
            dictionary_lookup(transactions_dict, tid)
    dict_elapsed = time.perf_counter() - start_dict

    speedup = linear_elapsed / dict_elapsed if dict_elapsed > 0 else float("inf")

    print(f"Linear Search Time     : {linear_elapsed:.6f} seconds")
    print(f"Dictionary Lookup Time : {dict_elapsed:.6f} seconds")
    print(f"Speedup Factor         : Dictionary lookup is {speedup:.1f}x faster than linear search")


if __name__ == "__main__":
    run_benchmark()

