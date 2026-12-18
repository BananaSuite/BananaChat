"""Application factory."""

from __future__ import annotations

import ipaddress
import logging
import math
import secrets
import sqlite3
from datetime import timedelta

from flask import Flask, Request, flash, g, render_template, request, session
from flask.json.provider import DefaultJSONProvider
from werkzeug.routing import IntegerConverter
from werkzeug.exceptions import HTTPException, RequestEntityTooLarge
from werkzeug.middleware.proxy_fix import ProxyFix

from bananachat import PRODUCT_NAME, __version__, assets, db
from bananachat.config import Config, load_config, log_warnings
from bananachat.db import settings as site_settings
from bananachat.db import users
from bananachat.i18n import LANGUAGE_NAMES, browser_catalog, negotiate, translate, translate_html
from bananachat import security
from bananachat.logs import configure_logging, record_exception

DEFAULT_BODY_LIMIT = 2 * 1024 * 1024

log = logging.getLogger("bananachat")


class InvalidJSONText(ValueError):
    """A JSON document carrying text that is not valid Unicode (a lone surrogate)."""


class _RequestJSONProvider(DefaultJSONProvider):
    """Reject non-finite numbers, invalid Unicode and documents too deep for request handlers."""

    @staticmethod
    def _invalid_constant(value):
        raise ValueError(f"Invalid JSON number: {value}")

    @staticmethod
    def _finite_float(value):
        number = float(value)
        if not math.isfinite(number):
            raise ValueError("JSON number is outside the supported range")
        return number

    def loads(self, value, **kwargs):
        kwargs.setdefault("parse_constant", self._invalid_constant)
        kwargs.setdefault("parse_float", self._finite_float)
        try:
            result = super().loads(value, **kwargs)
        except RecursionError as error:
            raise ValueError("JSON is nested too deeply") from error
        # Iterator frames bound traversal memory independently of array length.
        # Flask catches ValueError and returns its normal malformed-JSON error.
        frames = [iter((result,))]
        marker = object()
        while frames:
            item = next(frames[-1], marker)
            if item is marker:
                frames.pop()
            elif isinstance(item, (dict, list)):
                if len(frames) > 64:
                    raise ValueError("JSON is nested too deeply")
                frames.append(iter([*item.keys(), *item.values()] if isinstance(item, dict) else item))
            elif isinstance(item, str) and not item.isascii():
                # JSON escapes can carry lone surrogates ("\ud800"), which nothing can store or send on.
                try:
                    item.encode("utf-8")
                except UnicodeEncodeError:
                    raise InvalidJSONText("JSON text must be valid Unicode") from None
        return result


class _SqliteInt(IntegerConverter):
    """``<int:...>`` limited to what SQLite stores (64-bit signed)."""

    def __init__(self, map, *args, **kwargs):
        kwargs.setdefault("max", 2 ** 63 - 1)
        super().__init__(map, *args, **kwargs)


class _Request(Request):
    """Refuse a body sent without Content-Length (chunked) once it reaches the view's limit.

    Werkzeug cuts such a body at the limit without an error, so a view would see
    the start of the body and report it as invalid instead of too large.
    """

    def get_data(self, cache=True, as_text=False, parse_form_data=False):
        data = super().get_data(cache=cache, parse_form_data=parse_form_data)
        limit = self.max_content_length
        if self.content_length is None and limit is not None and len(data) >= limit:
            raise RequestEntityTooLarge()
        return data.decode(errors="replace") if as_text else data


def create_app(config: Config | None = None, *, testing: bool = False) -> Flask:
    config = config or load_config()
    configure_logging(config)
    log_warnings(config)

    app = Flask(__name__, template_folder="templates", static_folder="static",
                static_url_path=f"/static/v{assets.revision()}")

    @app.get("/static/<path:filename>", endpoint="static_legacy")
    def legacy_static(filename):
        # Keep older asset links usable; current pages use the versioned tree.
        response = app.send_static_file(filename)
        response.headers["Cache-Control"] = "no-cache, max-age=0"
        response.headers.pop("Expires", None)
        return response
    app.request_class = _Request
    app.json_provider_class = _RequestJSONProvider
    app.json = app.json_provider_class(app)
    app.config.update(
        BC=config,
        TESTING=testing,
        SECRET_KEY=config.secret_key,
        SESSION_COOKIE_NAME=config.session_cookie_name,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SECURE=config.secure_cookies,
        SESSION_COOKIE_SAMESITE="Lax",
        # The cookie of a "Keep me signed in" session; any other ends with the browser (security.login).
        PERMANENT_SESSION_LIFETIME=timedelta(days=max(config.session_days, config.remember_days)),
        MAX_CONTENT_LENGTH=DEFAULT_BODY_LIMIT,
        MAX_FORM_MEMORY_SIZE=DEFAULT_BODY_LIMIT,
        JSON_SORT_KEYS=False,
        SEND_FILE_MAX_AGE_DEFAULT=timedelta(hours=12),
    )
    if not config.secret_key:
        raise RuntimeError("A secret key is required.")
    if config.proxy_mode:
        app.wsgi_app = _trust_local_proxy(ProxyFix(app.wsgi_app, x_for=config.proxy_hops, x_proto=1, x_host=1),
                                          app.wsgi_app)

    db.configure(config.database_path)
    db.init_db()
    security.install_session_interface(app)
    _announce_setup(config)

    _install_hooks(app)
    _install_template_helpers(app)
    _install_error_handlers(app)

    from bananachat.web import register_blueprints
    from bananachat.services import housekeeping  # noqa: F401  (registers core background jobs)
    from bananachat.services import limits  # noqa: F401  (registers the limit jobs)
    from bananachat.services import community  # noqa: F401  (registers the community-consent job)
    from bananachat.services import subscription_extension, subscription_pool
    subscription_extension.configure(app)
    subscription_pool.ensure_registered()
    # Every <int:...> id is an SQLite integer: a larger one answers 404 instead of overflowing in a query.
    app.url_map.converters["int"] = _SqliteInt
    register_blueprints(app)
    # Never hand a connection opened here to forked worker processes.
    db.close_thread_connection()
    return app


def start_background_services(app: Flask) -> None:
    """Run periodic jobs in this process if it wins leadership (see services.background)."""
    from bananachat.services import background
    background.start(app)


def _trust_local_proxy(with_proxy_headers, direct):
    """Read X-Forwarded-* only on connections that come from this machine.

    A client that reaches the port directly could otherwise choose its own
    address and sidestep every per-address limit.
    """
    def dispatch(environ, start_response):
        peer = environ.get("REMOTE_ADDR", "")
        try:
            local = ipaddress.ip_address(peer).is_loopback
        except ValueError:
            local = False
        return (with_proxy_headers if local else direct)(environ, start_response)
    return dispatch


def _announce_setup(config: Config) -> None:
    """Tell the operator how to create the first administrator."""
    if site_settings.get().get("setup_done"):
        return
    import os
    if os.environ.get("BC_SETUP_TOKEN"):
        log.warning("Setup is not complete. Open the site and use BC_SETUP_TOKEN from the configuration file.")
    else:
        log.warning("Setup is not complete. Open the site and enter this installation token: %s", config.setup_token)


# ----- request lifecycle ----------------------------------------------------

# Blueprints that authenticate their own bearer tokens before reading a body (and skip CSRF).
_TOKEN_BLUEPRINTS = frozenset({"api_v1", "worker_api", "remote_api"})


def _may_send_large_body(view=None) -> bool:
    """Whether this request may use its view's larger body limit: before CSRF reads a form, only callers the
    view can serve get it (a signed-in account, an administrator for administration pages, or a bearer
    token checked by its own blueprint); anyone else is held to the default limit."""
    if request.blueprint in _TOKEN_BLUEPRINTS:
        return True
    user = security.current_user()
    if user is None:
        return False
    if user["role"] != "admin" and (request.endpoint or "").startswith("admin."):
        return False
    serves = getattr(view, "body_limit_serves", None)
    return serves is None or bool(serves(user))


def _install_hooks(app: Flask) -> None:
    @app.before_request
    def prepare_request():
        g.request_id = secrets.token_hex(4)
        g.csp_nonce = secrets.token_urlsafe(16)
        view = app.view_functions.get(request.endpoint)
        limit = getattr(view, "body_limit", None)
        if callable(limit):
            limit = limit(app.config["BC"])

        if request.endpoint in ("static", "static_legacy"):
            return None
        g.settings = site_settings.get()
        security.load_current_user()  # reads no body
        if limit and (limit <= DEFAULT_BODY_LIMIT or _may_send_large_body(view)):
            request.max_content_length = limit
            request.max_form_memory_size = limit
        g.lang = _language()
        if security.idle_signed_out():
            # Shown on the next page, the sign-in page that replaces what was on the screen.
            flash(translate(g.lang, "auth.idle_signed_out", minutes=app.config["BC"].idle_minutes), "info")

        if not g.settings.get("setup_done") and request.endpoint not in ("auth.setup", "core.health",
                                                                           "core.status_report", "core.set_language"):
            from flask import redirect, url_for
            if security.wants_json():
                return security.json_error("Initial setup has not been completed.", 503, "setup_required")
            return redirect(url_for("auth.setup"))

        security.check_csrf()
        # Maintenance mode and inference outages never close the site: pages
        # stay reachable and show a banner; only starting new answers is
        # refused (see services.status).
        return None

    @app.after_request
    def secure_response(response):
        response = security.hold_large_response(response)
        _security_headers(response)
        return response

    @app.teardown_request
    def release_database(_error=None):
        security.release_download_place()
        db.release_thread_connection()


def _language() -> str:
    user = security.current_user()
    if user is not None:
        preference = users.get_preferences(user["id"]).get("interface_language")
        if preference in LANGUAGE_NAMES:
            return preference
    chosen = session.get("language")
    if chosen in LANGUAGE_NAMES:
        return chosen
    from flask import current_app
    return negotiate(request.headers.get("Accept-Language"), current_app.config["BC"].default_language)


def _security_headers(response) -> None:
    nonce = getattr(g, "csp_nonce", "")
    # Pages whose forms continue to another site (linking BananaWiki Hosting) name it here.
    form_action = " ".join(("'self'", *getattr(g, "form_action_origins", ())))
    csp = (
        "default-src 'self'; "
        f"script-src 'self' 'nonce-{nonce}'; "
        f"style-src 'self' 'nonce-{nonce}'; "
        "img-src 'self' data: blob:; media-src 'self' blob:; font-src 'self'; connect-src 'self'; "
        f"form-action {form_action}; frame-ancestors 'none'; frame-src 'none'; object-src 'none'; base-uri 'none'; "
        "manifest-src 'self'; worker-src 'self' blob:"
    )
    headers = response.headers
    if "Content-Disposition" in headers:
        # A file (attachment, export): opened on its own it runs nothing and gets no origin.
        csp = "default-src 'none'; sandbox"
    headers.setdefault("Content-Security-Policy", csp)
    headers.setdefault("X-Content-Type-Options", "nosniff")
    headers.setdefault("X-Frame-Options", "DENY")
    headers.setdefault("Referrer-Policy", "same-origin")
    headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
    microphone = "(self)" if request.endpoint == "chat.session" else "()"
    headers.setdefault("Permissions-Policy", f"camera=(), microphone={microphone}, geolocation=(), payment=()")
    if request.is_secure:
        headers.setdefault("Strict-Transport-Security", "max-age=31536000")
    if response.mimetype == "text/html":
        headers.setdefault("Cache-Control", "private, no-store")


# ----- templates ------------------------------------------------------------

def _install_template_helpers(app: Flask) -> None:
    from bananachat import formatting

    app.jinja_env.globals.update(
        product_name=PRODUCT_NAME,
        product_version=__version__,
        csrf_token=security.csrf_token,
        form_token=security.form_token,
        idle_seconds=security.idle_seconds,
        language_names=LANGUAGE_NAMES,
    )
    app.jinja_env.filters.update(
        timeago=formatting.timeago,
        datetime=formatting.datetime_text,
        datetime_html=formatting.datetime_html,
        time_html=formatting.time_html,
        local_time=formatting.local_time,
        pretty_json=formatting.pretty_json,
        break_points=formatting.break_points,
        number=formatting.number,
        credits=formatting.credits,
        tokens=formatting.tokens,
        compact=formatting.compact,
        token_input=formatting.token_input,
        time_text=formatting.time_text,
        time_left=formatting.time_left,
        time_left_html=formatting.time_left_html,
        filesize=formatting.filesize,
        primary_foreground=formatting.primary_foreground,
    )

    from bananachat.web import easter_eggs as easter_egg_views

    @app.context_processor
    def inject():
        config = app.config["BC"]
        settings = getattr(g, "settings", None) or {}
        language = getattr(g, "lang", config.default_language)
        user = getattr(g, "user", None)
        prefs = users.get_preferences(user["id"]) if user is not None else dict(users.PREFERENCE_DEFAULTS)
        theme = prefs["theme_mode"] if prefs["theme_mode"] in ("dark", "light") else (
            settings.get("default_theme_mode") if settings.get("default_theme_mode") in ("dark", "light") else "dark")
        palette = site_settings.palette(settings, theme)
        overrides = {"bg": prefs["custom_bg"], "text": prefs["custom_text"], "primary": prefs["custom_primary"],
                     "secondary": prefs["custom_secondary"], "accent": prefs["custom_accent"],
                     "sidebar": prefs["custom_sidebar"]}
        palette.update({key: value for key, value in overrides.items() if value})

        def t(key, **params):
            return translate(language, key, **params)

        def t_html(key, **params):
            return translate_html(language, key, **params)

        return {
            "config": config,
            "settings": settings,
            "site_name": settings.get("site_name") or PRODUCT_NAME,
            "current_user": user,
            "acting": security.acting() if user is not None else None,
            "is_admin": bool(user and user["role"] == "admin"),
            "lang": language,
            "t": t,
            "t_html": t_html,
            "js_strings": browser_catalog(language),
            "csp_nonce": getattr(g, "csp_nonce", ""),
            "prefs": prefs,
            "bm_mode": users.bm_mode(user, settings),
            "bm_mode_switchable": users.bm_mode_switchable(user, settings),
            "easter_eggs": users.easter_eggs(prefs, settings),
            "banana_eggs": easter_egg_views.page_config(settings, user, prefs, language),
            "theme": theme,
            "palette": palette,
            "source_url": config.source_url,
            "images_enabled": config.images_enabled,
            "status_notices": _status_notices(),
        }


def _status_notices():
    from bananachat.services import status
    try:
        return status.notices()
    except Exception:  # noqa: BLE001 - a status problem must never break page rendering
        log.warning("Could not compute the service status", exc_info=True)
        return []


# ----- errors ---------------------------------------------------------------

def _install_error_handlers(app: Flask) -> None:
    def respond(code: int, message: str | None = None):
        if security.wants_json():
            codes = {400: "bad_request", 401: "auth_required", 403: "forbidden", 404: "not_found",
                     405: "method_not_allowed", 413: "too_large", 415: "unsupported_media_type",
                     429: "rate_limited", 500: "server_error", 503: "unavailable"}
            text = message or _default_message(code)
            return security.json_error(text, code, codes.get(code, "error"))
        try:
            return render_template("errors/error.html", code=code, message=message), code
        except Exception:  # the error page itself failed (e.g. database down)
            log.exception("Rendering the error page failed")
            return f"<!doctype html><title>{code}</title><h1>{code}</h1>", code

    @app.errorhandler(security.CSRFError)
    def csrf_failed(_error):
        return respond(400, translate(security.error_language(), "errors.csrf_expired"))

    @app.errorhandler(RequestEntityTooLarge)
    def too_large(_error):
        return respond(413)

    @app.errorhandler(HTTPException)
    def http_error(error):
        if error.code is None or error.code < 400:
            return error
        message = error.description if error.code in (400, 403, 409, 415) and error.description and \
            not error.description.startswith(("The browser", "You don't", "The server")) else None
        return respond(error.code, message)

    @app.errorhandler(sqlite3.Error)
    def database_error(error):
        if db.is_unavailable(error):
            log.error("Database unavailable: %s", error)
            response = respond(503, translate(security.error_language(), "errors.storage_unavailable"))
            response = app.make_response(response)
            response.headers["Retry-After"] = "30"
            return response
        record_exception(app.config["BC"], error)
        return respond(500)

    @app.errorhandler(Exception)
    def unexpected(error):
        record_exception(app.config["BC"], error)
        return respond(500)


ERROR_KEYS = {400: "bad_request", 401: "unauthorized", 403: "forbidden", 404: "not_found", 405: "not_allowed", 415: "bad_request",
              413: "too_large", 429: "rate_limited", 500: "server_error", 503: "unavailable"}


def _default_message(code: int) -> str:
    key = ERROR_KEYS.get(code)
    return translate(security.error_language(), f"errors.{key}_text") if key else "Error."
