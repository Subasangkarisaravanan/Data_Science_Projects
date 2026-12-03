
"""
RAM_Analyser - Browser History Extractor

Extracts individual Chrome and Edge browsing visits.

Features:
- Extracts every visit, including repeated URLs.
- Supports Chrome and Edge profiles.
- Uses SQLite backup snapshots.
- Handles SQLITE_BUSY, SQLITE_LOCKED and SQLITE_DONE.
- Uses bounded retries and backup timeout.
- Processes records in batches.
- Converts Chromium timestamps to local time.
- Preserves the existing CSV if any profile fails.
"""

import os
import sqlite3
import tempfile
import time

from pathlib import Path
from datetime import datetime

import pandas as pd

from src.config.paths import RAW_HISTORY, DATA_DIR


# =========================================================
# CONFIGURATION
# =========================================================

BATCH_SIZE = 10000

SQLITE_TIMEOUT = 10
MAX_CONNECTION_RETRIES = 5
CONNECTION_RETRY_DELAY = 2

MAX_BUSY_CALLBACKS = 30
BACKUP_TIMEOUT_SECONDS = 60

CHROMIUM_EPOCH_OFFSET = 11644473600000000

OUTPUT_COLUMNS = [
    "timestamp",
    "url",
    "title",
    "browser",
    "profile"
]

# SQLite result codes
SQLITE_OK = 0
SQLITE_BUSY = 5
SQLITE_LOCKED = 6
SQLITE_DONE = 101


# =========================================================
# TIMESTAMP CONVERSION
# =========================================================

def convert_chromium_timestamps(values):
    """
    Convert Chromium timestamps from microseconds
    since 1601-01-01 UTC to local datetime.
    """

    numeric_values = pd.to_numeric(
        values,
        errors="coerce"
    )

    unix_microseconds = (
        numeric_values - CHROMIUM_EPOCH_OFFSET
    )

    timestamps = pd.to_datetime(
        unix_microseconds,
        unit="us",
        errors="coerce",
        utc=True
    )

    local_timezone = datetime.now().astimezone().tzinfo

    timestamps = (
        timestamps
        .dt.tz_convert(local_timezone)
        .dt.tz_localize(None)
    )

    return timestamps


# =========================================================
# PROFILE DISCOVERY
# =========================================================

def get_profile_directories(root):
    """
    Discover actual Chrome/Edge profiles.
    """

    if not os.path.isdir(root):
        return []

    profiles = []

    valid_profile_names = {
        "Default",
        "Guest Profile",
        "System Profile"
    }

    try:

        for name in os.listdir(root):

            profile_path = os.path.join(
                root,
                name
            )

            if not os.path.isdir(profile_path):
                continue

            is_profile = (
                name in valid_profile_names
                or name.startswith("Profile ")
            )

            if not is_profile:
                continue

            history_path = os.path.join(
                profile_path,
                "History"
            )

            if os.path.isfile(history_path):

                profiles.append(
                    (name, history_path)
                )

    except OSError as exc:

        print(
            f"Could not scan {root}: {exc}",
            flush=True
        )

    return sorted(
        profiles,
        key=lambda item: item[0].lower()
    )


# =========================================================
# SQLITE CONNECTION
# =========================================================

def connect_to_history_database(history_path):
    """
    Open the original browser database in read-only mode.
    """

    database_uri = (
        Path(history_path).resolve().as_uri()
        + "?mode=ro"
    )

    last_error = None

    for attempt in range(
        1,
        MAX_CONNECTION_RETRIES + 1
    ):

        try:

            connection = sqlite3.connect(
                database_uri,
                uri=True,
                timeout=SQLITE_TIMEOUT
            )

            connection.execute(
                f"PRAGMA busy_timeout = "
                f"{SQLITE_TIMEOUT * 1000}"
            )

            return connection

        except sqlite3.OperationalError as exc:

            last_error = exc

            print(
                f"Connection attempt "
                f"{attempt}/{MAX_CONNECTION_RETRIES} failed: "
                f"{exc}",
                flush=True
            )

            if attempt < MAX_CONNECTION_RETRIES:

                time.sleep(
                    CONNECTION_RETRY_DELAY
                )

    raise RuntimeError(
        f"Unable to connect to browser database: {last_error}"
    )


# =========================================================
# CREATE SQLITE SNAPSHOT
# =========================================================

def create_database_snapshot(history_path):
    """
    Create a temporary SQLite snapshot.

    SQLITE_DONE (101) is accepted as successful completion.
    SQLITE_BUSY (5) and SQLITE_LOCKED (6) are retried.
    """

    source = None
    snapshot = None
    snapshot_path = None

    try:

        os.makedirs(
            DATA_DIR,
            exist_ok=True
        )

        fd, snapshot_path = tempfile.mkstemp(
            prefix="browser_history_snapshot_",
            suffix=".db",
            dir=DATA_DIR
        )

        os.close(fd)

        print(
            "Connecting to browser database...",
            flush=True
        )

        source = connect_to_history_database(
            history_path
        )

        snapshot = sqlite3.connect(
            snapshot_path,
            timeout=SQLITE_TIMEOUT
        )

        print(
            "Creating SQLite snapshot...",
            flush=True
        )

        busy_count = 0
        last_progress = None

        backup_start = time.monotonic()

        backup_finished = False

        def backup_progress(status, remaining, total):

            nonlocal busy_count
            nonlocal last_progress

            elapsed = (
                time.monotonic() - backup_start
            )

            if elapsed > BACKUP_TIMEOUT_SECONDS:

                raise RuntimeError(
                    f"SQLite backup exceeded "
                    f"{BACKUP_TIMEOUT_SECONDS} seconds."
                )

            # -----------------------------------------
            # BUSY OR LOCKED
            # -----------------------------------------

            if status in (
                SQLITE_BUSY,
                SQLITE_LOCKED
            ):

                busy_count += 1

                print(
                    f"Database busy or locked: "
                    f"{busy_count}/{MAX_BUSY_CALLBACKS}",
                    flush=True
                )

                if busy_count >= MAX_BUSY_CALLBACKS:

                    raise RuntimeError(
                        "SQLite source remained locked. "
                        "Close the browser and retry."
                    )

                return

            # -----------------------------------------
            # SQLITE_DONE = SUCCESS
            # -----------------------------------------

            if status == SQLITE_DONE:

                print(
                    "SQLite reports backup completed.",
                    flush=True
                )

                return

            # -----------------------------------------
            # OTHER ERRORS
            # -----------------------------------------

            if status != SQLITE_OK:

                raise RuntimeError(
                    f"Unexpected SQLite backup status: {status}"
                )

            if total <= 0:

                raise RuntimeError(
                    "SQLite returned zero database pages."
                )

            progress = (
                remaining,
                total
            )

            if progress != last_progress:

                copied = total - remaining

                print(
                    f"Snapshot progress: "
                    f"{copied}/{total} pages",
                    flush=True
                )

                last_progress = progress

        # ---------------------------------------------
        # EXECUTE BACKUP
        # ---------------------------------------------

        source.backup(
            snapshot,
            pages=256,
            progress=backup_progress,
            sleep=0.25
        )

        backup_finished = True

        if not backup_finished:

            raise RuntimeError(
                "SQLite backup did not complete."
            )

        # ---------------------------------------------
        # VALIDATE SNAPSHOT
        # ---------------------------------------------

        check_result = snapshot.execute(
            "PRAGMA quick_check"
        ).fetchone()

        if (
            not check_result
            or check_result[0] != "ok"
        ):

            raise RuntimeError(
                f"Snapshot validation failed: {check_result}"
            )

        page_count = snapshot.execute(
            "PRAGMA page_count"
        ).fetchone()[0]

        if page_count <= 0:

            raise RuntimeError(
                "Snapshot contains no database pages."
            )

        print(
            f"Snapshot created successfully "
            f"({page_count} pages).",
            flush=True
        )

        return snapshot_path

    except Exception:

        if (
            snapshot_path
            and os.path.exists(snapshot_path)
        ):

            try:
                os.remove(snapshot_path)

            except OSError:
                pass

        raise

    finally:

        if snapshot is not None:
            snapshot.close()

        if source is not None:
            source.close()


# =========================================================
# EXTRACT VISITS FROM ONE PROFILE
# =========================================================

def extract_profile(
    browser,
    profile,
    history_path,
    output_path
):
    """
    Extract all individual visits from a browser profile.
    """

    start_time = time.time()

    file_size_mb = (
        os.path.getsize(history_path)
        / (1024 * 1024)
    )

    print(
        f"\nProcessing {browser}/{profile} "
        f"({file_size_mb:.2f} MB)",
        flush=True
    )

    snapshot_path = None
    connection = None
    cursor = None

    extracted_count = 0

    try:

        # Create a consistent database snapshot.
        snapshot_path = create_database_snapshot(
            history_path
        )

        connection = sqlite3.connect(
            snapshot_path
        )

        cursor = connection.cursor()

        # IMPORTANT:
        # Query the visits table, not just the URLs table.
        # This retains repeated visits to the same URL.

        query = """
            SELECT
                urls.url,
                urls.title,
                visits.visit_time

            FROM visits

            INNER JOIN urls
                ON visits.url = urls.id

            WHERE visits.visit_time > 0

            ORDER BY visits.visit_time
        """

        print(
            "Reading individual visits...",
            flush=True
        )

        cursor.execute(query)

        while True:

            rows = cursor.fetchmany(
                BATCH_SIZE
            )

            if not rows:
                break

            batch = pd.DataFrame(
                rows,
                columns=[
                    "url",
                    "title",
                    "chromium_visit_time"
                ]
            )

            batch["timestamp"] = (
                convert_chromium_timestamps(
                    batch["chromium_visit_time"]
                )
            )

            batch["browser"] = browser
            batch["profile"] = profile

            batch = batch[
                OUTPUT_COLUMNS
            ]

            batch = batch.dropna(
                subset=[
                    "timestamp",
                    "url"
                ]
            )

            if not batch.empty:

                write_header = (
                    not os.path.exists(output_path)
                    or os.path.getsize(output_path) == 0
                )

                batch.to_csv(
                    output_path,
                    mode="a",
                    index=False,
                    header=write_header
                )

                extracted_count += len(batch)

            print(
                f"{browser}/{profile}: "
                f"{extracted_count:,} visits extracted",
                flush=True
            )

        elapsed = (
            time.time() - start_time
        )

        print(
            f"Completed {browser}/{profile}: "
            f"{extracted_count:,} visits "
            f"in {elapsed:.2f} seconds",
            flush=True
        )

        return extracted_count

    finally:

        if cursor is not None:
            cursor.close()

        if connection is not None:
            connection.close()

        if (
            snapshot_path
            and os.path.exists(snapshot_path)
        ):

            try:
                os.remove(snapshot_path)

            except OSError as exc:

                print(
                    f"Warning: Could not remove snapshot: {exc}",
                    flush=True
                )


# =========================================================
# MAIN
# =========================================================

def main():

    overall_start = time.time()

    print(
        "\n========== INDIVIDUAL BROWSER VISIT EXTRACTION ==========",
        flush=True
    )

    local_app_data = os.environ.get(
        "LOCALAPPDATA"
    )

    if not local_app_data:

        raise EnvironmentError(
            "LOCALAPPDATA environment variable not found."
        )

    browser_roots = {

        "chrome": os.path.join(
            local_app_data,
            "Google",
            "Chrome",
            "User Data"
        ),

        "edge": os.path.join(
            local_app_data,
            "Microsoft",
            "Edge",
            "User Data"
        )

    }

    os.makedirs(
        DATA_DIR,
        exist_ok=True
    )

    # Temporary CSV.
    # Existing RAW_HISTORY will not be replaced
    # unless every profile succeeds.

    fd, temporary_output = tempfile.mkstemp(
        prefix="browsing_history_",
        suffix=".csv",
        dir=DATA_DIR
    )

    os.close(fd)

    total_profiles = 0
    successful_profiles = 0
    total_visits = 0

    failed_profiles = []

    try:

        # ---------------------------------------------
        # DISCOVER AND PROCESS PROFILES
        # ---------------------------------------------

        for browser, root in browser_roots.items():

            print(
                f"\nScanning {browser}: {root}",
                flush=True
            )

            profiles = get_profile_directories(
                root
            )

            print(
                f"Valid profiles found: {len(profiles)}",
                flush=True
            )

            total_profiles += len(profiles)

            for profile, history_path in profiles:

                try:

                    count = extract_profile(
                        browser,
                        profile,
                        history_path,
                        temporary_output
                    )

                    total_visits += count
                    successful_profiles += 1

                except Exception as exc:

                    failure = (
                        f"{browser}/{profile}: {exc}"
                    )

                    failed_profiles.append(
                        failure
                    )

                    print(
                        f"ERROR: {failure}",
                        flush=True
                    )

        # ---------------------------------------------
        # VALIDATE RESULTS
        # ---------------------------------------------

        if total_profiles == 0:

            raise RuntimeError(
                "No Chrome or Edge profiles found."
            )

        if failed_profiles:

            print(
                "\n========== EXTRACTION INCOMPLETE ==========",
                flush=True
            )

            for failure in failed_profiles:

                print(
                    f"FAILED: {failure}",
                    flush=True
                )

            raise RuntimeError(
                f"{len(failed_profiles)} profile(s) failed. "
                "Previous RAW_HISTORY CSV preserved."
            )

        if total_visits == 0:

            raise RuntimeError(
                "No individual browser visits were extracted."
            )

        # ---------------------------------------------
        # FINAL CSV CLEANUP
        # ---------------------------------------------

        print(
            "\nPreparing final CSV...",
            flush=True
        )

        history = pd.read_csv(
            temporary_output
        )

        history["timestamp"] = pd.to_datetime(
            history["timestamp"],
            errors="coerce"
        )

        history = history.dropna(
            subset=[
                "timestamp",
                "url"
            ]
        )

        history["url"] = history[
            "url"
        ].astype(str)

        history = history.sort_values(
            [
                "timestamp",
                "browser",
                "profile"
            ]
        ).reset_index(drop=True)

        history.to_csv(
            temporary_output,
            index=False
        )

        # Replace the old CSV only after all profiles succeed.
        os.replace(
            temporary_output,
            RAW_HISTORY
        )

        # ---------------------------------------------
        # SUMMARY
        # ---------------------------------------------

        elapsed = (
            time.time() - overall_start
        )

        print(
            "\n========== EXTRACTION COMPLETED ==========",
            flush=True
        )

        print(
            f"Profiles found: {total_profiles}",
            flush=True
        )

        print(
            f"Profiles processed: {successful_profiles}",
            flush=True
        )

        print(
            f"Failed profiles: {len(failed_profiles)}",
            flush=True
        )

        print(
            f"Individual visits extracted: "
            f"{len(history):,}",
            flush=True
        )

        print(
            f"Earliest visit: "
            f"{history['timestamp'].min()}",
            flush=True
        )

        print(
            f"Latest visit: "
            f"{history['timestamp'].max()}",
            flush=True
        )

        print(
            f"Total time: {elapsed:.2f} seconds",
            flush=True
        )

        print(
            f"Saved to: {RAW_HISTORY}",
            flush=True
        )

    except Exception:

        if os.path.exists(temporary_output):

            try:
                os.remove(temporary_output)

            except OSError:
                pass

        raise


# =========================================================
# ENTRY POINT
# =========================================================

if __name__ == "__main__":
    main()
