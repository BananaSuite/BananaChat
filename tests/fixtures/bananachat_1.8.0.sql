-- A BananaChat 1.8.0 database (schema version 29) with a little of everything: two accounts, chats,
-- models, an API key and custom limits. It began as a pre-rewrite database and was upgraded by 1.8.0.
-- Generated for upgrade tests; the password hashes are for throwaway test passwords.
PRAGMA application_id=1111574849;
PRAGMA user_version=29;
BEGIN TRANSACTION;
CREATE TABLE active_streams (
    session_id      TEXT PRIMARY KEY,
    owner_token     TEXT NOT NULL,
    stop_requested  INTEGER NOT NULL DEFAULT 0,
    heartbeat_at    REAL NOT NULL
, partial_content TEXT, "model_id" INTEGER REFERENCES ai_models(id) ON DELETE SET NULL, "tokens_in" INTEGER NOT NULL DEFAULT 0, "tokens_out" INTEGER NOT NULL DEFAULT 0, "started_at" REAL NOT NULL DEFAULT 0, "user_message_id" INTEGER REFERENCES chat_messages(id) ON DELETE SET NULL, "user_id" TEXT, "is_incognito" INTEGER NOT NULL DEFAULT 0 CHECK(is_incognito IN (0,1)));
CREATE TABLE agent_lanes (
    task_id         TEXT NOT NULL REFERENCES agent_tasks(id) ON DELETE CASCADE,
    agent           INTEGER NOT NULL,
    title           TEXT NOT NULL DEFAULT '',
    instructions    TEXT NOT NULL DEFAULT '',
    status          TEXT NOT NULL DEFAULT 'queued',
    steps_used      INTEGER NOT NULL DEFAULT 0,
    summary         TEXT NOT NULL DEFAULT '',
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    finished_at     TEXT,
    PRIMARY KEY(task_id, agent)
);
CREATE TABLE agent_messages (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id         TEXT NOT NULL REFERENCES agent_tasks(id) ON DELETE CASCADE,
    user_id         TEXT REFERENCES users(id) ON DELETE SET NULL,
    content         TEXT NOT NULL,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    consumed_at     TEXT
);
CREATE TABLE agent_model_caps (
    model_id        INTEGER PRIMARY KEY REFERENCES ai_models(id) ON DELETE CASCADE,
    supports_tools  INTEGER NOT NULL DEFAULT 0,
    capabilities    TEXT NOT NULL DEFAULT '',
    checked_at      TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE agent_settings (
    id              INTEGER PRIMARY KEY CHECK(id = 1),
    config          TEXT NOT NULL DEFAULT '{}',
    updated_by      TEXT REFERENCES users(id) ON DELETE SET NULL,
    updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
);
INSERT INTO "agent_settings" VALUES(1,'{}',NULL,'2026-12-20 14:38:09');
CREATE TABLE agent_steps (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id         TEXT NOT NULL REFERENCES agent_tasks(id) ON DELETE CASCADE,
    agent           INTEGER NOT NULL DEFAULT 0,
    kind            TEXT NOT NULL
                        CHECK(kind IN ('user', 'assistant', 'tool', 'notice', 'error', 'summary')),
    content         TEXT NOT NULL DEFAULT '',
    thinking        TEXT NOT NULL DEFAULT '',
    tool_name       TEXT,
    tool_args       TEXT,
    tool_calls      TEXT,
    tool_result     TEXT,
    tool_status     TEXT,
    tokens_in       INTEGER NOT NULL DEFAULT 0,
    tokens_out      INTEGER NOT NULL DEFAULT 0,
    duration_ms     INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE agent_tasks (
    id              TEXT PRIMARY KEY,
    user_id         TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title           TEXT NOT NULL DEFAULT '',
    prompt          TEXT NOT NULL DEFAULT '',
    status          TEXT NOT NULL DEFAULT 'queued'
                        CHECK(status IN ('queued', 'running', 'paused', 'finished', 'failed', 'stopped',
                                         'out_of_budget', 'interrupted')),
    model_id        INTEGER REFERENCES ai_models(id) ON DELETE SET NULL,
    model_name      TEXT NOT NULL DEFAULT '',
    swarm           INTEGER NOT NULL DEFAULT 0 CHECK(swarm IN (0, 1)),
    sandbox_id      TEXT,
    sandbox_expires_at TEXT,
    owner_token     TEXT,
    heartbeat_at    REAL,
    stop_requested  INTEGER NOT NULL DEFAULT 0,
    runs            INTEGER NOT NULL DEFAULT 0,
    steps_used      INTEGER NOT NULL DEFAULT 0,
    tool_calls      INTEGER NOT NULL DEFAULT 0,
    tokens_in       INTEGER NOT NULL DEFAULT 0,
    tokens_out      INTEGER NOT NULL DEFAULT 0,
    summary         TEXT NOT NULL DEFAULT '',
    error           TEXT NOT NULL DEFAULT '',
    notice          TEXT NOT NULL DEFAULT '',
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    started_at      TEXT,
    updated_at      TEXT NOT NULL DEFAULT (datetime('now')),
    finished_at     TEXT
);
CREATE TABLE "ai_models" (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    ollama_name     TEXT NOT NULL UNIQUE,
    backend         TEXT NOT NULL DEFAULT 'ollama'
                        CHECK(backend IN ('ollama', 'comfyui', 'claude', 'external', 'codex')),
    backend_model_name TEXT,
    backend_available INTEGER NOT NULL DEFAULT 1
                        CHECK(backend_available IN (0, 1)),
    backend_last_seen_at TEXT,
    display_name    TEXT NOT NULL,
    description     TEXT NOT NULL DEFAULT '',
    is_rolled_out   INTEGER NOT NULL DEFAULT 0,
    is_uncensored   INTEGER NOT NULL DEFAULT 0,
    is_image_generation INTEGER NOT NULL DEFAULT 0,
    supports_vision INTEGER NOT NULL DEFAULT 0,
    sort_order      INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
, system_prompt TEXT, temperature REAL, top_p REAL, top_k INTEGER, num_ctx INTEGER, repeat_penalty REAL, is_reasoning INTEGER NOT NULL DEFAULT 0, "provider" TEXT NOT NULL DEFAULT 'ollama', "capabilities" TEXT NOT NULL DEFAULT '[]', "reasoning_levels" TEXT NOT NULL DEFAULT '[]', "reasoning_levels_locked" INTEGER NOT NULL DEFAULT 0, "embedding_only" INTEGER NOT NULL DEFAULT 0, "context_length" INTEGER, "family" TEXT NOT NULL DEFAULT '', "parameter_size" TEXT NOT NULL DEFAULT '', "quantization" TEXT NOT NULL DEFAULT '', "size_bytes" INTEGER, "backend_digest" TEXT, "details_digest" TEXT, "details_at" TEXT, "details_error" TEXT, "limit_preset" TEXT, "enrollment" TEXT NOT NULL DEFAULT 'reviewed', "enrolled_at" TEXT, "absent_syncs" INTEGER NOT NULL DEFAULT 0, "absent_since" TEXT, "absent_counted_at" TEXT, "missing_at" TEXT, "missing_reason" TEXT, "recent_failures" INTEGER NOT NULL DEFAULT 0, "first_failure_at" TEXT, "last_failure" TEXT, "failing_at" TEXT, "recheck_at" TEXT, "recheck_attempts" INTEGER NOT NULL DEFAULT 0, "deprecated_at" TEXT, "deprecation_note" TEXT, "replacement_id" INTEGER REFERENCES ai_models(id) ON DELETE SET NULL, "retire_at" TEXT, "retired_at" TEXT, "delete_requested_at" TEXT, "state_reason" TEXT, "state_changed_at" TEXT, "external_provider_id" INTEGER REFERENCES external_providers(id) ON DELETE SET NULL, "external_config" TEXT NOT NULL DEFAULT '{}');
INSERT INTO "ai_models" VALUES(1,'llama3.2:3b','ollama','llama3.2:3b',1,'2026-09-28 18:27:18','Company Assistant','3B | 2.0 GB',1,0,0,0,0,'2026-09-28 18:27:18','2026-09-28 18:27:18','Be concise.',0.5,NULL,NULL,NULL,NULL,0,'ollama','[]','[]',0,0,NULL,'','','',NULL,NULL,NULL,NULL,NULL,NULL,'reviewed',NULL,0,NULL,NULL,NULL,NULL,0,NULL,NULL,NULL,NULL,0,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,'{}');
INSERT INTO "ai_models" VALUES(2,'qwen3:4b','ollama','qwen3:4b',1,'2026-09-28 18:27:18','Qwen3','4B | 2.5 GB',0,0,0,0,0,'2026-09-28 18:27:18','2026-09-28 18:27:18',NULL,NULL,NULL,NULL,NULL,NULL,0,'ollama','[]','[]',0,0,NULL,'','','',NULL,NULL,NULL,NULL,NULL,NULL,'reviewed',NULL,0,NULL,NULL,NULL,NULL,0,NULL,NULL,NULL,NULL,0,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,'{}');
CREATE TABLE api_tokens (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name            TEXT NOT NULL DEFAULT '',
    token_hash      TEXT NOT NULL UNIQUE,
    token_prefix    TEXT NOT NULL,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    last_used_at    TEXT,
    revoked         INTEGER NOT NULL DEFAULT 0
, "scope" TEXT NOT NULL DEFAULT 'full' CHECK(scope IN ('full','read')), "expires_at" TEXT);
INSERT INTO "api_tokens" VALUES(1,'4lttj861','laptop','4524534ef8358cbf3f4b9ad7d801d0f1be85c6fcfcdde4c64de8cf78c67994b5','bc-emci_AwPx','2026-09-28 18:27:18',NULL,0,'full',NULL);
CREATE TABLE audit_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_id    TEXT REFERENCES users(id) ON DELETE SET NULL,
    actor_name  TEXT NOT NULL DEFAULT '',
    action      TEXT NOT NULL,
    target      TEXT NOT NULL DEFAULT '',
    details     TEXT NOT NULL DEFAULT '',
    ip_address  TEXT NOT NULL DEFAULT '',
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE auth_sessions (
    id_hash       TEXT PRIMARY KEY,
    user_id       TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at    TEXT NOT NULL DEFAULT (datetime('now')),
    last_seen_at  TEXT NOT NULL DEFAULT (datetime('now')),
    expires_at    TEXT NOT NULL,
    user_agent    TEXT NOT NULL DEFAULT '',
    ip_address    TEXT NOT NULL DEFAULT ''
, "verified_at" TEXT);
CREATE TABLE chat_attachments (
    id              TEXT PRIMARY KEY,
    message_id      INTEGER NOT NULL REFERENCES chat_messages(id) ON DELETE CASCADE,
    kind            TEXT NOT NULL CHECK(kind IN ('image', 'pdf', 'text', 'code')),
    filename        TEXT NOT NULL,
    media_type      TEXT NOT NULL,
    size_bytes      INTEGER NOT NULL,
    sha256          TEXT NOT NULL,
    extracted_text  TEXT,
    image_data      BLOB,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')), "stored_bytes" INTEGER,
    CHECK(
        (kind='image' AND image_data IS NOT NULL AND extracted_text IS NULL)
        OR (kind!='image' AND image_data IS NULL AND extracted_text IS NOT NULL)
    )
);
CREATE TABLE chat_messages (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id      TEXT NOT NULL REFERENCES chat_sessions(id) ON DELETE CASCADE,
    role            TEXT NOT NULL CHECK(role IN ('user', 'assistant', 'system')),
    content         TEXT NOT NULL DEFAULT '',
    model_id        INTEGER REFERENCES ai_models(id) ON DELETE SET NULL,
    tokens_in       INTEGER NOT NULL DEFAULT 0,
    tokens_out      INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
, "generation_state" TEXT NOT NULL DEFAULT 'completed', "usage_estimated" INTEGER NOT NULL DEFAULT 0, "model_label" TEXT);
INSERT INTO "chat_messages" VALUES(1,'EbQE5u1rK1pWMW2o0C07qQ','user','Hi there',NULL,0,0,'2026-09-28 18:27:18','completed',0,NULL);
INSERT INTO "chat_messages" VALUES(2,'EbQE5u1rK1pWMW2o0C07qQ','assistant','Hello! **How** can I help?',1,12,9,'2026-09-28 18:27:18','completed',0,NULL);
INSERT INTO "chat_messages" VALUES(3,'zyTtokI6EP3aUbNOJbq27A','user','delete me',NULL,0,0,'2026-09-28 18:27:18','completed',0,NULL);
INSERT INTO "chat_messages" VALUES(4,'qztoRyAiZrURHUM1cnMU2Q','user','secret',NULL,0,0,'2026-09-28 18:27:18','completed',0,NULL);
CREATE TABLE chat_sessions (
    id              TEXT PRIMARY KEY,
    user_id         TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title           TEXT NOT NULL DEFAULT 'New Chat',
    is_incognito    INTEGER NOT NULL DEFAULT 0,
    personality_id  INTEGER REFERENCES personalities(id) ON DELETE SET NULL,
    shared_token    TEXT UNIQUE,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
, deleted_at TEXT, "generation_state" TEXT NOT NULL DEFAULT 'idle', "generation_error" TEXT NOT NULL DEFAULT '', "generation_message_id" INTEGER REFERENCES chat_messages(id) ON DELETE SET NULL, "share_blocked_at" TEXT);
INSERT INTO "chat_sessions" VALUES('EbQE5u1rK1pWMW2o0C07qQ','4lttj861','Hello world',0,NULL,'PGZvKYwe2VoSN40O5HxPrxe5FNPlAZ_x','2026-09-28 18:27:18','2026-09-28 18:27:18',NULL,'idle','',NULL,NULL);
INSERT INTO "chat_sessions" VALUES('zyTtokI6EP3aUbNOJbq27A','4lttj861','Deleted chat',0,NULL,NULL,'2026-09-28 18:27:18','2026-09-28 18:27:18','2026-09-28 18:27:18','idle','',NULL,NULL);
INSERT INTO "chat_sessions" VALUES('qztoRyAiZrURHUM1cnMU2Q','4lttj861','Private',1,NULL,NULL,'2026-09-28 18:27:18','2026-09-28 18:27:18',NULL,'idle','',NULL,NULL);
CREATE TABLE completion_leases (
            id            TEXT PRIMARY KEY,
            user_id       TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            token_id      INTEGER,
            request_type  TEXT NOT NULL,
            model_id      INTEGER,
            tokens_in     INTEGER NOT NULL DEFAULT 0,
            tokens_out    INTEGER NOT NULL DEFAULT 0,
            queue_wait_ms INTEGER NOT NULL DEFAULT 0,
            started_at    REAL NOT NULL,
            heartbeat_at  REAL NOT NULL
        );
CREATE TABLE compute_snapshots (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    gpu_name        TEXT,
    gpu_memory_used_mb  REAL,
    gpu_memory_total_mb REAL,
    gpu_utilization_percent REAL,
    system_memory_used_mb  REAL,
    system_memory_total_mb REAL,
    metrics_source  TEXT,
    cpu_percent     REAL,
    active_models   TEXT,
    queue_depth     INTEGER NOT NULL DEFAULT 0,
    recorded_at     TEXT NOT NULL DEFAULT (datetime('now'))
);
INSERT INTO "compute_snapshots" VALUES(1,'Test GPU',100.0,8000.0,NULL,NULL,NULL,NULL,NULL,NULL,0,'2026-09-28 18:27:18');
CREATE TABLE "credit_ledger" (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_id        INTEGER REFERENCES api_tokens(id) ON DELETE SET NULL,
    model_id        INTEGER REFERENCES ai_models(id) ON DELETE SET NULL,
    credits_used    REAL NOT NULL DEFAULT 0,
    is_slow         INTEGER NOT NULL DEFAULT 0,
    tokens_in       INTEGER NOT NULL DEFAULT 0,
    tokens_out      INTEGER NOT NULL DEFAULT 0,
    request_type    TEXT NOT NULL DEFAULT 'api'
                        CHECK(request_type IN ('api', 'playground', 'chat', 'chat_incognito', 'agent')),
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    usage_estimated INTEGER NOT NULL DEFAULT 0
, "consumes_limits" INTEGER NOT NULL DEFAULT 1 CHECK(consumes_limits IN (0, 1)));
INSERT INTO "credit_ledger" VALUES(1,'4lttj861',NULL,1,2.0,0,1200,800,'chat','2026-09-28 18:27:18',0,1);
INSERT INTO "credit_ledger" VALUES(2,'4lttj861',1,1,1.0,0,500,500,'api','2026-09-28 18:27:18',0,1);
CREATE TABLE external_providers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            base_url TEXT NOT NULL,
            protocol TEXT NOT NULL CHECK(protocol IN ('openai', 'anthropic')),
            secret_ref TEXT,
            token_parameter TEXT NOT NULL DEFAULT 'auto' CHECK(token_parameter IN ('auto','max_tokens','max_completion_tokens')),
            stream_usage INTEGER NOT NULL DEFAULT 1 CHECK(stream_usage IN (0,1)),
            enabled INTEGER NOT NULL DEFAULT 1 CHECK(enabled IN (0,1)),
            allow_private INTEGER NOT NULL DEFAULT 0 CHECK(allow_private IN (0,1)),
            auto_enroll INTEGER NOT NULL DEFAULT 0 CHECK(auto_enroll IN (0,1)),
            revision INTEGER NOT NULL DEFAULT 1,
            discovered_models TEXT NOT NULL DEFAULT '[]',
            last_checked_at TEXT,
            last_error TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now'))
        , "preset" TEXT NOT NULL DEFAULT 'custom', "auth_style" TEXT NOT NULL DEFAULT 'bearer' CHECK(auth_style IN ('bearer','x-api-key','api-key')), "extra_headers" TEXT NOT NULL DEFAULT '{}', "local_backend" INTEGER NOT NULL DEFAULT 0 CHECK(local_backend IN (0,1)));
CREATE TABLE image_credit_reservations (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_id        INTEGER REFERENCES api_tokens(id) ON DELETE SET NULL,
    model_id        INTEGER REFERENCES ai_models(id) ON DELETE SET NULL,
    credits_reserved REAL NOT NULL,
    is_slow         INTEGER NOT NULL DEFAULT 0 CHECK(is_slow IN (0, 1)),
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE incognito_audit (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id      TEXT NOT NULL,
    user_id         TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role            TEXT NOT NULL,
    content         TEXT NOT NULL DEFAULT '',
    model_id        INTEGER REFERENCES ai_models(id) ON DELETE SET NULL,
    tokens_in       INTEGER NOT NULL DEFAULT 0,
    tokens_out      INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);
INSERT INTO "incognito_audit" VALUES(1,'qztoRyAiZrURHUM1cnMU2Q','4lttj861','user','secret',NULL,0,0,'2026-09-28 18:27:18');
CREATE TABLE inference_queue (
    seq             INTEGER PRIMARY KEY AUTOINCREMENT,
    req_id          TEXT NOT NULL UNIQUE,
    priority        INTEGER NOT NULL,
    status          TEXT NOT NULL DEFAULT 'waiting'
                        CHECK(status IN ('waiting', 'running')),
    owner_pid       INTEGER,
    enqueued_at     REAL NOT NULL,
    started_at      REAL,
    heartbeat_at    REAL NOT NULL
, "owner_key" TEXT, "model_name" TEXT, "lane" TEXT NOT NULL DEFAULT 'local');
CREATE TABLE invite_code_usage (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    invite_code_id  INTEGER NOT NULL REFERENCES invite_codes(id) ON DELETE CASCADE,
    user_id         TEXT    NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    used_at         TEXT    NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE invite_codes (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    code            TEXT    NOT NULL UNIQUE,
    created_by      TEXT    REFERENCES users(id) ON DELETE SET NULL,
    created_at      TEXT    NOT NULL DEFAULT (datetime('now')),
    expires_at      TEXT,
    max_uses        INTEGER NOT NULL DEFAULT 1,
    use_count       INTEGER NOT NULL DEFAULT 0,
    assigned_role   TEXT,
    deleted         INTEGER NOT NULL DEFAULT 0,
    deleted_at      TEXT
);
INSERT INTO "invite_codes" VALUES(1,'WELCOME1','luladg3a','2026-09-28 18:27:18',NULL,3,0,NULL,0,NULL);
CREATE TABLE "limit_grants" (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     TEXT REFERENCES users(id) ON DELETE CASCADE,
    pool        TEXT,
    model_id    INTEGER REFERENCES ai_models(id) ON DELETE CASCADE,
    scope       TEXT CHECK(scope IS NULL OR scope IN ('rate', 'window', 'weekly')),
    kind        TEXT NOT NULL CHECK(kind IN ('unlimited', 'multiplier', 'extra')),
    amount      REAL NOT NULL DEFAULT 0,
    starts_at   TEXT NOT NULL,
    ends_at     TEXT,
    reason      TEXT NOT NULL DEFAULT '',
    created_by  TEXT REFERENCES users(id) ON DELETE SET NULL,
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    revoked_at  TEXT,
    revoked_by  TEXT REFERENCES users(id) ON DELETE SET NULL
);
CREATE TABLE limit_policy (
    pool        TEXT PRIMARY KEY,
    config      TEXT NOT NULL,
    updated_at  TEXT NOT NULL DEFAULT (datetime('now')),
    updated_by  TEXT REFERENCES users(id) ON DELETE SET NULL
);
INSERT INTO "limit_policy" VALUES('api','{"rate": {"dynamic": false, "enabled": true, "rules": [{"burst": 10, "per": "second", "requests": 1}]}, "version": 3, "weekly": {"auto_tiers": false, "dynamic": false, "enabled": false, "tokens": 150000}, "window": {"auto_tiers": false, "dynamic": false, "enabled": true, "tokens": 45000}}','2026-12-20 14:38:09',NULL);
INSERT INTO "limit_policy" VALUES('chat','{"rate": {"dynamic": false, "enabled": true, "rules": [{"burst": 3, "per": "minute", "requests": 20}]}, "version": 3, "weekly": {"auto_tiers": false, "dynamic": false, "enabled": false, "tokens": 500000}, "window": {"auto_tiers": false, "dynamic": false, "enabled": false, "tokens": 100000}}','2026-12-20 14:38:09',NULL);
INSERT INTO "limit_policy" VALUES('agent','{"rate": {"dynamic": false, "enabled": true, "rules": [{"burst": 10, "per": "second", "requests": 1}]}, "version": 3, "weekly": {"auto_tiers": false, "dynamic": false, "enabled": false, "tokens": 500000}, "window": {"auto_tiers": false, "dynamic": false, "enabled": false, "tokens": 100000}}','2026-12-20 14:38:09',NULL);
CREATE TABLE limit_tiers (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    position          INTEGER NOT NULL DEFAULT 0,
    name              TEXT NOT NULL,
    multiplier        REAL NOT NULL DEFAULT 1.0,
    min_account_days  INTEGER NOT NULL DEFAULT 0,
    min_active_days   INTEGER NOT NULL DEFAULT 0,
    min_credits_30d   REAL NOT NULL DEFAULT 0,
    clean_days        INTEGER NOT NULL DEFAULT 0,
    created_at        TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at        TEXT NOT NULL DEFAULT (datetime('now'))
, "min_tokens_30d" REAL NOT NULL DEFAULT 0);
INSERT INTO "limit_tiers" VALUES(1,0,'Starter',1.0,0,0,0.0,0,'2026-12-20 14:38:09','2026-12-20 14:38:09',0.0);
INSERT INTO "limit_tiers" VALUES(2,1,'Regular',2.0,14,5,20.0,30,'2026-12-20 14:38:09','2026-12-20 14:38:09',20000.0);
INSERT INTO "limit_tiers" VALUES(3,2,'Trusted',4.0,60,15,200.0,90,'2026-12-20 14:38:09','2026-12-20 14:38:09',200000.0);
CREATE TABLE limit_windows (
    user_id            TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    scope              TEXT NOT NULL,
    window_started_at  TEXT,
    week_started_at    TEXT,
    PRIMARY KEY (user_id, scope)
);
CREATE TABLE login_attempts (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ip_address  TEXT NOT NULL,
    attempted_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE model_access_memberships (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    scope           TEXT NOT NULL,
    resource_id     INTEGER NOT NULL,
    user_id         TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    list_type       TEXT NOT NULL CHECK(list_type IN ('allowlist', 'denylist')),
    added_by        TEXT REFERENCES users(id) ON DELETE SET NULL,
    reason          TEXT NOT NULL DEFAULT '',
    expires_at      TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at      TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(scope, resource_id, user_id, list_type),
    FOREIGN KEY(scope, resource_id)
        REFERENCES model_access_policies(scope, resource_id) ON DELETE CASCADE
);
CREATE TABLE "model_access_policies" (
    scope           TEXT NOT NULL
                        CHECK(scope IN ('uncensored', 'image_generation', 'custom_personality', 'agents', 'category', 'model')),
    resource_id     INTEGER NOT NULL DEFAULT 0,
    mode            TEXT NOT NULL DEFAULT 'allow_all'
                        CHECK(mode IN ('allow_all', 'deny_except_allowlist', 'allow_except_denylist')),
    requests_enabled INTEGER NOT NULL DEFAULT 0
                        CHECK(requests_enabled IN (0, 1)),
    updated_by      TEXT REFERENCES users(id) ON DELETE SET NULL,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at      TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY(scope, resource_id),
    CHECK(
        (scope IN ('uncensored', 'image_generation', 'custom_personality', 'agents') AND resource_id=0)
        OR (scope IN ('category', 'model') AND resource_id>0)
    )
);
INSERT INTO "model_access_policies" VALUES('uncensored',0,'deny_except_allowlist',1,NULL,'2026-09-28 18:27:18','2026-09-28 18:27:18');
INSERT INTO "model_access_policies" VALUES('image_generation',0,'allow_all',1,NULL,'2026-09-28 18:27:18','2026-09-28 18:27:18');
INSERT INTO "model_access_policies" VALUES('custom_personality',0,'allow_except_denylist',1,NULL,'2026-09-28 18:27:18','2026-09-28 18:27:18');
INSERT INTO "model_access_policies" VALUES('agents',0,'deny_except_allowlist',1,NULL,'2026-12-20 14:38:09','2026-12-20 14:38:09');
CREATE TABLE model_access_requests (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    scope           TEXT NOT NULL,
    resource_id     INTEGER NOT NULL,
    user_id         TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    use_case        TEXT NOT NULL DEFAULT '',
    confirmed_safe  INTEGER NOT NULL CHECK(confirmed_safe IN (0, 1)),
    confirmed_logging INTEGER NOT NULL CHECK(confirmed_logging IN (0, 1)),
    status          TEXT NOT NULL DEFAULT 'pending'
                        CHECK(status IN ('pending', 'approved', 'denied')),
    admin_message   TEXT,
    resolved_by     TEXT REFERENCES users(id) ON DELETE SET NULL,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    resolved_at     TEXT,
    FOREIGN KEY(scope, resource_id)
        REFERENCES model_access_policies(scope, resource_id) ON DELETE CASCADE
);
CREATE TABLE model_categories (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    description     TEXT NOT NULL DEFAULT '',
    scope           TEXT NOT NULL DEFAULT 'both'
                        CHECK(scope IN ('chat', 'api', 'both')),
    sort_order      INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);
INSERT INTO "model_categories" VALUES(1,'General','General models','both',0,'2026-09-28 18:27:18');
CREATE TABLE model_category_assignments (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    model_id        INTEGER NOT NULL REFERENCES ai_models(id) ON DELETE CASCADE,
    category_id     INTEGER NOT NULL REFERENCES model_categories(id) ON DELETE CASCADE,
    UNIQUE(model_id, category_id)
);
INSERT INTO "model_category_assignments" VALUES(1,1,1);
CREATE TABLE model_ignore_rules (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    pattern         TEXT NOT NULL UNIQUE,
    note            TEXT NOT NULL DEFAULT '',
    created_by      TEXT REFERENCES users(id) ON DELETE SET NULL,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE model_lifecycle_events (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    model_id        INTEGER REFERENCES ai_models(id) ON DELETE SET NULL,
    model_name      TEXT NOT NULL,
    event           TEXT NOT NULL,
    reason          TEXT NOT NULL DEFAULT '',
    actor_id        TEXT REFERENCES users(id) ON DELETE SET NULL,
    actor_name      TEXT NOT NULL DEFAULT '',
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE model_lifecycle_policy (
    id              INTEGER PRIMARY KEY CHECK(id = 1),
    config          TEXT NOT NULL DEFAULT '{}',
    updated_by      TEXT REFERENCES users(id) ON DELETE SET NULL,
    updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
);
INSERT INTO "model_lifecycle_policy" VALUES(1,'{}',NULL,'2026-12-20 14:38:09');
CREATE TABLE model_limit_policy (
    model_id    INTEGER PRIMARY KEY REFERENCES ai_models(id) ON DELETE CASCADE,
    config      TEXT NOT NULL,
    updated_at  TEXT NOT NULL DEFAULT (datetime('now')),
    updated_by  TEXT REFERENCES users(id) ON DELETE SET NULL
);
CREATE TABLE model_pull_jobs (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    ollama_name     TEXT NOT NULL,
    backend         TEXT NOT NULL DEFAULT 'ollama'
                        CHECK(backend IN ('ollama', 'comfyui')),
    repo_id         TEXT,
    source_filename TEXT,
    revision        TEXT,
    target_name     TEXT,
    expected_sha256 TEXT,
    expected_size   INTEGER,
    remote_job_id   TEXT,
    idempotency_key TEXT UNIQUE,
    status          TEXT NOT NULL DEFAULT 'queued'
                        CHECK(status IN ('queued', 'pulling', 'done', 'failed', 'cancelled')),
    progress_pct    INTEGER NOT NULL DEFAULT 0,
    progress_detail TEXT NOT NULL DEFAULT '',
    error_message   TEXT,
    requested_by    TEXT REFERENCES users(id) ON DELETE SET NULL,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    started_at      TEXT,
    finished_at     TEXT
, "queue_position" INTEGER, "paused" INTEGER NOT NULL DEFAULT 0, "attempts" INTEGER NOT NULL DEFAULT 0, "next_attempt_at" TEXT, "last_error" TEXT, "bytes_completed" INTEGER, "bytes_total" INTEGER, "progress_at" TEXT, "digest" TEXT, "cleanup_partial" INTEGER NOT NULL DEFAULT 1, "source" TEXT NOT NULL DEFAULT '', "claim_token" TEXT);
CREATE TABLE music_tracks (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        filename        TEXT NOT NULL UNIQUE,
        display_name    TEXT NOT NULL,
        sort_order      INTEGER NOT NULL DEFAULT 0,
        uploaded_by     TEXT REFERENCES users(id) ON DELETE SET NULL,
        created_at      TEXT NOT NULL DEFAULT (datetime('now'))
    );
CREATE TABLE personalities (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name            TEXT NOT NULL,
    instructions    TEXT NOT NULL,
    is_enabled      INTEGER NOT NULL DEFAULT 1 CHECK(is_enabled IN (0, 1)),
    admin_disabled  INTEGER NOT NULL DEFAULT 0 CHECK(admin_disabled IN (0, 1)),
    disabled_until  TEXT,
    disabled_reason TEXT NOT NULL DEFAULT '',
    created_by      TEXT REFERENCES users(id) ON DELETE SET NULL,
    updated_by      TEXT REFERENCES users(id) ON DELETE SET NULL,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
, kind TEXT NOT NULL DEFAULT 'user' CHECK(kind IN ('user', 'featured')), avatar TEXT NOT NULL DEFAULT '', color TEXT NOT NULL DEFAULT '', description TEXT NOT NULL DEFAULT '', greeting TEXT NOT NULL DEFAULT '', starters TEXT NOT NULL DEFAULT '[]', preferred_model TEXT NOT NULL DEFAULT '', response_length TEXT NOT NULL DEFAULT 'balanced', creativity TEXT NOT NULL DEFAULT 'balanced', share_token TEXT, shared_at TEXT);
INSERT INTO "personalities" VALUES(1,'4lttj861','Pirate','Talk like a pirate.',1,0,NULL,'',NULL,NULL,'2026-09-28 18:27:18','2026-09-28 18:27:18','user','','','','','[]','','balanced','balanced',NULL,NULL);
CREATE TABLE personality_defaults (
    user_id         TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    personality_id  INTEGER NOT NULL REFERENCES personalities(id) ON DELETE CASCADE,
    updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE quota_request_votes (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id  INTEGER NOT NULL REFERENCES quota_requests(id) ON DELETE CASCADE,
    user_id     TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    stance      TEXT NOT NULL CHECK(stance IN ('support', 'object')),
    tokens      INTEGER NOT NULL DEFAULT 0 CHECK(tokens >= 0),
    pool        TEXT,
    model_id    INTEGER REFERENCES ai_models(id) ON DELETE CASCADE,
    scope       TEXT CHECK(scope IS NULL OR scope IN ('window', 'weekly')),
    starts_at   TEXT,
    ends_at     TEXT,
    released_at TEXT,
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at  TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(request_id, user_id)
);
CREATE TABLE "quota_requests" (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    new_credits     INTEGER NOT NULL,
    new_slow_credits INTEGER NOT NULL,
    reason          TEXT NOT NULL DEFAULT '',
    duration_type   TEXT NOT NULL DEFAULT 'permanent'
                        CHECK(duration_type IN ('one_day', 'permanent')),
    status          TEXT NOT NULL DEFAULT 'pending'
                        CHECK(status IN ('pending', 'approved', 'denied', 'cancelled')),
    admin_message   TEXT,
    resolution_source TEXT NOT NULL DEFAULT 'manual'
                          CHECK(resolution_source IN ('manual', 'automatic', 'community')),
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    resolved_at     TEXT,
    resolved_by     TEXT REFERENCES users(id) ON DELETE SET NULL
, "kind" TEXT NOT NULL DEFAULT 'daily', "pool" TEXT NOT NULL DEFAULT 'api', "new_weekly_credits" INTEGER, "new_rate_per_second" REAL, "new_rate_burst" INTEGER, "grant_hours" INTEGER, "grant_unlimited" INTEGER NOT NULL DEFAULT 0, "grant_id" INTEGER REFERENCES limit_grants(id) ON DELETE SET NULL, "new_tokens" INTEGER, "new_slow_tokens" INTEGER, "new_weekly_tokens" INTEGER, "new_rate_rules" TEXT, "model_id" INTEGER REFERENCES ai_models(id) ON DELETE SET NULL, "effort_level" TEXT, "effort_all_models" INTEGER NOT NULL DEFAULT 0, "community" INTEGER NOT NULL DEFAULT 0, "community_until" TEXT, "community_closed_at" TEXT, "cancelled_at" TEXT, "boost_ends_at" TEXT);
CREATE TABLE rate_buckets (
    key         TEXT PRIMARY KEY,
    tokens      REAL NOT NULL,
    updated_at  REAL NOT NULL
);
CREATE TABLE rate_limit_hits (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    key         TEXT NOT NULL,
    hit_at      TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE request_metrics (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    request_type    TEXT NOT NULL,
    model_id        INTEGER REFERENCES ai_models(id) ON DELETE SET NULL,
    user_id         TEXT REFERENCES users(id) ON DELETE SET NULL,
    tokens_in       INTEGER NOT NULL DEFAULT 0,
    tokens_out      INTEGER NOT NULL DEFAULT 0,
    duration_ms     INTEGER NOT NULL DEFAULT 0,
    queue_wait_ms   INTEGER NOT NULL DEFAULT 0,
    status          TEXT NOT NULL DEFAULT 'ok',
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
, "usage_estimated" INTEGER NOT NULL DEFAULT 0);
CREATE TABLE runtime_state (
    key         TEXT PRIMARY KEY,
    value       TEXT NOT NULL,
    updated_at  REAL NOT NULL
);
CREATE TABLE site_settings (
    id                  INTEGER PRIMARY KEY DEFAULT 1,
    site_name           TEXT    NOT NULL DEFAULT 'BananaChat',
    signup_mode         TEXT    NOT NULL DEFAULT 'invite'
                            CHECK(signup_mode IN ('invite', 'open', 'disabled')),
    maintenance_mode    INTEGER NOT NULL DEFAULT 0,
    maintenance_message TEXT    NOT NULL DEFAULT '',
    setup_done          INTEGER NOT NULL DEFAULT 0,
    default_theme_mode  TEXT    NOT NULL DEFAULT 'dark',
    primary_color       TEXT    NOT NULL DEFAULT '#e6be32',
    secondary_color     TEXT    NOT NULL DEFAULT '#1d1d1d',
    accent_color        TEXT    NOT NULL DEFAULT '#cda624',
    text_color          TEXT    NOT NULL DEFAULT '#ededed',
    sidebar_color       TEXT    NOT NULL DEFAULT '#181818',
    bg_color            TEXT    NOT NULL DEFAULT '#141414',
    light_primary_color TEXT    NOT NULL DEFAULT '#8a6500',
    light_secondary_color TEXT  NOT NULL DEFAULT '#ffffff',
    light_accent_color  TEXT    NOT NULL DEFAULT '#6f5000',
    light_text_color    TEXT    NOT NULL DEFAULT '#202124',
    light_sidebar_color TEXT    NOT NULL DEFAULT '#f4f1e8',
    light_bg_color      TEXT    NOT NULL DEFAULT '#faf9f5'
, default_daily_credits INTEGER, default_slow_credits INTEGER, warning_banner_enabled INTEGER NOT NULL DEFAULT 0, warning_banner_dismissible INTEGER NOT NULL DEFAULT 1, warning_banner_message TEXT NOT NULL DEFAULT '', music_enabled INTEGER NOT NULL DEFAULT 0, music_visible INTEGER NOT NULL DEFAULT 1, music_opt_in_allowed INTEGER NOT NULL DEFAULT 1, music_opt_out_allowed INTEGER NOT NULL DEFAULT 1, music_credit_multiplier REAL NOT NULL DEFAULT 2.0, music_playback_mode TEXT NOT NULL DEFAULT 'sequential', slow_credits_enabled INTEGER NOT NULL DEFAULT 1, api_rpm INTEGER, chat_rpm INTEGER, chat_daily_limit_enabled INTEGER NOT NULL DEFAULT 0, chat_daily_credits INTEGER, chat_daily_slow_credits INTEGER, music_bonus_mode TEXT NOT NULL DEFAULT 'multiplier', music_bonus_fixed_credits INTEGER NOT NULL DEFAULT 30, music_bonus_fixed_slow INTEGER NOT NULL DEFAULT 15, quota_auto_approve_enabled INTEGER NOT NULL DEFAULT 0, quota_auto_approve_max_credits INTEGER NOT NULL DEFAULT 0, quota_auto_approve_max_slow_credits INTEGER NOT NULL DEFAULT 0, "quota_auto_approve_max_weekly_credits" INTEGER NOT NULL DEFAULT 0, "limits_usage_reset_at" TEXT, "limits_weekly_reset_at" TEXT, "quota_auto_approve_max_tokens" INTEGER NOT NULL DEFAULT 0, "quota_auto_approve_max_slow_tokens" INTEGER NOT NULL DEFAULT 0, "quota_auto_approve_max_weekly_tokens" INTEGER NOT NULL DEFAULT 0, "music_bonus_fixed_tokens" INTEGER, "music_bonus_fixed_slow_tokens" INTEGER, "effort_gating_enabled" INTEGER NOT NULL DEFAULT 1, "effort_default_level" TEXT NOT NULL DEFAULT 'medium', "effort_auto_unlock" INTEGER NOT NULL DEFAULT 1, "effort_auto_active_days" INTEGER NOT NULL DEFAULT 30, "effort_auto_tokens" INTEGER NOT NULL DEFAULT 2000000, "effort_auto_period_days" INTEGER NOT NULL DEFAULT 60, "effort_auto_clean_days" INTEGER NOT NULL DEFAULT 90, "effort_auto_ceiling" TEXT NOT NULL DEFAULT 'high', "community_quota_enabled" INTEGER NOT NULL DEFAULT 1, "community_kinds" TEXT NOT NULL DEFAULT 'window,weekly,rate,temporary,effort', "community_min_supporters" INTEGER NOT NULL DEFAULT 3, "community_approval_percent" INTEGER NOT NULL DEFAULT 66, "community_coverage_percent" INTEGER NOT NULL DEFAULT 100, "community_hours" INTEGER NOT NULL DEFAULT 72, "community_boost_hours" INTEGER NOT NULL DEFAULT 168, "community_min_account_days" INTEGER NOT NULL DEFAULT 7, "community_max_pledge_percent" INTEGER NOT NULL DEFAULT 50, "quota_fallback_to_local" INTEGER NOT NULL DEFAULT 1, "quota_fallback_to_cloud" INTEGER NOT NULL DEFAULT 1, "chat_local_token_consumption" INTEGER NOT NULL DEFAULT 0, "chat_cloud_token_consumption" INTEGER NOT NULL DEFAULT 1, "music_bonus_fixed_weekly_tokens" INTEGER, "worker_offline_warning_enabled" INTEGER NOT NULL DEFAULT 1 CHECK(worker_offline_warning_enabled IN (0,1)), "admin_two_step_required" INTEGER NOT NULL DEFAULT 0 CHECK(admin_two_step_required IN (0,1)), "bm_mode_global" INTEGER NOT NULL DEFAULT 0 CHECK(bm_mode_global IN (0,1)), "bm_mode_self_service" INTEGER NOT NULL DEFAULT 1 CHECK(bm_mode_self_service IN (0,1)), "easter_mascot_motion" INTEGER NOT NULL DEFAULT 1 CHECK(easter_mascot_motion IN (0,1)), "easter_mascot_shades" INTEGER NOT NULL DEFAULT 1 CHECK(easter_mascot_shades IN (0,1)), "easter_konami" INTEGER NOT NULL DEFAULT 1 CHECK(easter_konami IN (0,1)));
INSERT INTO "site_settings" VALUES(1,'BananaChat','invite',0,'',1,'dark','#e6be32','#1d1d1d','#cda624','#ededed','#181818','#141414','#8a6500','#ffffff','#6f5000','#202124','#f4f1e8','#faf9f5',NULL,0,1,1,'Heads up',0,1,1,1,2.0,'sequential',0,NULL,20,0,NULL,0,'multiplier',30,0,0,0,0,0,NULL,NULL,0,0,0,45000,0,1,'medium',1,30,2000000,60,90,'high',1,'window,weekly,temporary',3,66,100,72,168,7,50,1,1,0,1,210000,1,0,0,1,1,1,1);
CREATE TABLE subscription_account_caps (
    account_id INTEGER NOT NULL REFERENCES subscription_accounts(id) ON DELETE CASCADE,
    family     TEXT NOT NULL,
    cap_pct    INTEGER CHECK(cap_pct BETWEEN 1 AND 100),
    window_cap INTEGER,
    weekly_cap INTEGER,
    PRIMARY KEY (account_id, family)
);
CREATE TABLE subscription_account_leases (
    account_id   INTEGER PRIMARY KEY REFERENCES subscription_accounts(id) ON DELETE CASCADE,
    lease_id     TEXT NOT NULL UNIQUE,
    provider     TEXT NOT NULL DEFAULT 'claude',
    heartbeat_at REAL NOT NULL,
    expires_at   REAL NOT NULL,
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE subscription_accounts (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    provider         TEXT NOT NULL DEFAULT 'claude' CHECK(provider IN ('claude', 'codex')),
    label            TEXT NOT NULL UNIQUE,
    status           TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active', 'disabled', 'error')),
    priority         INTEGER NOT NULL DEFAULT 0,
    note             TEXT NOT NULL DEFAULT '',
    window_limit     INTEGER,
    window_used      INTEGER NOT NULL DEFAULT 0,
    window_resets_at TEXT,
    weekly_limit     INTEGER,
    weekly_used      INTEGER NOT NULL DEFAULT 0,
    weekly_resets_at TEXT,
    window_cap_pct   INTEGER CHECK(window_cap_pct BETWEEN 1 AND 100),
    weekly_cap_pct   INTEGER CHECK(weekly_cap_pct BETWEEN 1 AND 100),
    quota_source     TEXT NOT NULL DEFAULT 'local' CHECK(quota_source IN ('local', 'reported')),
    quota_updated_at TEXT,
    quota_window_updated_at TEXT,
    quota_weekly_updated_at TEXT,
    cooldown_until   TEXT,
    last_checked_at  TEXT,
    last_error       TEXT NOT NULL DEFAULT '',
    created_at       TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at       TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE subscription_usage (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    lease_id      TEXT NOT NULL UNIQUE,
    account_id    INTEGER NOT NULL,
    provider      TEXT NOT NULL DEFAULT 'claude' CHECK(provider IN ('claude', 'codex')),
    family        TEXT NOT NULL DEFAULT '',
    tokens_in     INTEGER NOT NULL,
    tokens_out    INTEGER NOT NULL,
    created_at    TEXT NOT NULL DEFAULT (datetime('now')),
    created_epoch REAL NOT NULL
);
CREATE TABLE "user_effort_levels" (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    model_id    INTEGER REFERENCES ai_models(id) ON DELETE CASCADE,
    level       TEXT NOT NULL CHECK(level IN ('off', 'low', 'medium', 'high', 'extra', 'max')),
    pinned      INTEGER NOT NULL DEFAULT 0 CHECK(pinned IN (0, 1)),
    source      TEXT NOT NULL DEFAULT 'admin' CHECK(source IN ('admin', 'request', 'automatic')),
    updated_at  TEXT NOT NULL DEFAULT (datetime('now')),
    updated_by  TEXT REFERENCES users(id) ON DELETE SET NULL
);
CREATE TABLE user_limit_overrides (
    user_id             TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    pool                TEXT NOT NULL,
    rate_per_second     REAL,
    rate_burst          INTEGER,
    daily_credits       INTEGER,
    daily_slow_credits  INTEGER,
    weekly_credits      INTEGER,
    updated_at          TEXT NOT NULL DEFAULT (datetime('now')),
    updated_by          TEXT REFERENCES users(id) ON DELETE SET NULL, "rate_rules" TEXT, "window_tokens" INTEGER, "window_slow_tokens" INTEGER, "weekly_tokens" INTEGER, "automatic" TEXT,
    PRIMARY KEY (user_id, pool)
);
INSERT INTO "user_limit_overrides" VALUES('4lttj861','api',NULL,NULL,40,0,NULL,'2026-09-28 18:27:18','luladg3a',NULL,50000,0,NULL,NULL);
CREATE TABLE user_limits (
    user_id          TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    tier_id          INTEGER REFERENCES limit_tiers(id) ON DELETE SET NULL,
    tier_locked      INTEGER NOT NULL DEFAULT 0,
    tier_changed_at  TEXT,
    dynamic_exempt   INTEGER NOT NULL DEFAULT 0,
    speed            TEXT NOT NULL DEFAULT 'normal' CHECK(speed IN ('slow', 'normal', 'fast')),
    usage_reset_at   TEXT,
    weekly_reset_at  TEXT,
    updated_at       TEXT NOT NULL DEFAULT (datetime('now')),
    updated_by       TEXT REFERENCES users(id) ON DELETE SET NULL
, "effort_gating_off" INTEGER NOT NULL DEFAULT 0, "token_exempt" INTEGER NOT NULL DEFAULT 0 CHECK(token_exempt IN (0,1)), "rate_exempt" INTEGER NOT NULL DEFAULT 0 CHECK(rate_exempt IN (0,1)), "effort_auto_unlock_off" INTEGER NOT NULL DEFAULT 0 CHECK(effort_auto_unlock_off IN (0,1)));
CREATE TABLE user_model_limits (
    user_id        TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    model_id       INTEGER NOT NULL REFERENCES ai_models(id) ON DELETE CASCADE,
    rate_rules     TEXT,
    window_tokens  INTEGER,
    weekly_tokens  INTEGER,
    locked         INTEGER NOT NULL DEFAULT 0 CHECK(locked IN (0, 1)),
    updated_at     TEXT NOT NULL DEFAULT (datetime('now')),
    updated_by     TEXT REFERENCES users(id) ON DELETE SET NULL, "token_exempt" INTEGER NOT NULL DEFAULT 0 CHECK(token_exempt IN (0,1)), "rate_exempt" INTEGER NOT NULL DEFAULT 0 CHECK(rate_exempt IN (0,1)),
    PRIMARY KEY (user_id, model_id)
);
CREATE TABLE user_quota (
    user_id             TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    daily_credits       INTEGER NOT NULL DEFAULT 30,
    daily_slow_credits  INTEGER NOT NULL DEFAULT 15,
    updated_at          TEXT NOT NULL DEFAULT (datetime('now')),
    updated_by          TEXT REFERENCES users(id) ON DELETE SET NULL
);
INSERT INTO "user_quota" VALUES('4lttj861',40,0,'2026-09-28 18:27:18','luladg3a');
CREATE TABLE user_two_step (
            user_id          TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
            secret_encrypted TEXT NOT NULL,
            recovery_hashes  TEXT NOT NULL DEFAULT '[]',
            last_counter     INTEGER NOT NULL DEFAULT -1,
            enabled_at       TEXT NOT NULL
        );
CREATE TABLE users (
    id              TEXT PRIMARY KEY,
    username        TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password        TEXT NOT NULL,
    role            TEXT NOT NULL DEFAULT 'user'
                        CHECK(role IN ('user', 'admin')),
    suspended       INTEGER NOT NULL DEFAULT 0,
    suspended_until TEXT,
    invite_code     TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    last_login_at   TEXT,
    accessibility   TEXT
, session_version INTEGER NOT NULL DEFAULT 0, music_opted_in INTEGER NOT NULL DEFAULT 0, music_forced INTEGER NOT NULL DEFAULT 0, "last_suspension_at" TEXT, "bm_mode" INTEGER NOT NULL DEFAULT 0 CHECK(bm_mode IN (0,1)), "bm_mode_control" TEXT NOT NULL DEFAULT 'site' CHECK(bm_mode_control IN ('site', 'self', 'admin')), "device_epoch" TEXT);
INSERT INTO "users" VALUES('luladg3a','admin','pbkdf2:sha256:1000000$idPbMHMnqU3kFjim$cfb77ff906921a943e97e805aecdbe64d6e5b6e57c3f62e3674590aa09455292','admin',0,NULL,NULL,'2026-09-28 18:27:18',NULL,NULL,0,0,0,NULL,0,'site',NULL);
INSERT INTO "users" VALUES('4lttj861','alice','pbkdf2:sha256:1000000$1Cw5yL8KXkplySLM$c80cd2566403c4bb609f854e29303efe97f9aa05b6a4b53c74192e196fcc0e71','user',0,NULL,NULL,'2026-09-28 18:27:18',NULL,'{"theme_mode":"light","interface_language":"en","font_scale":1.0,"contrast":0,"sidebar_width":260,"custom_bg":"","custom_text":"","custom_primary":"","custom_secondary":"","custom_accent":"","custom_sidebar":"","background_image":"","line_height":0,"letter_spacing":0,"reduce_motion":0,"semantic_bold":0,"semantic_italic":0,"semantic_code":0,"semantic_link":0,"semantic_heading":0}',0,0,0,NULL,0,'site',NULL);
CREATE TABLE worker_access_keys (
            id            TEXT PRIMARY KEY,
            token_hash    TEXT NOT NULL UNIQUE,
            label         TEXT NOT NULL DEFAULT '',
            created_by    TEXT REFERENCES users(id) ON DELETE CASCADE,
            created_at    REAL NOT NULL,
            expires_at    REAL NOT NULL,
            revoked_at    REAL,
            last_used_at  REAL
        );
CREATE TABLE worker_commands (
            id            TEXT PRIMARY KEY,
            worker_id     TEXT NOT NULL REFERENCES worker_nodes(id) ON DELETE CASCADE,
            kind          TEXT NOT NULL CHECK(kind IN ('pull', 'delete')),
            model_name    TEXT NOT NULL,
            status        TEXT NOT NULL DEFAULT 'queued'
                          CHECK(status IN ('queued', 'running', 'done', 'failed', 'cancelled')),
            progress_pct  INTEGER NOT NULL DEFAULT 0,
            detail        TEXT NOT NULL DEFAULT '',
            bytes_done    INTEGER,
            bytes_total   INTEGER,
            requested_by  TEXT REFERENCES users(id) ON DELETE SET NULL,
            created_at    REAL NOT NULL,
            started_at    REAL,
            updated_at    REAL NOT NULL,
            finished_at   REAL,
            error         TEXT
        );
CREATE TABLE worker_job_chunks (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id          TEXT NOT NULL REFERENCES worker_jobs(id) ON DELETE CASCADE,
    seq             INTEGER NOT NULL,
    content         TEXT NOT NULL DEFAULT '',
    done            INTEGER NOT NULL DEFAULT 0,
    created_at      REAL NOT NULL, "thinking" TEXT NOT NULL DEFAULT '',
    UNIQUE(job_id, seq)
);
CREATE TABLE worker_jobs (
    id              TEXT PRIMARY KEY,
    worker_id       TEXT REFERENCES worker_nodes(id) ON DELETE SET NULL,
    model_name      TEXT NOT NULL,
    messages        TEXT NOT NULL,  -- JSON
    options         TEXT,           -- JSON
    status          TEXT NOT NULL DEFAULT 'pending'
                        CHECK(status IN ('pending','claimed','streaming','done','failed','timeout')),
    priority        INTEGER NOT NULL DEFAULT 2,
    stop_requested  INTEGER NOT NULL DEFAULT 0,
    created_at      REAL NOT NULL,
    claimed_at      REAL,
    done_at         REAL,
    heartbeat_at    REAL,
    tokens_in       INTEGER NOT NULL DEFAULT 0,
    tokens_out      INTEGER NOT NULL DEFAULT 0,
    error_message   TEXT
, "stream_bytes" INTEGER NOT NULL DEFAULT 0, "next_chunk_seq" INTEGER NOT NULL DEFAULT 0, "finish_reason" TEXT NOT NULL DEFAULT 'stop', "requeues" INTEGER NOT NULL DEFAULT 0, "deferred_by" TEXT, "requested_by" TEXT, "fault" TEXT CHECK(fault IS NULL OR fault IN ('worker','request')), "think" TEXT);
CREATE TABLE worker_nodes (
    id              TEXT PRIMARY KEY,
    name            TEXT NOT NULL,
    token_hash      TEXT NOT NULL UNIQUE,
    platform        TEXT,
    gpu_name        TEXT,
    gpu_util        REAL,
    ollama_version  TEXT,
    capabilities    TEXT,           -- JSON: {"models": [...]}
    activity_state  TEXT,           -- idle/light/active/gaming
    status          TEXT NOT NULL DEFAULT 'offline'
                        CHECK(status IN ('online', 'busy', 'offline', 'disabled')),
    last_heartbeat  REAL,
    registered_at   TEXT NOT NULL DEFAULT (datetime('now'))
, "strikes" INTEGER NOT NULL DEFAULT 0, "cooldown_until" REAL, "remote_info" TEXT, "remote_armed_until" REAL, "virtual_ip" TEXT, "system_info" TEXT);
CREATE TABLE worker_tunnels (
            id            TEXT PRIMARY KEY,
            worker_id     TEXT NOT NULL REFERENCES worker_nodes(id) ON DELETE CASCADE,
            kind          TEXT NOT NULL CHECK(kind IN ('shell', 'ssh', 'vnc', 'rdp', 'tcp')),
            target_host   TEXT NOT NULL,
            target_port   INTEGER NOT NULL,
            status        TEXT NOT NULL DEFAULT 'pending'
                          CHECK(status IN ('pending', 'connecting', 'open', 'closed', 'failed')),
            created_by    TEXT REFERENCES users(id) ON DELETE SET NULL,
            access_key_id TEXT REFERENCES worker_access_keys(id) ON DELETE CASCADE,
            client_ip     TEXT,
            created_at    REAL NOT NULL,
            claimed_at    REAL,
            opened_at     REAL,
            closed_at     REAL,
            error         TEXT,
            bytes_up      INTEGER NOT NULL DEFAULT 0,
            bytes_down    INTEGER NOT NULL DEFAULT 0
        );
CREATE INDEX idx_model_access_memberships_user
    ON model_access_memberships(user_id, scope, resource_id);
CREATE INDEX idx_model_access_requests_status
    ON model_access_requests(status, created_at);
CREATE UNIQUE INDEX idx_model_access_requests_one_pending
    ON model_access_requests(scope, resource_id, user_id)
    WHERE status='pending';
CREATE UNIQUE INDEX idx_personalities_user_name
    ON personalities(user_id, name COLLATE NOCASE);
CREATE INDEX idx_personalities_user
    ON personalities(user_id, updated_at);
CREATE INDEX idx_image_credit_reservations_user
    ON image_credit_reservations(user_id, created_at);
CREATE INDEX idx_chat_sessions_user ON chat_sessions(user_id, updated_at);
CREATE INDEX idx_chat_messages_session ON chat_messages(session_id, created_at);
CREATE INDEX idx_chat_attachments_message ON chat_attachments(message_id);
CREATE INDEX idx_api_tokens_user ON api_tokens(user_id);
CREATE INDEX idx_api_tokens_hash ON api_tokens(token_hash);
CREATE INDEX idx_request_metrics_date ON request_metrics(created_at);
CREATE INDEX idx_compute_snapshots_date ON compute_snapshots(recorded_at);
CREATE INDEX idx_incognito_audit_user ON incognito_audit(user_id, created_at);
CREATE INDEX idx_login_attempts_ip ON login_attempts(ip_address, attempted_at);
CREATE INDEX idx_rate_limit_key ON rate_limit_hits(key, hit_at);
CREATE INDEX idx_inference_queue_order
    ON inference_queue(status, priority, seq);
CREATE INDEX idx_inference_queue_heartbeat
    ON inference_queue(heartbeat_at);
CREATE INDEX idx_active_streams_heartbeat
    ON active_streams(heartbeat_at);
CREATE INDEX idx_pull_jobs_status
    ON model_pull_jobs(status, created_at);
CREATE INDEX idx_worker_jobs_status
    ON worker_jobs(status, priority, created_at);
CREATE INDEX idx_worker_jobs_heartbeat
    ON worker_jobs(heartbeat_at);
CREATE INDEX idx_worker_chunks_job
    ON worker_job_chunks(job_id, seq);
CREATE INDEX idx_worker_nodes_heartbeat
    ON worker_nodes(status, last_heartbeat);
CREATE UNIQUE INDEX idx_pull_jobs_idempotency ON model_pull_jobs(idempotency_key);
CREATE INDEX idx_image_credit_reservations_updated ON image_credit_reservations(updated_at);
CREATE UNIQUE INDEX idx_inference_owner_running ON inference_queue(owner_key) WHERE status='running' AND owner_key IS NOT NULL;
CREATE INDEX idx_chat_messages_session_id ON chat_messages(session_id,id);
CREATE INDEX idx_incognito_audit_session ON incognito_audit(session_id);
CREATE INDEX idx_chat_sessions_generation_message ON chat_sessions(generation_message_id);
CREATE INDEX idx_chat_sessions_personality ON chat_sessions(personality_id);
CREATE INDEX idx_chat_sessions_retention ON chat_sessions(is_incognito, deleted_at, updated_at);
CREATE INDEX idx_chat_messages_model ON chat_messages(model_id);
CREATE INDEX idx_active_streams_user_message ON active_streams(user_message_id);
CREATE INDEX idx_worker_jobs_worker ON worker_jobs(worker_id, status);
CREATE INDEX idx_worker_jobs_done ON worker_jobs(status, done_at);
CREATE INDEX idx_rate_limit_hit_at ON rate_limit_hits(hit_at);
CREATE INDEX idx_login_attempts_at ON login_attempts(attempted_at);
CREATE INDEX idx_invite_usage_code ON invite_code_usage(invite_code_id);
CREATE INDEX idx_invite_usage_user ON invite_code_usage(user_id);
CREATE INDEX idx_category_assignments_category ON model_category_assignments(category_id);
CREATE INDEX idx_request_metrics_user ON request_metrics(user_id, created_at);
CREATE INDEX idx_request_metrics_model ON request_metrics(model_id);
CREATE INDEX idx_image_reservations_token ON image_credit_reservations(token_id);
CREATE INDEX idx_access_requests_user ON model_access_requests(user_id, created_at);
CREATE INDEX idx_auth_sessions_user ON auth_sessions(user_id, last_seen_at);
CREATE INDEX idx_auth_sessions_expiry ON auth_sessions(expires_at);
CREATE INDEX idx_audit_log_date ON audit_log(created_at);
CREATE INDEX idx_audit_log_actor ON audit_log(actor_id, created_at);
CREATE INDEX idx_user_limits_tier ON user_limits(tier_id);
CREATE INDEX idx_user_limits_updated_by ON user_limits(updated_by);
CREATE INDEX idx_user_limit_overrides_updated_by ON user_limit_overrides(updated_by);
CREATE INDEX idx_rate_buckets_updated ON rate_buckets(updated_at);
CREATE INDEX idx_credit_ledger_user_date ON credit_ledger(user_id, created_at);
CREATE INDEX idx_credit_ledger_token ON credit_ledger(token_id);
CREATE INDEX idx_credit_ledger_model ON credit_ledger(model_id);
CREATE INDEX idx_credit_ledger_date ON credit_ledger(created_at);
CREATE UNIQUE INDEX idx_personalities_share_token ON personalities(share_token) WHERE share_token IS NOT NULL;
CREATE INDEX idx_personalities_kind ON personalities(kind, is_enabled);
CREATE INDEX idx_personality_defaults_personality ON personality_defaults(personality_id);
CREATE TRIGGER personalities_keep_featured
BEFORE DELETE ON users
WHEN EXISTS (SELECT 1 FROM personalities WHERE user_id=OLD.id AND kind='featured')
 AND EXISTS (SELECT 1 FROM users WHERE role='admin' AND id<>OLD.id)
BEGIN
    UPDATE OR IGNORE personalities
       SET user_id=(SELECT id FROM users WHERE role='admin' AND id<>OLD.id ORDER BY suspended, created_at, id LIMIT 1)
     WHERE user_id=OLD.id AND kind='featured';
    UPDATE OR IGNORE personalities
       SET user_id=(SELECT id FROM users WHERE role='admin' AND id<>OLD.id ORDER BY suspended, created_at, id LIMIT 1),
           name=substr(name, 1, 64) || ' #' || id
     WHERE user_id=OLD.id AND kind='featured';
END;
CREATE INDEX idx_agent_tasks_user ON agent_tasks(user_id, created_at);
CREATE INDEX idx_agent_tasks_status ON agent_tasks(status, heartbeat_at);
CREATE INDEX idx_agent_tasks_sandbox ON agent_tasks(sandbox_expires_at);
CREATE INDEX idx_agent_tasks_model ON agent_tasks(model_id);
CREATE INDEX idx_agent_steps_task ON agent_steps(task_id, id);
CREATE INDEX idx_agent_messages_task ON agent_messages(task_id, consumed_at);
CREATE TRIGGER cleanup_model_access_after_category_delete
            AFTER DELETE ON model_categories
            BEGIN
                DELETE FROM model_access_policies
                WHERE scope='category' AND resource_id=OLD.id;
            END;
CREATE INDEX idx_model_limit_policy_updated_by ON model_limit_policy(updated_by);
CREATE INDEX idx_user_model_limits_model ON user_model_limits(model_id);
CREATE INDEX idx_user_model_limits_updated_by ON user_model_limits(updated_by);
CREATE INDEX idx_credit_ledger_user_model_date ON credit_ledger(user_id, model_id, created_at);
CREATE INDEX idx_limit_grants_user ON limit_grants(user_id, ends_at);
CREATE INDEX idx_limit_grants_model ON limit_grants(model_id);
CREATE INDEX idx_limit_grants_created_by ON limit_grants(created_by);
CREATE INDEX idx_limit_grants_revoked_by ON limit_grants(revoked_by);
CREATE INDEX idx_model_events_model ON model_lifecycle_events(model_id, id);
CREATE INDEX idx_model_events_created ON model_lifecycle_events(created_at);
CREATE INDEX idx_inference_queue_model ON inference_queue(model_name);
CREATE INDEX idx_pull_jobs_queue ON model_pull_jobs(status, paused, queue_position, id);
CREATE UNIQUE INDEX idx_pull_jobs_one_active ON model_pull_jobs(backend, ollama_name) WHERE status IN ('queued', 'pulling');
CREATE UNIQUE INDEX idx_quota_requests_one_pending ON quota_requests(user_id) WHERE status='pending';
CREATE INDEX idx_quota_requests_user ON quota_requests(user_id, created_at);
CREATE INDEX idx_quota_requests_grant ON quota_requests(grant_id);
CREATE INDEX idx_quota_requests_model ON quota_requests(model_id);
CREATE INDEX idx_quota_votes_user ON quota_request_votes(user_id, ends_at);
CREATE INDEX idx_quota_votes_model ON quota_request_votes(model_id);
CREATE UNIQUE INDEX idx_user_effort_levels_key ON user_effort_levels(user_id, IFNULL(model_id, 0));
CREATE INDEX idx_user_effort_levels_model ON user_effort_levels(model_id);
CREATE INDEX idx_user_effort_levels_updated_by ON user_effort_levels(updated_by);
CREATE INDEX idx_completion_leases_heartbeat ON completion_leases(heartbeat_at);
CREATE INDEX idx_worker_jobs_requested_by ON worker_jobs(requested_by, done_at);
CREATE TRIGGER cleanup_model_access_after_model_delete
            AFTER DELETE ON ai_models
            BEGIN
                DELETE FROM model_access_policies
                WHERE scope='model' AND resource_id=OLD.id;
            END;
CREATE INDEX idx_ai_models_replacement ON ai_models(replacement_id);
CREATE TRIGGER keep_model_label_on_model_delete BEFORE DELETE ON ai_models
BEGIN
    UPDATE chat_messages SET model_label=OLD.display_name WHERE model_id=OLD.id AND model_label IS NULL;
END;
CREATE INDEX idx_models_external_provider ON ai_models(external_provider_id);
CREATE INDEX idx_subscription_accounts_route
    ON subscription_accounts(provider, status, priority, id);
CREATE INDEX idx_subscription_leases_expiry
    ON subscription_account_leases(expires_at);
CREATE INDEX idx_subscription_usage_window
    ON subscription_usage(account_id, created_epoch);
CREATE INDEX idx_subscription_usage_scope
    ON subscription_usage(account_id, family, created_epoch);
CREATE UNIQUE INDEX idx_worker_nodes_virtual_ip ON worker_nodes(virtual_ip) WHERE virtual_ip IS NOT NULL;
CREATE INDEX idx_worker_tunnels_worker ON worker_tunnels(worker_id, status);
CREATE INDEX idx_worker_tunnels_created ON worker_tunnels(created_at);
CREATE INDEX idx_worker_commands_worker ON worker_commands(worker_id, status);
CREATE INDEX idx_inference_queue_lane ON inference_queue(lane, status);
DELETE FROM "sqlite_sequence";
INSERT INTO "sqlite_sequence" VALUES('model_categories',1);
INSERT INTO "sqlite_sequence" VALUES('model_category_assignments',1);
INSERT INTO "sqlite_sequence" VALUES('api_tokens',1);
INSERT INTO "sqlite_sequence" VALUES('chat_messages',4);
INSERT INTO "sqlite_sequence" VALUES('incognito_audit',1);
INSERT INTO "sqlite_sequence" VALUES('personalities',1);
INSERT INTO "sqlite_sequence" VALUES('invite_codes',1);
INSERT INTO "sqlite_sequence" VALUES('compute_snapshots',1);
INSERT INTO "sqlite_sequence" VALUES('limit_tiers',3);
INSERT INTO "sqlite_sequence" VALUES('credit_ledger',2);
INSERT INTO "sqlite_sequence" VALUES('limit_grants',0);
INSERT INTO "sqlite_sequence" VALUES('quota_requests',0);
INSERT INTO "sqlite_sequence" VALUES('user_effort_levels',0);
INSERT INTO "sqlite_sequence" VALUES('ai_models',2);
COMMIT;
