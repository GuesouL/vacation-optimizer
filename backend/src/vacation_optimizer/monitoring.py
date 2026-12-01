"""Error reports to Sentry, so a crash on the server reaches us before a user has to.

Off unless SENTRY_DSN is set (on Render), so local runs and tests send nothing.

Privacy is set to "tell us what broke, not who it broke for", matching /privacy:
no user info, no request bodies (they hold PTO and kids' names), no local variable
values in stack traces, no SQL parameters. `scrub` is a second lock on the same
door: it strips headers, cookies and body from every event before it leaves.
"""

import os

import sentry_sdk


def scrub(event, hint):
    request = event.get("request") or {}
    for key in ("headers", "cookies", "data", "query_string"):
        request.pop(key, None)
    event.pop("user", None)
    return event


def start() -> bool:
    dsn = os.environ.get("SENTRY_DSN")
    if not dsn:
        return False
    sentry_sdk.init(
        dsn=dsn,
        environment=os.environ.get("SENTRY_ENVIRONMENT", "production"),
        traces_sample_rate=0,  # errors only; performance tracing would use the free quota fast
        data_collection={
            "user_info": False,
            "http_bodies": [],
            "stack_frame_variables": False,
            "database_query_data": False,
        },
        before_send=scrub,
    )
    return True
