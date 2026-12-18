"""Runtime configuration read from ``BC_*`` environment variables.

Every setting has a safe default, so an installation keeps working when an
update introduces a new option. Invalid values are replaced by the default
(or clamped into range) and reported through ``Config.warnings``. Invalid
backend endpoints are disabled so prompts and credentials cannot be sent to
a different service while the operator corrects the configuration.
"""

from __future__ import annotations

import dataclasses
import hashlib
import hmac
import ipaddress
import logging
import math
import os
import re
import secrets
import stat
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SOURCE_URL = "https://github.com/BananaSuite/BananaChat"
SUPPORTED_LANGUAGES = ("it", "en", "de")
LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}
DEFAULT_OLLAMA_URL = "http://127.0.0.1:11434"
# What the deprecated BC_*_ALLOW_INSECURE_TAILSCALE flags add to the insecure networks.
TAILSCALE_NETWORKS = ("100.64.0.0/10", "fd7a:115c:a1e0::/48")
# The only ranges BC_*_INSECURE_NETWORKS may name, so a bearer token sent over
# plain HTTP never crosses the public internet: loopback, RFC 1918, the RFC 6598
# shared address space (carrier-grade NAT and overlay VPNs such as Tailscale)
# and IPv6 unique local addresses. Link-local ranges are left out: an IPv6 one
# needs a zone index that URLs here cannot carry, and 169.254.0.0/16 is rarely
# a network chosen for a service (cloud metadata services answer there). Some
# allowed ranges hold such services too (100.100.100.200 in 100.64.0.0/10), so
# only an address the operator writes in the URL can match.
PRIVATE_NETWORKS = tuple(ipaddress.ip_network(text) for text in (
    "127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "100.64.0.0/10", "::1/128", "fc00::/7"))

_TRUE = {"1", "true", "yes", "on"}
_FALSE = {"0", "false", "no", "off", ""}


class _Reader:
    """Parse environment values, collecting a warning for each invalid one."""

    def __init__(self, environ):
        self.environ = environ
        self.warnings: list[str] = []

    def raw(self, name, default=""):
        value = self.environ.get(name)
        return default if value is None else value.strip()

    def text(self, name, default=""):
        return self.raw(name, default)

    def flag(self, name, default=False):
        value = self.raw(name, "").lower()
        if value == "":
            return default
        if value in _TRUE:
            return True
        if value in _FALSE:
            return False
        self.warnings.append(f"{name}={value!r} is not a boolean (use 1/0, true/false, yes/no, on/off); using {int(default)}.")
        return default

    def integer(self, name, default, minimum=None, maximum=None):
        text = self.raw(name, "")
        if text == "":
            return default
        try:
            value = int(text)
        except ValueError:
            self.warnings.append(f"{name}={text!r} is not an integer; using {default}.")
            return default
        return self._clamp(name, value, minimum, maximum)

    def number(self, name, default, minimum=None, maximum=None):
        text = self.raw(name, "")
        if text == "":
            return float(default)
        try:
            value = float(text)
        except ValueError:
            value = math.nan
        if not math.isfinite(value):
            self.warnings.append(f"{name}={text!r} is not a finite number; using {default}.")
            return float(default)
        return float(self._clamp(name, value, minimum, maximum))

    def optional_flag(self, name):
        """A boolean that may be left unset (``None``)."""
        value = self.raw(name, "").lower()
        if value == "":
            return None
        if value in _TRUE:
            return True
        if value in _FALSE:
            return False
        self.warnings.append(f"{name}={value!r} is not a boolean (use 1/0, true/false, yes/no, on/off); ignoring it.")
        return None

    def choice(self, name, default, choices):
        value = self.raw(name, default).lower() or default
        if value not in choices:
            self.warnings.append(f"{name}={value!r} must be one of {', '.join(choices)}; using {default!r}.")
            return default
        return value

    def _clamp(self, name, value, minimum, maximum):
        if minimum is not None and value < minimum:
            self.warnings.append(f"{name}={value} is below the minimum {minimum}; using {minimum}.")
            return minimum
        if maximum is not None and value > maximum:
            self.warnings.append(f"{name}={value} is above the maximum {maximum}; using {maximum}.")
            return maximum
        return value


@dataclass(frozen=True)
class Config:
    # Networking
    host: str = "127.0.0.1"
    port: int = 8000
    proxy_mode: bool = False
    proxy_hops: int = 1
    environment: str = "production"
    debug: bool = False

    # Storage
    instance_dir: Path = REPO_ROOT / "instance"
    database_path: Path = REPO_ROOT / "instance" / "bananachat.db"
    log_file: Path | None = None
    logging_level: str = "verbose"
    log_format: str = "text"
    maintenance_file: Path | None = None

    # Security
    secret_key: str = ""
    setup_token: str = ""
    session_cookie_name: str = "bc_session"
    secure_cookies: bool = False
    session_days: int = 7
    # "Keep me signed in": how long such a session lasts without use (its cookie outlives the browser).
    remember_days: int = 30
    # Any other session ends after this many minutes without activity (a shared or public computer); 0: never.
    idle_minutes: int = 10
    # Sign-in and sign-up throttling per client address (an IPv4 address or an
    # IPv6 /64). A browser that signed in to an account before has its own limits.
    login_attempts_per_minute: int = 60
    login_failures_per_address: int = 20
    login_failures_per_account: int = 10
    signups_per_hour: int = 30
    signup_failures_per_hour: int = 20
    password_hash_method: str = "auto"  # noqa: S105 - the name of a hashing scheme, not a password
    min_form_seconds: float = 0.4
    # Sign in with BananaWiki Hosting (OAuth 2.0 client of the hosting portal); empty when off or invalid.
    hosting_oauth_url: str = ""
    hosting_oauth_client_id: str = ""
    hosting_oauth_client_secret: str = field(default="", repr=False)

    # Interface
    default_language: str = "it"
    source_url: str = DEFAULT_SOURCE_URL

    # Customization uploads
    background_max_bytes: int = 4 * 1024 * 1024
    background_max_pixels: int = 16_000_000
    background_max_dimension: int = 2560

    # Chat input limits
    chat_max_files: int = 4
    chat_max_request_bytes: int = 8 * 1024 * 1024
    chat_max_image_bytes: int = 5 * 1024 * 1024
    chat_max_document_bytes: int = 5 * 1024 * 1024
    chat_max_text_bytes: int = 1024 * 1024
    chat_max_extracted_chars: int = 200_000
    chat_max_image_pixels: int = 20_000_000
    chat_max_image_dimension: int = 2048
    chat_max_session_attachment_bytes: int = 40 * 1024 * 1024
    chat_max_account_attachment_bytes: int = 1024 * 1024 * 1024
    chat_max_account_text_bytes: int = 1024 * 1024 * 1024
    chat_max_context_chars: int = 300_000
    chat_max_context_images: int = 8
    chat_max_message_bytes: int = 100 * 1024
    chat_max_response_bytes: int = 1024 * 1024
    chat_max_history_messages: int = 100

    # Inference
    ollama_url: str = "http://127.0.0.1:11434"
    ollama_api_key: str = ""
    # Sent instead of ollama_api_key for model downloads and deletions, when the
    # compute gateway requires a separate management token.
    ollama_management_api_key: str = ""
    inference_local: bool | None = None
    ollama_sync_interval: int = 60
    keep_alive: int = 0
    ollama_model_dir: str = ""
    min_free_disk_gb: float = 2.0
    http_threads: int = 16
    # Threads on top of http_threads for large responses read slowly (security.hold_large_response).
    download_threads: int = 8
    # Seconds a response write may wait for a client that stopped reading (0: forever); see bananachat.write_timeout.
    write_timeout: int = 120
    # A request body that stalls this many seconds, or arrives slower than body_min_kbps, ends the request (0: off).
    body_stall_timeout: int = 20
    body_min_kbps: int = 32
    max_concurrent: int = 4
    # Requests to hosted models (external providers, Claude, Codex) at the same time; they use no local capacity.
    max_concurrent_hosted: int = 16
    max_queue_depth: int = 50
    queue_timeout: int = 120
    generation_timeout: int = 300
    inference_read_timeout: int = 30
    first_token_timeout: int = 180
    max_output_tokens: int = 8192
    max_num_ctx: int = 32768
    min_free_memory_mb: int = 256
    compute_snapshot_interval: int = 30
    inference_outage_mode: str = "shutdown"
    inference_health_interval: int = 15
    inference_health_failures: int = 3
    inference_fallback_url: str = ""
    inference_fallback_api_key: str = ""
    workers_enabled: bool = False
    worker_claim_timeout: int = 20
    # Maintenance access to worker PCs (SSH, VNC, RDP, a built-in terminal) through tunnels the workers open.
    worker_remote_access: bool = False
    worker_subnet: str = "10.77.0.0/16"
    worker_tunnels_per_process: int = 4
    # Operator-installed subscription adapters; unset keeps that provider disconnected.
    claude_extension: str = ""
    claude_code_config: str = ""
    codex_extension: str = ""
    codex_cli_config: str = ""
    subscription_probe_interval: int = 120

    # Retention
    no_history_ttl_hours: int = 24
    deleted_chat_retention_days: int = 30
    metrics_retention_days: int = 30

    # Image generation
    image_backend: str = "disabled"
    image_generation_rpm: int = 6
    # Deprecated: credits from before 1.6. Times 1,000, it gives the default of image_tokens_per_generation.
    image_credits_per_generation: float = 5.0
    image_tokens_per_generation: int = 5000
    comfyui_url: str = "http://127.0.0.1:8188"
    comfyui_timeout: float = 30.0
    comfyui_generation_timeout: float = 600.0
    comfyui_queue_timeout: float = 300.0
    comfyui_poll_interval: float = 1.0
    comfyui_sampler: str = "euler"
    comfyui_scheduler: str = "normal"
    comfyui_steps: int = 20
    comfyui_cfg: float = 7.0
    image_credit_reservation_ttl: float = 1200.0
    image_credit_reservation_heartbeat: float = 30.0
    checkpoint_agent_url: str = ""
    checkpoint_agent_token_file: str = ""
    # Private networks (CIDR) where plain HTTP to the agent is accepted.
    checkpoint_agent_insecure_networks: tuple[str, ...] = ()
    # Deprecated alias: TAILSCALE_NETWORKS plus MagicDNS (*.ts.net) names.
    checkpoint_agent_allow_insecure_tailscale: bool = False

    # Agents (sandbox runner on the compute host; see docs/agents.md)
    agents_runner_url: str = ""
    agents_runner_token_file: str = ""
    agents_runner_token: str = ""
    agents_runner_insecure_networks: tuple[str, ...] = ()
    agents_runner_allow_insecure_tailscale: bool = False
    agents_max_upload_bytes: int = 20 * 1024 * 1024
    agents_max_stored_upload_bytes: int = 100 * 1024 * 1024

    warnings: tuple[str, ...] = field(default=(), compare=False)

    # ----- derived values -------------------------------------------------
    @property
    def is_development(self) -> bool:
        return self.environment in {"development", "dev", "test", "testing"}

    @property
    def images_enabled(self) -> bool:
        return self.image_backend == "comfyui"

    @property
    def image_request_timeout(self) -> float:
        """End-to-end budget of one synchronous image request."""
        return self.comfyui_queue_timeout + self.comfyui_generation_timeout + self.comfyui_timeout * 5 + 120.0

    @property
    def background_upload_dir(self) -> Path:
        return self.instance_dir / "customization" / "backgrounds"

    @property
    def audio_dir(self) -> Path:
        return self.instance_dir / "audio"

    @property
    def error_log(self) -> Path:
        return self.instance_dir / "errors.log"

    @property
    def model_recovery_file(self) -> Path:
        return self.instance_dir / ".model-recovery.json"

    @property
    def ollama_is_local(self) -> bool:
        """Whether Ollama runs on this machine (its memory, disk and GPU are ours).

        ``BC_INFERENCE_LOCAL`` decides when set. Otherwise a bearer token means
        a compute gateway (the documented SSH tunnel is a loopback URL with a
        token) and any other host is remote; only a loopback URL without a
        token is a local Ollama.
        """
        if self.inference_local is not None:
            return self.inference_local
        if self.ollama_api_key:
            return False
        return (urlsplit(self.ollama_url).hostname or "").lower() in LOOPBACK_HOSTS

    @property
    def hosting_oauth_configured(self) -> bool:
        """Whether sign-in with BananaWiki Hosting has a complete, valid configuration."""
        return bool(self.hosting_oauth_url and self.hosting_oauth_client_id and self.hosting_oauth_client_secret)

    @property
    def fallback_enabled(self) -> bool:
        return self.inference_outage_mode == "fallback" and bool(self.inference_fallback_url)

    def replace(self, **changes) -> "Config":
        return dataclasses.replace(self, **changes)


def _http_url_parts(value: str, *, parameters=False):
    """Validate a configured HTTP URL before any hostname or port is used."""
    if not value or len(value) > 4096 or "\\" in value or any(char.isspace() or ord(char) < 32
                                                            or ord(char) == 127 for char in value):
        raise ValueError("Invalid HTTP URL")
    parts = urlsplit(value)
    port = parts.port  # urlsplit alone accepts nonnumeric and out-of-range ports.
    if (parts.scheme not in {"http", "https"} or not parts.hostname or parts.username is not None
            or parts.password is not None or port == 0 or parts.netloc.endswith(":")
            or not parameters and (parts.query or parts.fragment)):
        raise ValueError("Invalid HTTP URL")
    # The HTTP client accepts IDNA hostnames, but requires ASCII request paths.
    # Reject such paths at startup instead of failing midway through inference.
    parts.path.encode("ascii")
    parts.hostname.encode("idna")
    return parts


def _backend_url(r: _Reader, name: str, default: str) -> str:
    value = (r.text(name, default) or default).rstrip("/")
    try:
        _http_url_parts(value)
    except (ValueError, UnicodeError):
        r.warnings.append(f"{name} must be an HTTP(S) URL with a valid port and without credentials, "
                          "spaces, query parameters or a fragment; this backend is disabled.")
        return ""
    return value


def _fallback_url(r: _Reader, primary: str, mode: str) -> str:
    """``BC_INFERENCE_FALLBACK_URL`` checked; empty when fallback cannot be used.

    There is deliberately no default: a web server must never start sending
    requests (and model downloads) to whatever happens to listen on its own
    port 11434 because the compute server went away.
    """
    value = r.text("BC_INFERENCE_FALLBACK_URL").rstrip("/")
    if value:
        value = _backend_url(r, "BC_INFERENCE_FALLBACK_URL", "")
        if value == primary and value and mode == "fallback":
            r.warnings.append("BC_INFERENCE_FALLBACK_URL is the same server as BC_OLLAMA_URL; fallback is disabled.")
            value = ""
    if mode == "fallback" and not value:
        r.warnings.append("BC_INFERENCE_OUTAGE_MODE=fallback needs BC_INFERENCE_FALLBACK_URL; "
                          "using shutdown (new answers pause while the model server is unreachable).")
    return value


def _extension(r: _Reader, name: str, label: str) -> str:
    """An installed adapter module's dotted name; empty, leaving that provider disconnected, when invalid."""
    module = r.text(name)
    if module and not re.fullmatch(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*", module, flags=re.ASCII):
        r.warnings.append(f"{name} must be an installed Python module name; {label} is disabled.")
        return ""
    return module


def _bearer_token(r: _Reader, name: str, url: str) -> str:
    """The token for *url*; never sent in clear text to another machine (HTTPS, or loopback such as an SSH tunnel)."""
    value = r.text(name)
    if not value or not url:
        return ""
    if len(value) > 4096 or not value.isascii() or any(ord(char) < 33 or ord(char) == 127 for char in value):
        r.warnings.append(f"{name} must be an ASCII token without spaces or control characters; it is not sent.")
        return ""
    parts = urlsplit(url)
    if value and parts.scheme == "http" and (parts.hostname or "").lower() not in LOOPBACK_HOSTS:
        r.warnings.append(f"{name} is not sent over plain HTTP to another machine; use https:// or an SSH "
                          "tunnel to 127.0.0.1. That server will reject requests until this is fixed.")
        return ""
    return value


def insecure_network(text: str):
    """*text* (an address or a CIDR network) as a network inside :data:`PRIVATE_NETWORKS`.

    Raises ValueError naming the problem: not an address or network (host bits
    set, a zone index), every address, or not entirely inside a private range.
    """
    try:
        network = None if "%" in text else ipaddress.ip_network(text)
    except ValueError:
        network = None
    if network is None:
        raise ValueError("is not an IP address or network in CIDR notation such as 10.0.0.0/8")
    if network.prefixlen == 0:
        raise ValueError("would accept plain HTTP to every address")
    if not any(network.version == allowed.version and network.subnet_of(allowed) for allowed in PRIVATE_NETWORKS):
        raise ValueError("is not a private network (loopback, 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16, "
                         "100.64.0.0/10 or fc00::/7)")
    return network


def _insecure_networks(r: _Reader, name: str, tailscale: bool) -> tuple[str, ...]:
    """The comma-separated private networks in *name*, plus Tailscale's when the deprecated flag is on.

    Each invalid or public entry is reported and left out; the others still apply.
    """
    networks = []
    for item in r.text(name).split(","):
        item = item.strip()
        if not item:
            continue
        try:
            networks.append(str(insecure_network(item)))
        except ValueError as error:
            r.warnings.append(f"{name} entry {item!r} {error}; ignoring it.")
    if tailscale:
        networks.extend(TAILSCALE_NETWORKS)
    return tuple(dict.fromkeys(networks))


_CLIENT_ID = re.compile(r"[A-Za-z0-9_.~-]{1,128}")


def _hosting_oauth(r: _Reader) -> tuple[str, str, str]:
    """``(portal URL, client id, client secret)`` for sign-in with BananaWiki Hosting, or three empty strings.

    All three are needed. The portal is reached over HTTPS, or plain HTTP to this machine only (a
    development portal), and the secret is never part of a warning.
    """
    url = r.text("BC_HOSTING_OAUTH_URL").rstrip("/")
    client_id = r.text("BC_HOSTING_OAUTH_CLIENT_ID")
    secret = r.text("BC_HOSTING_OAUTH_CLIENT_SECRET")
    off = ("", "", "")
    if not (url or client_id or secret):
        return off
    if not (url and client_id and secret):
        r.warnings.append("Sign-in with BananaWiki Hosting needs BC_HOSTING_OAUTH_URL, BC_HOSTING_OAUTH_CLIENT_ID "
                          "and BC_HOSTING_OAUTH_CLIENT_SECRET; it is off.")
        return off
    try:
        parts = _http_url_parts(url)
    except (ValueError, UnicodeError):
        r.warnings.append("BC_HOSTING_OAUTH_URL must be an HTTP(S) URL with a valid port and without credentials, "
                          "spaces, query parameters or a fragment; sign-in with BananaWiki Hosting is off.")
        return off
    if parts.scheme != "https" and (parts.hostname or "").lower() not in LOOPBACK_HOSTS:
        r.warnings.append("BC_HOSTING_OAUTH_URL must use https:// (plain HTTP only to this machine); sign-in with "
                          "BananaWiki Hosting is off.")
        return off
    if not _CLIENT_ID.fullmatch(client_id):
        r.warnings.append("BC_HOSTING_OAUTH_CLIENT_ID must be the client id the portal issued (letters, digits, "
                          "'_', '-', '.', '~'); sign-in with BananaWiki Hosting is off.")
        return off
    if len(secret) > 4096 or not secret.isascii() or any(ord(char) < 33 or ord(char) == 127 or char == ":"
                                                         for char in secret):
        r.warnings.append("BC_HOSTING_OAUTH_CLIENT_SECRET must be ASCII without spaces, colons or control "
                          "characters; sign-in with BananaWiki Hosting is off.")
        return off
    return url, client_id, secret


def _cookie_name(r: _Reader) -> str:
    """The session cookie's base name. Over HTTPS it is sent as ``__Host-<name>`` (see security.py)."""
    name = r.text("BC_SESSION_COOKIE_NAME", "bc_session") or "bc_session"
    for prefix in ("__Host-", "__Secure-"):
        if name.startswith(prefix):
            r.warnings.append(f"BC_SESSION_COOKIE_NAME must not start with {prefix}: it is added "
                              "automatically when cookies are secure.")
            name = name[len(prefix):] or "bc_session"
    return name


def _path(value, base):
    path = Path(value).expanduser()
    return path if path.is_absolute() else (base / path)


def _worker_subnet(r) -> str:
    """The private IPv4 network whose addresses name worker PCs for remote access (never routed by the OS)."""
    import ipaddress

    value = r.text("BC_WORKER_SUBNET", "10.77.0.0/16") or "10.77.0.0/16"
    try:
        network = ipaddress.IPv4Network(value, strict=False)
        if not network.is_private or not 8 <= network.prefixlen <= 24:
            raise ValueError
    except ValueError:
        r.warnings.append(f"BC_WORKER_SUBNET={value!r} must be a private IPv4 network from /8 to /24; "
                          "using 10.77.0.0/16.")
        return "10.77.0.0/16"
    return str(network)


def load_config(environ=None, *, load_secret=True) -> Config:
    """Build a :class:`Config` from *environ* (defaults to ``os.environ``)."""
    env = os.environ if environ is None else environ
    r = _Reader(env)
    cwd = Path.cwd()

    instance_dir = _path(r.text("BC_INSTANCE_DIR") or str(REPO_ROOT / "instance"), cwd)
    database_path = _path(r.text("BC_DATABASE_PATH") or str(instance_dir / "bananachat.db"), cwd)
    log_file_text = r.text("BC_LOG_FILE")
    log_file = _path(log_file_text, cwd) if log_file_text else instance_dir / "bananachat.log"

    proxy_mode = r.flag("BC_PROXY_MODE", False)
    environment = r.text("BC_ENV", "production").lower() or "production"

    source_url = r.text("BC_SOURCE_URL") or DEFAULT_SOURCE_URL
    try:
        _http_url_parts(source_url, parameters=True)
    except (ValueError, UnicodeError):
        r.warnings.append("BC_SOURCE_URL must be an absolute HTTP(S) URL without credentials; using the default.")
        source_url = DEFAULT_SOURCE_URL

    max_concurrent = r.integer("BC_MAX_CONCURRENT", 4, 1, 128)
    generation_timeout = r.integer("BC_GENERATION_TIMEOUT", 300, 10, 3600)
    comfyui_generation_timeout = r.number("BC_COMFYUI_GENERATION_TIMEOUT", 600, 1, 2400)
    image_credits = r.number("BC_IMAGE_CREDITS_PER_GENERATION", 5, 0, 100000)
    reservation_ttl = max(comfyui_generation_timeout + 360.0, r.number("BC_IMAGE_CREDIT_RESERVATION_TTL", 1200, 60, 86400))
    chat_max_request_bytes = r.integer("BC_CHAT_MAX_REQUEST_MB", 8, 1, 512) * 1024 * 1024
    maintenance = r.text("BANANA_MAINTENANCE_FILE") or r.text("BW_MAINTENANCE_FILE")
    default_language = r.choice("BC_DEFAULT_LANGUAGE", "it", SUPPORTED_LANGUAGES)
    ollama_url = _backend_url(r, "BC_OLLAMA_URL", DEFAULT_OLLAMA_URL)
    outage_mode = r.choice("BC_INFERENCE_OUTAGE_MODE", "shutdown", ("shutdown", "fallback"))
    fallback_url = _fallback_url(r, ollama_url, outage_mode)
    if outage_mode == "fallback" and not fallback_url:
        outage_mode = "shutdown"
    checkpoint_agent_tailscale = r.flag("BC_CHECKPOINT_AGENT_ALLOW_INSECURE_TAILSCALE", False)
    agents_runner_tailscale = r.flag("BC_AGENTS_RUNNER_ALLOW_INSECURE_TAILSCALE", False)
    agents_max_upload_bytes = r.integer("BC_AGENTS_MAX_UPLOAD_MB", 20, 1, 200) * 1024 * 1024
    hosting_url, hosting_client_id, hosting_secret = _hosting_oauth(r)

    config = Config(
        host=r.text("BC_HOST", "127.0.0.1") or "127.0.0.1",
        port=r.integer("BC_PORT", 8000, 1, 65535),
        proxy_mode=proxy_mode,
        proxy_hops=r.integer("BC_PROXY_HOPS", 1, 1, 5),
        environment=environment,
        debug=r.flag("BC_DEBUG", False),
        instance_dir=instance_dir,
        database_path=database_path,
        log_file=log_file,
        logging_level=r.choice("BC_LOGGING_LEVEL", "verbose", ("off", "minimal", "medium", "verbose", "debug")),
        log_format=r.choice("BC_LOG_FORMAT", "text", ("text", "json")),
        maintenance_file=Path(maintenance) if maintenance else None,
        session_cookie_name=_cookie_name(r),
        secure_cookies=r.flag("BC_SECURE_COOKIES", proxy_mode),
        session_days=r.integer("BC_SESSION_DAYS", 7, 1, 365),
        remember_days=r.integer("BC_REMEMBER_DAYS", 30, 1, 365),
        idle_minutes=r.integer("BC_IDLE_MINUTES", 10, 0, 1440),
        login_attempts_per_minute=r.integer("BC_LOGIN_ATTEMPTS_PER_MINUTE", 60, 1, 100000),
        login_failures_per_address=r.integer("BC_LOGIN_FAILURES_PER_ADDRESS", 20, 1, 100000),
        login_failures_per_account=r.integer("BC_LOGIN_FAILURES_PER_ACCOUNT", 10, 1, 1000),
        signups_per_hour=r.integer("BC_SIGNUPS_PER_HOUR", 30, 1, 100000),
        signup_failures_per_hour=r.integer("BC_SIGNUP_FAILURES_PER_HOUR", 20, 1, 100000),
        password_hash_method=r.text("BC_PASSWORD_HASH_METHOD", "auto") or "auto",
        min_form_seconds=r.number("BC_MIN_FORM_SECONDS", 0.4, 0, 30),
        hosting_oauth_url=hosting_url,
        hosting_oauth_client_id=hosting_client_id,
        hosting_oauth_client_secret=hosting_secret,
        default_language=default_language,
        source_url=source_url,
        background_max_bytes=r.integer("BC_BACKGROUND_IMAGE_MAX_MB", 4, 1, 64) * 1024 * 1024,
        background_max_pixels=r.integer("BC_BACKGROUND_IMAGE_MAX_PIXELS", 16_000_000, 100_000, 100_000_000),
        background_max_dimension=r.integer("BC_BACKGROUND_IMAGE_MAX_DIMENSION", 2560, 320, 8192),
        chat_max_files=r.integer("BC_CHAT_MAX_FILES", 4, 1, 32),
        chat_max_request_bytes=chat_max_request_bytes,
        chat_max_image_bytes=r.integer("BC_CHAT_MAX_IMAGE_MB", 5, 1, 256) * 1024 * 1024,
        chat_max_document_bytes=r.integer("BC_CHAT_MAX_DOCUMENT_MB", 5, 1, 256) * 1024 * 1024,
        chat_max_text_bytes=r.integer("BC_CHAT_MAX_TEXT_KB", 1024, 1, 65536) * 1024,
        chat_max_extracted_chars=r.integer("BC_CHAT_MAX_EXTRACTED_CHARS", 200_000, 1000, 5_000_000),
        chat_max_image_pixels=r.integer("BC_CHAT_MAX_IMAGE_PIXELS", 20_000_000, 1_000_000, 200_000_000),
        chat_max_image_dimension=r.integer("BC_CHAT_MAX_IMAGE_DIMENSION", 2048, 256, 16384),
        chat_max_session_attachment_bytes=max(
            chat_max_request_bytes, r.integer("BC_CHAT_MAX_SESSION_ATTACHMENT_MB", 40, 1, 4096) * 1024 * 1024),
        chat_max_account_attachment_bytes=r.integer("BC_CHAT_MAX_ACCOUNT_ATTACHMENT_MB", 1024, 1, 1_048_576)
        * 1024 * 1024,
        chat_max_account_text_bytes=r.integer("BC_CHAT_MAX_ACCOUNT_TEXT_MB", 1024, 1, 1_048_576) * 1024 * 1024,
        chat_max_context_chars=r.integer("BC_CHAT_MAX_CONTEXT_CHARS", 300_000, 1000, 5_000_000),
        chat_max_context_images=r.integer("BC_CHAT_MAX_CONTEXT_IMAGES", 8, 1, 64),
        chat_max_response_bytes=r.integer("BC_CHAT_MAX_RESPONSE_KB", 1024, 16, 8192) * 1024,
        chat_max_history_messages=r.integer("BC_CHAT_MAX_HISTORY_MESSAGES", 100, 2, 500),
        ollama_url=ollama_url,
        ollama_api_key=_bearer_token(r, "BC_OLLAMA_API_KEY", ollama_url),
        ollama_management_api_key=_bearer_token(r, "BC_OLLAMA_MANAGEMENT_API_KEY", ollama_url),
        inference_local=r.optional_flag("BC_INFERENCE_LOCAL"),
        ollama_sync_interval=r.integer("BC_OLLAMA_SYNC_INTERVAL", 60, 10, 86400),
        keep_alive=r.integer("BC_KEEP_ALIVE", 0, -1, 86400 * 7),
        # A managed single server shares app.env with its Ollama unit, so
        # OLLAMA_MODELS names the model folder when nothing else is set.
        ollama_model_dir=r.text("BC_OLLAMA_MODEL_DIR", r.text("OLLAMA_MODELS")
                                or str(Path("~/.ollama/models").expanduser())),
        min_free_disk_gb=r.number("BC_MIN_FREE_DISK_GB", 2, 0, 100_000),
        http_threads=r.integer("BC_HTTP_THREADS", 16, 8, 64),
        download_threads=r.integer("BC_DOWNLOAD_THREADS", 8, 1, 32),
        write_timeout=r.integer("BC_WRITE_TIMEOUT", 120, 0, 3600),
        body_stall_timeout=r.integer("BC_BODY_STALL_TIMEOUT", 20, 0, 600),
        body_min_kbps=r.integer("BC_BODY_MIN_KBPS", 32, 0, 100_000),
        max_concurrent=max_concurrent,
        max_concurrent_hosted=r.integer("BC_MAX_CONCURRENT_HOSTED", 16, 1, 256),
        max_queue_depth=r.integer("BC_MAX_QUEUE_DEPTH", 50, max_concurrent, 1000),
        queue_timeout=r.integer("BC_QUEUE_TIMEOUT", 120, 5, 3600),
        generation_timeout=generation_timeout,
        inference_read_timeout=r.integer("BC_INFERENCE_READ_TIMEOUT", 30, 5, 600),
        first_token_timeout=r.integer("BC_FIRST_TOKEN_TIMEOUT", 180, 10, 3600),
        max_output_tokens=r.integer("BC_MAX_OUTPUT_TOKENS", 8192, 128, 65536),
        max_num_ctx=r.integer("BC_MAX_NUM_CTX", 32768, 512, 1_048_576),
        min_free_memory_mb=r.integer("BC_MIN_FREE_MEMORY_MB", 256, 0, 1_048_576),
        compute_snapshot_interval=r.integer("BC_COMPUTE_SNAPSHOT_INTERVAL", 30, 5, 3600),
        inference_outage_mode=outage_mode,
        inference_health_interval=r.integer("BC_INFERENCE_HEALTH_INTERVAL", 15, 5, 3600),
        inference_health_failures=r.integer("BC_INFERENCE_HEALTH_FAILURES", 3, 1, 100),
        inference_fallback_url=fallback_url,
        inference_fallback_api_key=_bearer_token(r, "BC_INFERENCE_FALLBACK_API_KEY", fallback_url) if fallback_url else "",
        workers_enabled=r.flag("BC_WORKERS_ENABLED", False),
        worker_claim_timeout=r.integer("BC_WORKER_CLAIM_TIMEOUT", 20, 2, 600),
        worker_remote_access=r.flag("BC_WORKER_REMOTE_ACCESS", False),
        worker_subnet=_worker_subnet(r),
        worker_tunnels_per_process=r.integer("BC_WORKER_TUNNELS_PER_PROCESS", 4, 1, 64),
        claude_extension=_extension(r, "BC_CLAUDE_EXTENSION", "Claude"),
        claude_code_config=r.text("BC_CLAUDE_CODE_CONFIG"),
        codex_extension=_extension(r, "BC_CODEX_EXTENSION", "Codex"),
        codex_cli_config=r.text("BC_CODEX_CLI_CONFIG"),
        subscription_probe_interval=r.integer("BC_SUBSCRIPTION_PROBE_INTERVAL", 120, 15, 3600),
        no_history_ttl_hours=r.integer("BC_NO_HISTORY_TTL_HOURS", 24, 1, 24 * 365),
        deleted_chat_retention_days=r.integer("BC_DELETED_CHAT_RETENTION_DAYS", 30, 0, 36500),
        metrics_retention_days=r.integer("BC_METRICS_RETENTION_DAYS", 30, 1, 36500),
        image_backend=r.choice("BC_IMAGE_BACKEND", "disabled", ("disabled", "comfyui")),
        image_generation_rpm=r.integer("BC_IMAGE_GENERATION_RPM", 6, 0, 10000),
        image_credits_per_generation=image_credits,
        # Tokens charged per image; defaults to the deprecated credit setting (1 credit = 1,000 tokens).
        image_tokens_per_generation=r.integer("BC_IMAGE_TOKENS_PER_GENERATION", int(round(image_credits * 1000)), 0,
                                              100_000_000),
        comfyui_url=_backend_url(r, "BC_COMFYUI_URL", "http://127.0.0.1:8188"),
        comfyui_timeout=r.number("BC_COMFYUI_TIMEOUT", 30, 1, 60),
        comfyui_generation_timeout=comfyui_generation_timeout,
        comfyui_queue_timeout=r.number("BC_COMFYUI_QUEUE_TIMEOUT", 300, 1, 600),
        comfyui_poll_interval=r.number("BC_COMFYUI_POLL_INTERVAL", 1, 0.05, 30),
        comfyui_sampler=r.text("BC_COMFYUI_SAMPLER", "euler") or "euler",
        comfyui_scheduler=r.text("BC_COMFYUI_SCHEDULER", "normal") or "normal",
        comfyui_steps=r.integer("BC_COMFYUI_STEPS", 20, 1, 150),
        comfyui_cfg=r.number("BC_COMFYUI_CFG", 7, 0, 30),
        image_credit_reservation_ttl=reservation_ttl,
        image_credit_reservation_heartbeat=max(
            5.0, min(reservation_ttl / 3.0, r.number("BC_IMAGE_CREDIT_RESERVATION_HEARTBEAT", 30, 1, 3600))),
        checkpoint_agent_url=r.text("BC_CHECKPOINT_AGENT_URL"),
        checkpoint_agent_token_file=r.text("BC_CHECKPOINT_AGENT_TOKEN_FILE"),
        checkpoint_agent_insecure_networks=_insecure_networks(r, "BC_CHECKPOINT_AGENT_INSECURE_NETWORKS",
                                                              checkpoint_agent_tailscale),
        checkpoint_agent_allow_insecure_tailscale=checkpoint_agent_tailscale,
        agents_runner_url=r.text("BC_AGENTS_RUNNER_URL"),
        agents_runner_token_file=r.text("BC_AGENTS_RUNNER_TOKEN_FILE"),
        agents_runner_token=r.text("BC_AGENTS_RUNNER_TOKEN"),
        agents_runner_insecure_networks=_insecure_networks(r, "BC_AGENTS_RUNNER_INSECURE_NETWORKS",
                                                           agents_runner_tailscale),
        agents_runner_allow_insecure_tailscale=agents_runner_tailscale,
        agents_max_upload_bytes=agents_max_upload_bytes,
        # Never below one start's uploads, or a start of the largest allowed size could not be stored.
        agents_max_stored_upload_bytes=max(agents_max_upload_bytes, r.integer(
            "BC_AGENTS_MAX_STORED_UPLOAD_MB", 100, 1, 1_048_576) * 1024 * 1024),
    )
    if load_secret:
        secret = load_secret_key(config.instance_dir, env, development=config.is_development, warnings=r.warnings)
        setup_token = r.text("BC_SETUP_TOKEN") or derive_setup_token(secret)
        config = config.replace(secret_key=secret, setup_token=setup_token)
    return config.replace(warnings=tuple(r.warnings))


# ----- secret key -----------------------------------------------------------

def derive_setup_token(secret_key: str) -> str:
    """The installation token used to create the first administrator.

    Managed installations set ``BC_SETUP_TOKEN``; otherwise it is derived from
    the persistent secret so every worker process agrees on it.
    """
    return hmac.new(secret_key.encode("utf-8"), b"initial-admin-setup", hashlib.sha256).hexdigest()


def load_secret_key(instance_dir: Path, environ, *, development=False, warnings=None) -> str:
    """Return ``SECRET_KEY`` from the environment or the instance key file.

    The key file (``<instance>/.secret_key``, mode 0600) is created on first
    start under a lock so concurrently starting workers agree on one key.
    """
    for name in ("BC_SECRET_KEY", "SECRET_KEY"):
        value = (environ.get(name) or "").strip()
        if value:
            if len(value) < 32 and warnings is not None:
                warnings.append(f"{name} is shorter than 32 characters; use a long random value.")
            return value

    from filelock import FileLock

    instance_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    key_file = instance_dir / ".secret_key"
    with FileLock(str(key_file) + ".lock", timeout=20, mode=0o600):
        existing = _read_key_file(key_file, development=development, warnings=warnings)
        if existing:
            return existing
        return _write_key_file(key_file)


def _read_key_file(key_file: Path, *, development, warnings):
    try:
        info = key_file.lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode):
        raise SystemExit(f"{key_file} must be a regular file.")
    if os.name != "nt" and info.st_mode & 0o077:
        message = f"{key_file} is readable by other users (mode {info.st_mode & 0o777:o}); run: chmod 600 {key_file}"
        if not development:
            raise SystemExit("FATAL: " + message)
        if warnings is not None:
            warnings.append(message)
    text = key_file.read_text(encoding="utf-8").strip()
    if not text or len(text) > 4096:
        raise SystemExit(f"{key_file} is empty or invalid; restore the original key from a backup.")
    return text


def _write_key_file(key_file: Path) -> str:
    key = secrets.token_hex(32)
    descriptor, temporary = tempfile.mkstemp(dir=key_file.parent, prefix=".secret_key_")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(key)
            handle.flush()
            os.fsync(handle.fileno())
        if os.name != "nt":
            os.chmod(temporary, 0o600)
        os.replace(temporary, key_file)
        if os.name == "posix":
            directory = os.open(key_file.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise
    return key


def log_warnings(config: Config, logger: logging.Logger | None = None) -> None:
    logger = logger or logging.getLogger("bananachat")
    for message in config.warnings:
        logger.warning("Configuration: %s", message)
