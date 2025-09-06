web: gunicorn wsgi:application --workers 4 --bind 0.0.0.0:$PORT --timeout 120 --log-level=debug --access-logfile -
worker: python worker.py
