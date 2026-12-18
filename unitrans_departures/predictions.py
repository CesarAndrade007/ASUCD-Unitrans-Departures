import csv
import re
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, time as clock_time, timedelta
from io import BytesIO, TextIOWrapper
from pathlib import Path
from threading import Lock
from time import monotonic, time
from zipfile import BadZipFile, ZipFile

import requests

GTFS_URL = "https://unitrans.ucdavis.edu/media/gtfs/Unitrans_GTFS.zip"
FEED_ERRORS = (requests.RequestException, OSError, BadZipFile, ValueError, KeyError, csv.Error)

@dataclass
class Catalog:
    routes: dict
    stops: dict
    boardable: dict
    trips: dict
    calendar: list
    exceptions: dict
    departures: dict

    def service_days(self, now):
        """Service-day origins in epoch seconds for yesterday, today and tomorrow."""
        origins = defaultdict(list)
        weekdays = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
        
        for offset in (-1, 0, 1):
            day = now.date() + timedelta(days=offset)
            key = day.strftime("%Y%m%d")
            active = {r["service_id"] for r in self.calendar
                      if r["start_date"] <= key <= r["end_date"] and r[weekdays[day.weekday()]] == "1"}
            for service, change in self.exceptions.get(key, ()):
                if change == "1":
                    active.add(service)
                elif change == "2":
                    active.discard(service)
            # GTFS measures departure_time from local noon minus 12 elapsed hours.
            origin = int(datetime.combine(day, clock_time(12), now.tzinfo).timestamp()) - 43200
            for service in active:
                origins[service].append(origin)
        return origins


# Retrieves GTFS contents, specifically routes and associated stop IDs.
def load_catalog(source):
    if str(source).startswith(("https://", "http://")):
        response = requests.get(source, timeout=(8, 12))
        response.raise_for_status()
        source = BytesIO(response.content)
    else:
        source = Path(source)

    with ZipFile(source) as archive:
        def rows(name):
            with archive.open(name + ".txt") as raw:
                yield from csv.DictReader(TextIOWrapper(raw, encoding="utf-8-sig", newline=""))

        routes = {}
        for r in rows("routes"):
            color = r.get("route_color") or ""
            routes[r["route_id"]] = {
                "name": r["route_short_name"] or r["route_id"],
                "color": "#" + color if re.fullmatch(r"[0-9A-Fa-f]{6}", color) else None,
                "destination": " / ".join(v.strip() for v in (r.get("route_long_name") or "").split("/") if v.strip()),
            }

        stops = {r["stop_id"]: r["stop_name"] for r in rows("stops")}
        trips = {r["trip_id"]: r for r in rows("trips")}
        calendar = list(rows("calendar")) if "calendar.txt" in archive.namelist() else []
        exceptions = defaultdict(list)

        if "calendar_dates.txt" in archive.namelist():
            for r in rows("calendar_dates"):
                exceptions[r["date"]].append((r["service_id"], r["exception_type"]))
        visits = defaultdict(list)
        for r in rows("stop_times"):
            visits[r["trip_id"]].append((int(r["stop_sequence"]), r["stop_id"], r.get("pickup_type"), r.get("departure_time")))

    # Match route and platform through the trip. Its final stop is arrival-only.
    boardable = defaultdict(set)
    departures = defaultdict(list)

    for trip, sequence in visits.items():
        if trip not in trips or trips[trip]["route_id"] not in routes:
            continue
        for _, stop, pickup, departure in sorted(sequence, key=lambda v: v[0])[:-1]:
            if pickup == "1" or stop not in stops:
                continue
            boardable[(trips[trip]["route_id"], stop)].add(trip)
            if departure:
                hours, minutes, seconds = map(int, departure.split(":"))
                departures[trip, stop].append(hours * 3600 + minutes * 60 + seconds)

    return Catalog(routes, stops, boardable, trips, calendar, exceptions, departures)


def fetch_stop(gateway, agency, key, stop):
    response = requests.get(
        f"https://{gateway}/real-time/{agency}/predictions",
        params={"stop": stop}, headers={"Authorization": key, "Accept": "application/json"},
        timeout=(3, 6),
    )
    response.raise_for_status()
    payload = response.json()
    groups = payload.get("data") if isinstance(payload, dict) and payload.get("success") is not False else None
    
    if not isinstance(groups, dict) or not isinstance(groups.get("predictionsData"), list):
        raise ValueError("Invalid Swiftly predictions response")

    times = defaultdict(set)
    for group in groups["predictionsData"]:
        if not isinstance(group, dict) or str(group.get("stopId")) != stop:
            continue
        for dest in group.get("destinations") or []:
            if not isinstance(dest, dict):
                continue
            for p in dest.get("predictions") or []:
                if not isinstance(p, dict) or p.get("isDeparture") is False or p.get("isCanceled") is True:
                    continue
                try:
                    stamp = int(p["time"])
                    if stamp >= 1_000_000_000_000:  # epoch milliseconds
                        stamp //= 1000
                    if 0 < stamp < 32_503_680_000:  # reject invalid or unsupported epochs
                        times[str(group["routeId"])].add((stamp, str(p.get("tripId") or "")))
                except (TypeError, KeyError, ValueError, OverflowError):
                    continue
    return times


class FeedCache:
    """Per-worker cache with one request at a time per source or stop."""
    def __init__(self):
        self.locks = defaultdict(Lock)
        self.entries = {}

    def cached(self, key, ttl, load, logger, keep_old=False):
        with self.locks[key]:
            expiry, value, checked, failed = self.entries.get(key, (0, None, None, False))
            if monotonic() >= expiry:
                try:
                    value = load()
                    checked, failed = int(time()), False
                except FEED_ERRORS as exc:
                    # Avoid dumping headers, credentials or raw upstream payloads.
                    logger.warning("Unable to refresh %s (%s, HTTP %s)", key, type(exc).__name__, getattr(getattr(exc, "response", None), "status_code", None))
                    
                    if not keep_old:
                        value, checked = None, None
                    failed = True
                self.entries[key] = (monotonic() + (20 if failed else ttl), value, checked, failed)
            return value, checked, failed

    # Retrieve GTFS file every 6 hours
    def catalog(self, config, logger):
        return self.cached("GTFS", 21600, lambda: load_catalog(config["GTFS_SOURCE"]), logger, keep_old=True)

    # Retrieve predictions from the Swiftly API every 30 seconds
    def predictions(self, stops, config, logger):
        def one(stop):
            return stop, self.cached(stop, 30, lambda: fetch_stop(config['SWIFTLY_API_GATEWAY'], config["SWIFTLY_AGENCY_KEY"], config["SWIFTLY_API_KEY"], stop), logger)

        with ThreadPoolExecutor(max_workers=5) as pool:
            return dict(pool.map(one, stops))
