import json
import statistics
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_JSON_PATH = BASE_DIR / "data" / "sms_records.json"


def linear_search_by_id(transactions: list[dict], target_id: int) -> dict | None:
    """Scan transactions sequentially from start to end: O(n) time, O(1) extra space."""
    for record in transactions:
        if record.get("id") == target_id:
            return record
    return None


def build_transaction_index(transactions: list[dict]) -> dict[int, dict]:
    """Build a dictionary mapping transaction id -> record: O(n) build time, O(n) space."""
    return {record["id"]: record for record in transactions if "id" in record}


def dict_lookup_by_id(index: dict[int, dict], target_id: int) -> dict | None:
    """Retrieve a record directly by hashed id key: O(1) average time."""
    return index.get(target_id)


def benchmark_target(
    transactions: list[dict],
    index: dict[int, dict],
    target_id: int,
    runs: int = 500,
) -> tuple[float, float, float]:
    """Return average execution times in microseconds (us) and speedup factor."""
    linear_times_us: list[float] = []
    dict_times_us: list[float] = []

    for _ in range(runs):
        start = time.perf_counter_ns()
        linear_search_by_id(transactions, target_id)
        linear_times_us.append((time.perf_counter_ns() - start) / 1000.0)

        start = time.perf_counter_ns()
        dict_lookup_by_id(index, target_id)
        dict_times_us.append((time.perf_counter_ns() - start) / 1000.0)

    avg_linear = statistics.mean(linear_times_us)
    avg_dict = statistics.mean(dict_times_us)
    speedup = (avg_linear / avg_dict) if avg_dict > 0 else float("inf")
    return avg_linear, avg_dict, speedup


def run_comparison(json_path: Path = DEFAULT_JSON_PATH) -> None:
    with open(json_path, "r", encoding="utf-8") as f:
        all_records: list[dict] = json.load(f)

    if not all_records:
        raise ValueError(f"No records found in {json_path}")

    # 1. Benchmark on a 20-record slice (meets the minimum 20-record requirement)
    subset_20 = all_records[:20]
    index_20 = build_transaction_index(subset_20)

    print("=== Benchmark on 20 Records ===")
    print(f"{'Case':<28} {'ID':<6} {'Linear (us)':<14} {'Dict (us)':<12} {'Speedup'}")
    print("-" * 76)

    cases_20 = [
        ("First record", subset_20[0]["id"]),
        ("Middle record", subset_20[len(subset_20) // 2]["id"]),
        ("Last record", subset_20[-1]["id"]),
        ("Missing record (worst case)", -1),
    ]
    for label, target_id in cases_20:
        lin_us, dct_us, speedup = benchmark_target(subset_20, index_20, target_id)
        print(f"{label:<28} {target_id:<6} {lin_us:<14.3f} {dct_us:<12.4f} {speedup:.1f}x")

    # 2. Benchmark on the full dataset
    full_index = build_transaction_index(all_records)
    last_id = all_records[-1]["id"]
    lin_full, dct_full, speedup_full = benchmark_target(all_records, full_index, last_id)

    print(f"\n=== Benchmark on Full Dataset ({len(all_records)} records) ===")
    print(f"Last record (id={last_id}): Linear={lin_full:.3f} us | Dict={dct_full:.4f} us | Speedup={speedup_full:.1f}x")


if __name__ == "__main__":
    run_comparison()