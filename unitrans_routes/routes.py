from datetime import datetime
from zoneinfo import ZoneInfo

from flask import Blueprint, current_app, make_response, render_template, url_for

main = Blueprint("main", __name__)

TZ = ZoneInfo("America/Los_Angeles")
def local_time(stamp):
    return datetime.fromtimestamp(stamp, TZ)

@main.get("/")
def index():
    return render_board("memorial-union", rotate=True)


@main.get("/memorial-union", strict_slashes=False)
def memorial_union():
    return render_board("memorial-union")


@main.get("/silo", strict_slashes=False)
def silo():
    return render_board("silo")


# Display name, stop ID override, current endpoint, next endpoint.
TERMINALS = {
    "memorial-union": (
        "Memorial Union",
        "MEMORIAL_UNION_STOP_IDS",
        "main.memorial_union",
        "main.silo"
    ),
    "silo": (
        "Silo",
        "SILO_STOP_IDS",
        "main.silo",
        "main.memorial_union"
    ),
}


def stop_ids(value):
    return {part.strip() for part in value.split(",") if part.strip()}


def service_label(now, origins):
    if origins is None:
        return "Schedule unavailable"

    # Use the same GTFS day origin as Catalog.service_days(), including DST.
    today_origin = int(now.replace(hour=12, minute=0, second=0, microsecond=0).timestamp()) - 43200
    active_ids = sorted(service for service, starts in origins.items() if today_origin in starts)
    if not active_ids:
        return "No service listed for today"
    weekday = now.strftime("%A")
    return f"{weekday} Schedule"


def trip_times(catalog, origins, trip, stop):
    service = catalog.trips[trip].get("service_id")
    return (start + seconds for start in origins.get(service, ())
            for seconds in catalog.departures.get((trip, stop), ()))


def render_board(terminal, rotate=False):
    name, override_key, endpoint, next_endpoint = TERMINALS[terminal]
    cfg = current_app.config

    feeds = current_app.extensions["departure_feeds"]

    catalog, _, catalog_failed = feeds.catalog(cfg, current_app.logger)

    boardable = catalog.boardable if catalog else {}
    stops = catalog.stops if catalog else {}
    served = {s for _, s in boardable}
    override = stop_ids(cfg.get(override_key, ""))
    if override:
        selected = served & override
    else:
        selected = {s for s in served if stops[s].strip().casefold().startswith(name.casefold())}
        allowed = stop_ids(cfg["TERMINAL_STOP_IDS"])
        if allowed:
            selected &= allowed

    live = feeds.predictions(sorted(selected), cfg, current_app.logger) if selected and cfg["SWIFTLY_API_KEY"] else {}
    now = datetime.now(TZ)

    origins = catalog.service_days(now) if catalog else {}
    cards = []

    for (route, stop), eligible in boardable.items():
        if stop not in selected:
            continue
        times, _, _ = live.get(stop, (None, None, True))
        events = times.get(route, ()) if times is not None else ()
        next_live = min(((stamp, trip) for stamp, trip in events
                         if stamp >= now.timestamp() and (trip not in catalog.trips or trip in eligible)),
                        default=None)
        
        scheduled, selected_trip = None, None
        if next_live:
            predicted, selected_trip = next_live

            # A live-only trip can still have an ETA when its timetable is unavailable.
            if selected_trip in eligible:
                candidates = trip_times(catalog, origins, selected_trip, stop)
                scheduled = min((t for t in candidates if abs(t - predicted) < 43200),
                                key=lambda t: abs(t - predicted), default=None)
        else:
            predicted = None
            upcoming = ((t, trip) for trip in eligible for t in trip_times(catalog, origins, trip, stop)
                        if t >= now.timestamp())
            scheduled, selected_trip = min(upcoming, default=(None, None))

        info = catalog.routes[route]
        trip_info = catalog.trips.get(selected_trip, {})
        cards.append(
            dict(
                route=info["name"], color=info["color"], stop=stops[stop],
                destination=info["destination"] or trip_info.get("trip_headsign") or "—",
                scheduled=local_time(scheduled) if scheduled is not None else None,
                predicted=local_time(predicted) if predicted is not None else None,
                unavailable=times is None
            )
        )
        
    cards.sort(key=lambda c: (c["route"].casefold(), c["stop"].casefold()))
    stamps = [checked for _, checked, _ in live.values() if checked is not None]

    response = make_response(
        render_template(
            "base.html",
            cards=cards,
            service_label=service_label(now, origins if catalog else None),
            terminal_name=name,
            rotate=rotate,
            board_url=url_for(endpoint),
            next_board_url=url_for(next_endpoint),
            current_time=now,
            updated=local_time(min(stamps)) if stamps else None,
            configured=bool(cfg["SWIFTLY_API_KEY"]), catalog_failed=catalog_failed, has_catalog=catalog is not None,
            feed_failed=any(failed for _, _, failed in live.values())
        )
    )
    
    response.cache_control.no_store = True
    return response
