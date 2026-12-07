"""Service layer for the deployed app: live forecasts, anonymous feedback, monitoring.

Framework-free on purpose, so it can be tested without a web server. The web API in
``kenya_rain.api`` is a thin wrapper around it.
"""
