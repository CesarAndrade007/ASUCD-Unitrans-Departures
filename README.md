# Unitrans Route Predictions Dashboard

A Flask departure board for Memorial Union and Silo. Each row shows a route, its boarding platform, and up to three upcoming Swiftly estimates in Davis local time. Open the board at `/` in a fullscreen browser with JavaScript enabled. The red header shows the Davis clock and last successful prediction check. Routes read down the left column and then the right. Narrow displays use one column. The footer dots indicate the current page. There are no rider controls. When the routes need more than one screen, the board advances to the next page every 12 seconds. It fetches predictions every 30 seconds without restarting the rotation.

## Run locally

From this directory, create a virtual environment and install the dependencies.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp -n .template.env .env
```

Set `SWIFTLY_API_KEY` in `.env` to your authorized Unitrans key. Leave `SWIFTLY_AGENCY_KEY=unitrans`. You can also set these variables in your service environment. The application reads credentials server-side.

```sh
flask --app wsgi:app run
```

Open [the departure board](http://127.0.0.1:5000/). With Gunicorn, use `gunicorn wsgi:app`.

## Data sources

The [Unitrans GTFS schedule](https://unitrans.ucdavis.edu/gtfs) supplies routes, trips, stop sequences, and names. The app joins them by GTFS IDs and excludes final stops and stops marked as no-pickup. The default board selects boarding platforms whose names begin with Memorial Union or Silo. Set `TERMINAL_STOP_IDS` to a comma-separated list to override this selection, or `GTFS_SOURCE` to use another schedule ZIP URL or a local path. The route list covers the whole feed, including routes without service today.

For each distinct displayed stop, Flask requests `GET https://api.goswift.ly/real-time/unitrans/predictions?stop=<GTFS stop_id>` with the key in the Authorization header. It matches response groups by route and stop ID, checks trip eligibility when the trip ID is known to GTFS, and removes expired and duplicate times. The checked time records the last successful request (the earliest of the displayed stops). Static timetable times are never presented as live predictions.

GTFS is cached for six hours and predictions for 25 seconds per worker. A failed request is retried on a later refresh. A missing key or failed feed is shown as unavailable. A successful response with no future times is shown as “No upcoming predictions.” The browser hides the board after a failed refresh until it reconnects.

## Tests

```sh
python -m unittest discover -s tests -v
```

Tests use a small GTFS fixture and simulated Swiftly responses. No credentials or network connection are needed to run them.
# ASUCD-Unitrans-Route-Predictions
