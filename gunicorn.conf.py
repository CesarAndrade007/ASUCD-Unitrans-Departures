chdir = "/opt/websites/unitrans-departures"
bind = "0.0.0.0:8001"
wsgi_app = "unitrans_departures:create_app()"

user = "unitrans-departures"
group = "unitrans-departures"

workers = 5
threads = 4
worker_class = "gthread"

timeout = 200
graceful_timeout = 60

max_requests = 5000
max_requests_jitter = 200
limit_request_field_size = 32768

accesslog = "/var/log/unitrans-departures/access.log"
errorlog = "/var/log/unitrans-departures/error.log"
loglevel = "debug"

capture_output = True
enable_stdio_inheritance = True

proc_name = "unitrans-departures"
preload_app = True