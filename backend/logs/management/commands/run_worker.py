import signal

from django.core.management.base import BaseCommand

from logs import worker


class Command(BaseCommand):
    help = "Run the background ingestion worker (stops cleanly on SIGINT/SIGTERM)."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Process queued jobs, then exit.")
        parser.add_argument("--poll", type=float, default=2.0, help="Seconds between polls.")

    def handle(self, *args, **options):
        stop = {"flag": False}

        def request_stop(signum, frame):
            stop["flag"] = True

        signal.signal(signal.SIGINT, request_stop)
        signal.signal(signal.SIGTERM, request_stop)
        self.stdout.write("Worker started.")
        handled = worker.run(
            poll_seconds=options["poll"], once=options["once"], should_stop=lambda: stop["flag"]
        )
        self.stdout.write(f"Worker stopped after {handled} job(s).")
