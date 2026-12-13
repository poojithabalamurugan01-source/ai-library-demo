#!/bin/sh
# Startup command for Azure App Service (Linux, Python).
# Set it in the portal as:  sh startup.sh
gunicorn --bind=0.0.0.0:${PORT:-8000} --workers 1 --timeout 180 -k uvicorn.workers.UvicornWorker app.main:app
