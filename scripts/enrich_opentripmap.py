
import os
import json
import time
import asyncio
import argparse

import aiohttp

from pathlib import Path
from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[1]

import sys

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.dataset.json_storage import (
    save_json_atomic,
    load_json
)


load_dotenv(ROOT / ".env")

API_KEY = os.getenv("OPENTRIPMAP_API_KEY")

BASE_URL = (
    "https://api.opentripmap.com/0.1/en/places/xid/"
)

INPUT_FILE = (
    ROOT / "data/processed/opentripmap_macedonia.json"
)

OUTPUT_FILE = (
    ROOT / "data/raw/opentripmap_details.json"
)

CHECKPOINT_FILE = (
    ROOT / "data/raw/enrichment_checkpoint.jsonl"
)

MAX_REQUESTS_PER_RUN = 4300
REQUESTS_PER_SECOND = 3
MAX_CONCURRENT_REQUESTS = 4


def load_progress():
    completed = {}

    # Load previously saved attraction details.
    if OUTPUT_FILE.exists():
        records = load_json(OUTPUT_FILE)

        if not isinstance(records, list):
            raise ValueError("Invalid saved enrichment dataset.")

        for record in records:
            completed[record["xid"]] = record

    # Recover newer records from the checkpoint.
    if CHECKPOINT_FILE.exists():
        with CHECKPOINT_FILE.open(
            encoding="utf-8"
        ) as file:

            for line in file:
                if line.strip():
                    record = json.loads(line)
                    completed[record["xid"]] = record

    return completed


def save_record(record):
    with CHECKPOINT_FILE.open(
        "a", encoding="utf-8"
    ) as file:

        file.write(
            json.dumps(
                record,
                ensure_ascii=False
            ) + "\n"
        )


def save_dataset(completed):
    save_json_atomic(
        OUTPUT_FILE,
        list(completed.values())
    )


class RateLimiter:

    def __init__(self, requests_per_second):
        self.interval = 1 / requests_per_second
        self.lock = asyncio.Lock()
        self.next_request = 0.0

    async def wait(self):
        async with self.lock:

            now = time.monotonic()

            delay = max(
                0,
                self.next_request - now
            )

            if delay > 0:
                await asyncio.sleep(delay)

            self.next_request = (
                time.monotonic() + self.interval
            )


async def collect_details(
    session,
    attraction,
    completed,
    limiter,
    stop_event,
    stats,
    total,
    start_time
):
    xid = attraction["xid"]

    await limiter.wait()

    if stop_event.is_set():
        return

    stats["requests"] += 1

    try:
        async with session.get(
            f"{BASE_URL}{xid}",
            params={"apikey": API_KEY},
            allow_redirects=False
        ) as response:

            if response.status in (401, 403, 429):

                stats["failed"] += 1
                stop_event.set()

                print(
                    f"\nAPI access or quota error: "
                    f"HTTP {response.status}"
                )

                print("Collection paused.")
                return

            if response.status != 200:

                stats["failed"] += 1

                print(
                    f"Failed: {xid} "
                    f"(HTTP {response.status})"
                )

                if response.status >= 500:
                    stop_event.set()

                return

            details = await response.json(
                content_type=None
            )

        if (
            not isinstance(details, dict)
            or details.get("xid") != xid
        ):
            stats["failed"] += 1
            print(f"Unexpected response: {xid}")
            return

        record = {
            "xid": xid,
            "basic": attraction,
            "details": details
        }

        save_record(record)
        completed[xid] = record

        stats["successful"] += 1

        name = (
            details.get("name")
            or attraction.get("name")
            or "Unnamed attraction"
        )

        elapsed = time.monotonic() - start_time

        speed = (
            stats["successful"] / elapsed
            if elapsed > 0
            else 0
        )

        progress = len(completed) / total * 100

        print(
            f"[{len(completed)}/{total}] "
            f"{progress:.2f}% - {name}"
        )

        if stats["successful"] % 100 == 0:

            remaining = max(
                0,
                stats["target"] - stats["successful"]
            )

            eta = remaining / speed if speed else 0

            print(
                f"\nSpeed: {speed:.2f} records/sec | "
                f"Estimated session remaining: "
                f"{eta / 60:.1f} min\n"
            )

    except (aiohttp.ClientError, asyncio.TimeoutError):

        stats["failed"] += 1
        stop_event.set()

        print(f"\nConnection error for {xid}.")
        print("Collection paused.")

    except (json.JSONDecodeError, UnicodeError):

        stats["failed"] += 1
        stop_event.set()

        print(f"Invalid response for {xid}.")
        print("Collection paused.")


async def worker(
    queue,
    session,
    completed,
    limiter,
    stop_event,
    stats,
    total,
    start_time
):
    while not stop_event.is_set():

        try:
            attraction = queue.get_nowait()

        except asyncio.QueueEmpty:
            return

        try:
            await collect_details(
                session,
                attraction,
                completed,
                limiter,
                stop_event,
                stats,
                total,
                start_time
            )

        finally:
            queue.task_done()


async def main(max_requests):

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            "Filtered dataset is missing. "
            "Run scripts/filter_country.py first."
        )


    if not API_KEY:
        raise ValueError(
            "OpenTripMap API key is missing."
        )

    with INPUT_FILE.open(
        encoding="utf-8"
    ) as file:

        attractions = json.load(file)

    completed = load_progress()

    total = len(attractions)
    initial_count = len(completed)

    remaining = [
        attraction
        for attraction in attractions
        if attraction["xid"] not in completed
    ]

    selected = remaining[:max_requests]

    stats = {
        "requests": 0,
        "successful": 0,
        "failed": 0,
        "target": len(selected)
    }

    queue = asyncio.Queue()

    for attraction in selected:
        queue.put_nowait(attraction)

    limiter = RateLimiter(REQUESTS_PER_SECOND)
    stop_event = asyncio.Event()

    timeout = aiohttp.ClientTimeout(total=60)

    connector = aiohttp.TCPConnector(
        limit=MAX_CONCURRENT_REQUESTS,
        limit_per_host=MAX_CONCURRENT_REQUESTS
    )

    headers = {
        "User-Agent": "MapOut Academic Project",
        "Accept": "application/json"
    }

    start_time = time.monotonic()

    print("\nMapOut - Optimised Data Collection")
    print("=" * 55)

    print(f"Total records: {total}")
    print(f"Already collected: {initial_count}")
    print(f"Remaining: {len(remaining)}")
    print(f"Session request budget: {len(selected)}")
    print(f"Requests per second: {REQUESTS_PER_SECOND}")
    print(f"Concurrent workers: {MAX_CONCURRENT_REQUESTS}")

    print("=" * 55)

    try:
        async with aiohttp.ClientSession(
            timeout=timeout,
            connector=connector,
            headers=headers
        ) as session:

            tasks = [
                asyncio.create_task(
                    worker(
                        queue,
                        session,
                        completed,
                        limiter,
                        stop_event,
                        stats,
                        total,
                        start_time
                    )
                )
                for _ in range(
                    MAX_CONCURRENT_REQUESTS
                )
            ]

            try:
                await asyncio.gather(*tasks)

            finally:
                stop_event.set()

                for task in tasks:
                    if not task.done():
                        task.cancel()

                await asyncio.gather(
                    *tasks,
                    return_exceptions=True
                )

    except asyncio.CancelledError:
        print("\nCollection paused by user.")

    finally:

        save_dataset(completed)

        elapsed = time.monotonic() - start_time

        speed = (
            stats["successful"] / elapsed
            if elapsed > 0
            else 0
        )

        print("\n" + "=" * 55)
        print("COLLECTION SUMMARY")
        print("=" * 55)

        print(f"Total records: {total}")
        print(f"Previously collected: {initial_count}")
        print(f"New records: {stats['successful']}")
        print(f"Enriched records: {len(completed)}")
        print(f"Remaining: {total - len(completed)}")
        print(f"Requests this session: {stats['requests']}")
        print(f"Failed requests: {stats['failed']}")

        print(
            f"Progress: "
            f"{len(completed) / total * 100:.2f}%"
        )

        print(f"Elapsed time: {elapsed / 60:.2f} min")
        print(f"Average speed: {speed:.2f} records/sec")

        print(f"Dataset saved to: {OUTPUT_FILE}")

        if len(completed) == total:
            print("Enrichment completed!")

        else:
            print("Run the script again to resume.")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--max-requests",
        type=int,
        default=MAX_REQUESTS_PER_RUN
    )

    args = parser.parse_args()

    if args.max_requests < 1:
        parser.error("--max-requests must be positive")

    try:
        asyncio.run(main(args.max_requests))

    except KeyboardInterrupt:
        print("\nCollection stopped.")
