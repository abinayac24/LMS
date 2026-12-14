CREATE FUNCTION platform.app_organization_id() RETURNS uuid
    LANGUAGE sql STABLE PARALLEL SAFE
    SET search_path TO 'pg_catalog', 'pg_temp'
    AS $$ SELECT NULLIF(current_setting('app.organization_id', true), '')::uuid $$;

CREATE FUNCTION platform.app_user_id() RETURNS uuid
    LANGUAGE sql STABLE PARALLEL SAFE
    SET search_path TO 'pg_catalog', 'pg_temp'
    AS $$ SELECT NULLIF(current_setting('app.user_id', true), '')::uuid $$;

CREATE FUNCTION platform.app_workspace_id() RETURNS uuid
    LANGUAGE sql STABLE PARALLEL SAFE
    SET search_path TO 'pg_catalog', 'pg_temp'
    AS $$ SELECT NULLIF(current_setting('app.workspace_id', true), '')::uuid $$;

CREATE FUNCTION platform.audit_events_reject_change() RETURNS trigger
    LANGUAGE plpgsql
    SET search_path TO 'pg_catalog', 'pg_temp'
    AS $$
        BEGIN
            RAISE EXCEPTION 'audit_events is append-only (% is not allowed)', TG_OP
                USING ERRCODE = 'restrict_violation';
        END
        $$;

CREATE FUNCTION platform.auth_email() RETURNS text
    LANGUAGE sql STABLE PARALLEL SAFE
    SET search_path TO 'pg_catalog', 'pg_temp'
    AS $$ SELECT NULLIF(current_setting('app.auth_email', true), '') $$;

CREATE FUNCTION platform.auth_invitation_id() RETURNS uuid
    LANGUAGE sql STABLE PARALLEL SAFE
    SET search_path TO 'pg_catalog', 'pg_temp'
    AS $$ SELECT NULLIF(current_setting('app.auth_invitation_id', true), '')::uuid $$;

CREATE FUNCTION platform.auth_invitation_token_hash() RETURNS text
    LANGUAGE sql STABLE PARALLEL SAFE
    SET search_path TO 'pg_catalog', 'pg_temp'
    AS $$ SELECT NULLIF(current_setting('app.auth_invitation_token_hash', true), '') $$;

CREATE FUNCTION platform.auth_refresh_hash() RETURNS text
    LANGUAGE sql STABLE PARALLEL SAFE
    SET search_path TO 'pg_catalog', 'pg_temp'
    AS $$ SELECT NULLIF(current_setting('app.auth_refresh_hash', true), '') $$;

CREATE FUNCTION platform.auth_sessions_no_unrevoke() RETURNS trigger
    LANGUAGE plpgsql
    SET search_path TO 'pg_catalog', 'pg_temp'
    AS $$
        BEGIN
            IF OLD.revoked_at IS NOT NULL
               AND (NEW.revoked_at IS DISTINCT FROM OLD.revoked_at
                    OR NEW.revoked_reason IS DISTINCT FROM OLD.revoked_reason) THEN
                RAISE EXCEPTION 'a revoked session cannot be changed'
                    USING ERRCODE = 'restrict_violation';
            END IF;
            RETURN NEW;
        END
        $$;

CREATE FUNCTION platform.auth_user_id() RETURNS uuid
    LANGUAGE sql STABLE PARALLEL SAFE
    SET search_path TO 'pg_catalog', 'pg_temp'
    AS $$ SELECT NULLIF(current_setting('app.auth_user_id', true), '')::uuid $$;

CREATE FUNCTION platform.invitations_guard() RETURNS trigger
    LANGUAGE plpgsql
    SET search_path TO 'pg_catalog', 'pg_temp'
    AS $$
        BEGIN
            IF OLD.status <> 'PENDING' THEN
                RAISE EXCEPTION 'invitation is %, it cannot be changed', OLD.status
                    USING ERRCODE = 'restrict_violation';
            END IF;
            RETURN NEW;
        END
        $$;

CREATE FUNCTION platform.may_change_system_roles() RETURNS boolean
    LANGUAGE sql STABLE
    SET search_path TO 'pg_catalog', 'pg_temp'
    AS $$
            SELECT current_user = 'agnohire_migrator'
                OR COALESCE((SELECT rolsuper FROM pg_roles WHERE rolname = current_user), false)
        $$;

CREATE FUNCTION platform.prevent_column_change() RETURNS trigger
    LANGUAGE plpgsql
    SET search_path TO 'pg_catalog', 'pg_temp'
    AS $$
        DECLARE
            col text;
        BEGIN
            FOREACH col IN ARRAY TG_ARGV LOOP
                IF to_jsonb(NEW) -> col IS DISTINCT FROM to_jsonb(OLD) -> col THEN
                    RAISE EXCEPTION 'column "%" of table "%" is immutable', col, TG_TABLE_NAME
                        USING ERRCODE = 'restrict_violation';
                END IF;
            END LOOP;
            RETURN NEW;
        END
        $$;

CREATE FUNCTION platform.protect_system_role_permissions() RETURNS trigger
    LANGUAGE plpgsql
    SET search_path TO 'pg_catalog', 'pg_temp'
    AS $$
        BEGIN
            IF platform.may_change_system_roles() THEN
                RETURN COALESCE(NEW, OLD);
            END IF;
            -- role_id is immutable (trg_role_permissions_immutable), so one id covers every op.
            -- Read under the caller's RLS. A role the caller cannot see cannot be linked anyway
            -- (the runtime roles' own role_permissions policies look through roles too).
            IF EXISTS (SELECT 1 FROM platform.roles r
                       WHERE r.is_system AND r.id = COALESCE(NEW.role_id, OLD.role_id)) THEN
                RAISE EXCEPTION 'system roles are read-only' USING ERRCODE = 'restrict_violation';
            END IF;
            RETURN COALESCE(NEW, OLD);
        END
        $$;

CREATE FUNCTION platform.protect_system_roles() RETURNS trigger
    LANGUAGE plpgsql
    SET search_path TO 'pg_catalog', 'pg_temp'
    AS $$
        BEGIN
            IF platform.may_change_system_roles() THEN
                RETURN COALESCE(NEW, OLD);
            END IF;
            IF TG_OP IN ('UPDATE', 'DELETE') AND OLD.is_system THEN
                RAISE EXCEPTION 'system roles are read-only' USING ERRCODE = 'restrict_violation';
            END IF;
            IF TG_OP IN ('INSERT', 'UPDATE') AND NEW.is_system THEN
                RAISE EXCEPTION 'system roles are read-only' USING ERRCODE = 'restrict_violation';
            END IF;
            RETURN COALESCE(NEW, OLD);
        END
        $$;

CREATE FUNCTION platform.touch_row() RETURNS trigger
    LANGUAGE plpgsql
    SET search_path TO 'pg_catalog', 'pg_temp'
    AS $$
        BEGIN
            NEW.version := OLD.version + 1;
            NEW.updated_at := now();
            RETURN NEW;
        END
        $$;

CREATE TABLE platform.audit_events (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    occurred_at timestamp with time zone DEFAULT now() NOT NULL,
    actor_user_id uuid,
    organization_id uuid,
    workspace_id uuid,
    action text NOT NULL,
    resource_type text NOT NULL,
    resource_id uuid,
    request_id text,
    ip_address inet,
    before_values jsonb,
    after_values jsonb,
    reason text,
    CONSTRAINT ck_audit_events_action CHECK ((btrim(action) <> ''::text)),
    CONSTRAINT ck_audit_events_resource_type CHECK ((btrim(resource_type) <> ''::text)),
    CONSTRAINT ck_audit_events_workspace_needs_org CHECK (((workspace_id IS NULL) OR (organization_id IS NOT NULL)))
);

ALTER TABLE ONLY platform.audit_events FORCE ROW LEVEL SECURITY;

CREATE TABLE platform.auth_sessions (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid NOT NULL,
    audience text NOT NULL,
    amr text[] DEFAULT ARRAY['pwd'::text] NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    last_used_at timestamp with time zone DEFAULT now() NOT NULL,
    expires_at timestamp with time zone NOT NULL,
    revoked_at timestamp with time zone,
    revoked_reason text,
    ip_address inet,
    user_agent text,
    CONSTRAINT ck_auth_sessions_audience CHECK ((audience = ANY (ARRAY['tenant'::text, 'platform'::text]))),
    CONSTRAINT ck_auth_sessions_reason CHECK (((revoked_reason IS NULL) OR (revoked_reason = ANY (ARRAY['logout'::text, 'user_revoked'::text, 'reuse_detected'::text, 'admin_revoked'::text, 'password_changed'::text, 'expired'::text])))),
    CONSTRAINT ck_auth_sessions_revoked CHECK (((revoked_at IS NULL) = (revoked_reason IS NULL))),
    CONSTRAINT ck_auth_sessions_user_agent CHECK ((length(user_agent) <= 255))
);

ALTER TABLE ONLY platform.auth_sessions FORCE ROW LEVEL SECURITY;

CREATE TABLE platform.customer_profiles (
    organization_id uuid NOT NULL,
    account_manager_id uuid,
    account_manager_account_type text DEFAULT 'PLATFORM'::text NOT NULL,
    lead_source text,
    internal_notes text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    version integer DEFAULT 1 NOT NULL,
    CONSTRAINT ck_customer_profiles_lead_source CHECK (((lead_source IS NULL) OR (btrim(lead_source) <> ''::text))),
    CONSTRAINT ck_customer_profiles_mgr_account_type CHECK ((account_manager_account_type = 'PLATFORM'::text))
);

ALTER TABLE ONLY platform.customer_profiles FORCE ROW LEVEL SECURITY;

CREATE TABLE platform.email_settings (
    id boolean DEFAULT true NOT NULL,
    host text NOT NULL,
    port integer NOT NULL,
    security text NOT NULL,
    username text,
    password_encrypted text,
    mail_from text NOT NULL,
    version integer DEFAULT 1 NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    created_by uuid,
    updated_by uuid,
    CONSTRAINT ck_email_settings_host CHECK ((((char_length(host) >= 1) AND (char_length(host) <= 253)) AND (host ~ '^[A-Za-z0-9._-]+$'::text))),
    CONSTRAINT ck_email_settings_login_pair CHECK (((username IS NULL) = (password_encrypted IS NULL))),
    CONSTRAINT ck_email_settings_mail_from CHECK ((((char_length(mail_from) >= 3) AND (char_length(mail_from) <= 254)) AND (mail_from ~ '^[^@\s]+@[^@\s]+$'::text))),
    CONSTRAINT ck_email_settings_password CHECK (((char_length(password_encrypted) >= 1) AND (char_length(password_encrypted) <= 4096))),
    CONSTRAINT ck_email_settings_port CHECK (((port >= 1) AND (port <= 65535))),
    CONSTRAINT ck_email_settings_security CHECK ((security = ANY (ARRAY['none'::text, 'starttls'::text, 'ssl'::text]))),
    CONSTRAINT ck_email_settings_singleton CHECK (id),
    CONSTRAINT ck_email_settings_username CHECK (((char_length(username) >= 1) AND (char_length(username) <= 255)))
);

ALTER TABLE ONLY platform.email_settings FORCE ROW LEVEL SECURITY;

CREATE TABLE platform.invitations (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    scope text NOT NULL,
    organization_id uuid,
    workspace_id uuid,
    email text NOT NULL,
    role_id uuid NOT NULL,
    token_hash text NOT NULL,
    token_version integer DEFAULT 1 NOT NULL,
    status text DEFAULT 'PENDING'::text NOT NULL,
    expires_at timestamp with time zone NOT NULL,
    invited_by uuid,
    accepted_by uuid,
    accepted_at timestamp with time zone,
    revoked_at timestamp with time zone,
    last_sent_at timestamp with time zone,
    resend_count integer DEFAULT 0 NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_by uuid,
    version integer DEFAULT 1 NOT NULL,
    CONSTRAINT ck_invitations_accepted CHECK (((status = 'ACCEPTED'::text) = ((accepted_by IS NOT NULL) AND (accepted_at IS NOT NULL)))),
    CONSTRAINT ck_invitations_counters CHECK (((token_version >= 1) AND (resend_count >= 0))),
    CONSTRAINT ck_invitations_email CHECK (((email = lower(btrim(email))) AND (email ~ '^[^@\s]+@[^@\s]+$'::text))),
    CONSTRAINT ck_invitations_revoked CHECK (((status = 'REVOKED'::text) = (revoked_at IS NOT NULL))),
    CONSTRAINT ck_invitations_scope_matrix CHECK ((((scope = 'platform'::text) AND (organization_id IS NULL) AND (workspace_id IS NULL)) OR ((scope = 'organization'::text) AND (organization_id IS NOT NULL) AND (workspace_id IS NULL)) OR ((scope = 'workspace'::text) AND (organization_id IS NOT NULL) AND (workspace_id IS NOT NULL)))),
    CONSTRAINT ck_invitations_status CHECK ((status = ANY (ARRAY['PENDING'::text, 'ACCEPTED'::text, 'REVOKED'::text]))),
    CONSTRAINT ck_invitations_token_hash CHECK ((token_hash ~ '^[0-9a-f]{64}$'::text))
);

ALTER TABLE ONLY platform.invitations FORCE ROW LEVEL SECURITY;

CREATE TABLE platform.permissions (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    code text NOT NULL,
    description text DEFAULT ''::text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_permissions_code CHECK ((code ~ '^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$'::text))
);

CREATE TABLE platform.refresh_tokens (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    session_id uuid NOT NULL,
    user_id uuid NOT NULL,
    token_hash text NOT NULL,
    issued_at timestamp with time zone DEFAULT now() NOT NULL,
    expires_at timestamp with time zone NOT NULL,
    used_at timestamp with time zone,
    replaced_by uuid,
    CONSTRAINT ck_refresh_tokens_hash CHECK ((token_hash ~ '^[0-9a-f]{64}$'::text))
);

ALTER TABLE ONLY platform.refresh_tokens FORCE ROW LEVEL SECURITY;

CREATE TABLE platform.role_assignments (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid NOT NULL,
    user_account_type text NOT NULL,
    role_id uuid NOT NULL,
    scope text NOT NULL,
    organization_id uuid,
    workspace_id uuid,
    resource_ids jsonb DEFAULT '{}'::jsonb NOT NULL,
    status text DEFAULT 'ACTIVE'::text NOT NULL,
    expires_at timestamp with time zone,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    created_by uuid,
    updated_by uuid,
    deleted_at timestamp with time zone,
    version integer DEFAULT 1 NOT NULL,
    CONSTRAINT ck_role_assignments_account_scope CHECK (((scope = 'platform'::text) = (user_account_type = 'PLATFORM'::text))),
    CONSTRAINT ck_role_assignments_resource_ids CHECK ((jsonb_typeof(resource_ids) = 'object'::text)),
    CONSTRAINT ck_role_assignments_scope_matrix CHECK ((((scope = 'platform'::text) AND (organization_id IS NULL) AND (workspace_id IS NULL)) OR ((scope = 'organization'::text) AND (organization_id IS NOT NULL) AND (workspace_id IS NULL)) OR ((scope = 'workspace'::text) AND (organization_id IS NOT NULL) AND (workspace_id IS NOT NULL)))),
    CONSTRAINT ck_role_assignments_status CHECK ((status = ANY (ARRAY['ACTIVE'::text, 'SUSPENDED'::text, 'REVOKED'::text])))
);

ALTER TABLE ONLY platform.role_assignments FORCE ROW LEVEL SECURITY;

CREATE TABLE platform.role_permissions (
    role_id uuid NOT NULL,
    permission_id uuid NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    created_by uuid,
    conditions jsonb DEFAULT '{}'::jsonb NOT NULL,
    CONSTRAINT ck_role_permissions_conditions CHECK ((jsonb_typeof(conditions) = 'object'::text))
);

ALTER TABLE ONLY platform.role_permissions FORCE ROW LEVEL SECURITY;

CREATE TABLE platform.roles (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    scope text NOT NULL,
    organization_id uuid,
    workspace_id uuid,
    code text NOT NULL,
    name text NOT NULL,
    is_system boolean DEFAULT false NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    created_by uuid,
    updated_by uuid,
    deleted_at timestamp with time zone,
    version integer DEFAULT 1 NOT NULL,
    description text,
    CONSTRAINT ck_roles_code CHECK ((code ~ '^[a-z][a-z0-9_]{1,63}$'::text)),
    CONSTRAINT ck_roles_description CHECK ((char_length(description) <= 500)),
    CONSTRAINT ck_roles_name CHECK ((btrim(name) <> ''::text)),
    CONSTRAINT ck_roles_scope_matrix CHECK ((((scope = 'platform'::text) AND (organization_id IS NULL) AND (workspace_id IS NULL)) OR ((scope = 'organization'::text) AND (organization_id IS NOT NULL) AND (workspace_id IS NULL)) OR ((scope = 'workspace'::text) AND (organization_id IS NOT NULL) AND (workspace_id IS NOT NULL))))
);

ALTER TABLE ONLY platform.roles FORCE ROW LEVEL SECURITY;

CREATE TABLE platform.user_credentials (
    user_id uuid NOT NULL,
    password_hash text NOT NULL,
    password_changed_at timestamp with time zone DEFAULT now() NOT NULL,
    failed_attempts integer DEFAULT 0 NOT NULL,
    last_failed_at timestamp with time zone,
    locked_until timestamp with time zone,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    version integer DEFAULT 1 NOT NULL,
    CONSTRAINT ck_user_credentials_failed_attempts CHECK ((failed_attempts >= 0)),
    CONSTRAINT ck_user_credentials_hash CHECK ((btrim(password_hash) <> ''::text))
);

ALTER TABLE ONLY platform.user_credentials FORCE ROW LEVEL SECURITY;

CREATE TABLE platform.users (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    email text NOT NULL,
    full_name text NOT NULL,
    status text DEFAULT 'ACTIVE'::text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    created_by uuid,
    updated_by uuid,
    deleted_at timestamp with time zone,
    version integer DEFAULT 1 NOT NULL,
    account_type text DEFAULT 'TENANT'::text NOT NULL,
    CONSTRAINT ck_users_account_type CHECK ((account_type = ANY (ARRAY['TENANT'::text, 'PLATFORM'::text]))),
    CONSTRAINT ck_users_email CHECK (((email = lower(btrim(email))) AND (email ~ '^[^@\s]+@[^@\s]+$'::text))),
    CONSTRAINT ck_users_full_name CHECK ((btrim(full_name) <> ''::text)),
    CONSTRAINT ck_users_status CHECK ((status = ANY (ARRAY['INVITED'::text, 'ACTIVE'::text, 'SUSPENDED'::text, 'DEACTIVATED'::text])))
);

ALTER TABLE ONLY platform.users FORCE ROW LEVEL SECURITY;

ALTER TABLE ONLY platform.audit_events
    ADD CONSTRAINT audit_events_pkey PRIMARY KEY (id);

ALTER TABLE ONLY platform.auth_sessions
    ADD CONSTRAINT auth_sessions_pkey PRIMARY KEY (id);

ALTER TABLE ONLY platform.customer_profiles
    ADD CONSTRAINT customer_profiles_pkey PRIMARY KEY (organization_id);

ALTER TABLE ONLY platform.email_settings
    ADD CONSTRAINT email_settings_pkey PRIMARY KEY (id);

ALTER TABLE ONLY platform.invitations
    ADD CONSTRAINT invitations_pkey PRIMARY KEY (id);

ALTER TABLE ONLY platform.permissions
    ADD CONSTRAINT permissions_pkey PRIMARY KEY (id);

ALTER TABLE ONLY platform.refresh_tokens
    ADD CONSTRAINT refresh_tokens_pkey PRIMARY KEY (id);

ALTER TABLE ONLY platform.role_assignments
    ADD CONSTRAINT role_assignments_pkey PRIMARY KEY (id);

ALTER TABLE ONLY platform.role_permissions
    ADD CONSTRAINT role_permissions_pkey PRIMARY KEY (role_id, permission_id);

ALTER TABLE ONLY platform.roles
    ADD CONSTRAINT roles_pkey PRIMARY KEY (id);

ALTER TABLE ONLY platform.auth_sessions
    ADD CONSTRAINT uq_auth_sessions_id_user UNIQUE (id, user_id);

ALTER TABLE ONLY platform.invitations
    ADD CONSTRAINT uq_invitations_token_hash UNIQUE (token_hash);

ALTER TABLE ONLY platform.permissions
    ADD CONSTRAINT uq_permissions_code UNIQUE (code);

ALTER TABLE ONLY platform.refresh_tokens
    ADD CONSTRAINT uq_refresh_tokens_hash UNIQUE (token_hash);

ALTER TABLE ONLY platform.roles
    ADD CONSTRAINT uq_roles_id_organization UNIQUE (id, organization_id);

ALTER TABLE ONLY platform.roles
    ADD CONSTRAINT uq_roles_id_scope UNIQUE (id, scope);

ALTER TABLE ONLY platform.roles
    ADD CONSTRAINT uq_roles_id_workspace UNIQUE (id, workspace_id);

ALTER TABLE ONLY platform.users
    ADD CONSTRAINT uq_users_id_account_type UNIQUE (id, account_type);

ALTER TABLE ONLY platform.user_credentials
    ADD CONSTRAINT user_credentials_pkey PRIMARY KEY (user_id);

ALTER TABLE ONLY platform.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);

CREATE INDEX ix_audit_events_actor_user_id ON platform.audit_events USING btree (actor_user_id);

CREATE INDEX ix_audit_events_organization_occurred ON platform.audit_events USING btree (organization_id, occurred_at);

CREATE INDEX ix_audit_events_workspace_occurred ON platform.audit_events USING btree (workspace_id, occurred_at);

CREATE INDEX ix_auth_sessions_user_id ON platform.auth_sessions USING btree (user_id);

CREATE INDEX ix_invitations_email ON platform.invitations USING btree (email);

CREATE INDEX ix_invitations_organization_id ON platform.invitations USING btree (organization_id);

CREATE INDEX ix_invitations_workspace_id ON platform.invitations USING btree (workspace_id);

CREATE INDEX ix_refresh_tokens_session_id ON platform.refresh_tokens USING btree (session_id);

CREATE INDEX ix_refresh_tokens_user_id ON platform.refresh_tokens USING btree (user_id);

CREATE INDEX ix_role_assignments_organization_id ON platform.role_assignments USING btree (organization_id);

CREATE INDEX ix_role_assignments_role_id ON platform.role_assignments USING btree (role_id);

CREATE INDEX ix_role_assignments_user_id ON platform.role_assignments USING btree (user_id);

CREATE INDEX ix_role_assignments_workspace_id ON platform.role_assignments USING btree (workspace_id);

CREATE INDEX ix_role_permissions_permission_id ON platform.role_permissions USING btree (permission_id);

CREATE INDEX ix_roles_organization_id ON platform.roles USING btree (organization_id);

CREATE INDEX ix_roles_workspace_id ON platform.roles USING btree (workspace_id);

CREATE UNIQUE INDEX uq_invitations_pending ON platform.invitations USING btree (scope, COALESCE(organization_id, '00000000-0000-0000-0000-000000000000'::uuid), COALESCE(workspace_id, '00000000-0000-0000-0000-000000000000'::uuid), email) WHERE (status = 'PENDING'::text);

CREATE UNIQUE INDEX uq_role_assignments_active ON platform.role_assignments USING btree (user_id, role_id) WHERE (deleted_at IS NULL);

CREATE UNIQUE INDEX uq_roles_organization_code_active ON platform.roles USING btree (organization_id, code) WHERE ((scope = 'organization'::text) AND (deleted_at IS NULL));

CREATE UNIQUE INDEX uq_roles_platform_code_active ON platform.roles USING btree (code) WHERE ((scope = 'platform'::text) AND (deleted_at IS NULL));

CREATE UNIQUE INDEX uq_roles_workspace_code_active ON platform.roles USING btree (workspace_id, code) WHERE ((scope = 'workspace'::text) AND (deleted_at IS NULL));

CREATE UNIQUE INDEX uq_users_email_active ON platform.users USING btree (email) WHERE (deleted_at IS NULL);

CREATE TRIGGER trg_audit_events_no_truncate BEFORE TRUNCATE ON platform.audit_events FOR EACH STATEMENT EXECUTE FUNCTION platform.audit_events_reject_change();

ALTER TABLE platform.audit_events ENABLE ALWAYS TRIGGER trg_audit_events_no_truncate;

CREATE TRIGGER trg_audit_events_no_update_delete BEFORE DELETE OR UPDATE ON platform.audit_events FOR EACH ROW EXECUTE FUNCTION platform.audit_events_reject_change();

ALTER TABLE platform.audit_events ENABLE ALWAYS TRIGGER trg_audit_events_no_update_delete;

CREATE TRIGGER trg_auth_sessions_immutable BEFORE UPDATE ON platform.auth_sessions FOR EACH ROW EXECUTE FUNCTION platform.prevent_column_change('id', 'user_id', 'audience', 'created_at', 'expires_at');

CREATE TRIGGER trg_auth_sessions_no_unrevoke BEFORE UPDATE ON platform.auth_sessions FOR EACH ROW EXECUTE FUNCTION platform.auth_sessions_no_unrevoke();

CREATE TRIGGER trg_customer_profiles_immutable BEFORE UPDATE ON platform.customer_profiles FOR EACH ROW EXECUTE FUNCTION platform.prevent_column_change('organization_id');

CREATE TRIGGER trg_customer_profiles_touch BEFORE UPDATE ON platform.customer_profiles FOR EACH ROW EXECUTE FUNCTION platform.touch_row();

CREATE TRIGGER trg_email_settings_immutable BEFORE UPDATE ON platform.email_settings FOR EACH ROW EXECUTE FUNCTION platform.prevent_column_change('id', 'created_at', 'created_by');

CREATE TRIGGER trg_email_settings_touch BEFORE UPDATE ON platform.email_settings FOR EACH ROW EXECUTE FUNCTION platform.touch_row();

CREATE TRIGGER trg_invitations_guard BEFORE UPDATE ON platform.invitations FOR EACH ROW EXECUTE FUNCTION platform.invitations_guard();

CREATE TRIGGER trg_invitations_immutable BEFORE UPDATE ON platform.invitations FOR EACH ROW EXECUTE FUNCTION platform.prevent_column_change('id', 'scope', 'organization_id', 'workspace_id', 'email', 'role_id', 'invited_by', 'created_at');

CREATE TRIGGER trg_invitations_touch BEFORE UPDATE ON platform.invitations FOR EACH ROW EXECUTE FUNCTION platform.touch_row();

CREATE TRIGGER trg_refresh_tokens_immutable BEFORE UPDATE ON platform.refresh_tokens FOR EACH ROW EXECUTE FUNCTION platform.prevent_column_change('id', 'session_id', 'user_id', 'token_hash', 'issued_at', 'expires_at');

CREATE TRIGGER trg_role_assignments_immutable BEFORE UPDATE ON platform.role_assignments FOR EACH ROW EXECUTE FUNCTION platform.prevent_column_change('id', 'user_id', 'user_account_type', 'role_id', 'scope', 'organization_id', 'workspace_id');

CREATE TRIGGER trg_role_assignments_touch BEFORE UPDATE ON platform.role_assignments FOR EACH ROW EXECUTE FUNCTION platform.touch_row();

CREATE TRIGGER trg_role_permissions_immutable BEFORE UPDATE ON platform.role_permissions FOR EACH ROW EXECUTE FUNCTION platform.prevent_column_change('role_id', 'permission_id');

CREATE TRIGGER trg_role_permissions_protect_system BEFORE INSERT OR DELETE OR UPDATE ON platform.role_permissions FOR EACH ROW EXECUTE FUNCTION platform.protect_system_role_permissions();

CREATE TRIGGER trg_roles_immutable BEFORE UPDATE ON platform.roles FOR EACH ROW EXECUTE FUNCTION platform.prevent_column_change('id', 'scope', 'organization_id', 'workspace_id');

CREATE TRIGGER trg_roles_protect_system BEFORE INSERT OR DELETE OR UPDATE ON platform.roles FOR EACH ROW EXECUTE FUNCTION platform.protect_system_roles();

CREATE TRIGGER trg_roles_touch BEFORE UPDATE ON platform.roles FOR EACH ROW EXECUTE FUNCTION platform.touch_row();

CREATE TRIGGER trg_user_credentials_immutable BEFORE UPDATE ON platform.user_credentials FOR EACH ROW EXECUTE FUNCTION platform.prevent_column_change('user_id');

CREATE TRIGGER trg_user_credentials_touch BEFORE UPDATE ON platform.user_credentials FOR EACH ROW EXECUTE FUNCTION platform.touch_row();

CREATE TRIGGER trg_users_immutable BEFORE UPDATE ON platform.users FOR EACH ROW EXECUTE FUNCTION platform.prevent_column_change('id', 'account_type');

CREATE TRIGGER trg_users_touch BEFORE UPDATE ON platform.users FOR EACH ROW EXECUTE FUNCTION platform.touch_row();

ALTER TABLE ONLY platform.audit_events
    ADD CONSTRAINT audit_events_actor_user_id_fkey FOREIGN KEY (actor_user_id) REFERENCES platform.users(id);

ALTER TABLE ONLY platform.auth_sessions
    ADD CONSTRAINT auth_sessions_user_id_fkey FOREIGN KEY (user_id) REFERENCES platform.users(id);

ALTER TABLE ONLY platform.email_settings
    ADD CONSTRAINT email_settings_created_by_fkey FOREIGN KEY (created_by) REFERENCES platform.users(id);

ALTER TABLE ONLY platform.email_settings
    ADD CONSTRAINT email_settings_updated_by_fkey FOREIGN KEY (updated_by) REFERENCES platform.users(id);

ALTER TABLE ONLY platform.customer_profiles
    ADD CONSTRAINT fk_customer_profiles_account_manager FOREIGN KEY (account_manager_id, account_manager_account_type) REFERENCES platform.users(id, account_type);

ALTER TABLE ONLY platform.invitations
    ADD CONSTRAINT fk_invitations_role_organization FOREIGN KEY (role_id, organization_id) REFERENCES platform.roles(id, organization_id);

ALTER TABLE ONLY platform.invitations
    ADD CONSTRAINT fk_invitations_role_scope FOREIGN KEY (role_id, scope) REFERENCES platform.roles(id, scope);

ALTER TABLE ONLY platform.invitations
    ADD CONSTRAINT fk_invitations_role_workspace FOREIGN KEY (role_id, workspace_id) REFERENCES platform.roles(id, workspace_id);

ALTER TABLE ONLY platform.refresh_tokens
    ADD CONSTRAINT fk_refresh_tokens_session_user FOREIGN KEY (session_id, user_id) REFERENCES platform.auth_sessions(id, user_id);

ALTER TABLE ONLY platform.role_assignments
    ADD CONSTRAINT fk_role_assignments_role_organization FOREIGN KEY (role_id, organization_id) REFERENCES platform.roles(id, organization_id);

ALTER TABLE ONLY platform.role_assignments
    ADD CONSTRAINT fk_role_assignments_role_scope FOREIGN KEY (role_id, scope) REFERENCES platform.roles(id, scope);

ALTER TABLE ONLY platform.role_assignments
    ADD CONSTRAINT fk_role_assignments_role_workspace FOREIGN KEY (role_id, workspace_id) REFERENCES platform.roles(id, workspace_id);

ALTER TABLE ONLY platform.role_assignments
    ADD CONSTRAINT fk_role_assignments_user_type FOREIGN KEY (user_id, user_account_type) REFERENCES platform.users(id, account_type);

ALTER TABLE ONLY platform.invitations
    ADD CONSTRAINT invitations_accepted_by_fkey FOREIGN KEY (accepted_by) REFERENCES platform.users(id);

ALTER TABLE ONLY platform.invitations
    ADD CONSTRAINT invitations_invited_by_fkey FOREIGN KEY (invited_by) REFERENCES platform.users(id);

ALTER TABLE ONLY platform.invitations
    ADD CONSTRAINT invitations_updated_by_fkey FOREIGN KEY (updated_by) REFERENCES platform.users(id);

ALTER TABLE ONLY platform.refresh_tokens
    ADD CONSTRAINT refresh_tokens_replaced_by_fkey FOREIGN KEY (replaced_by) REFERENCES platform.refresh_tokens(id);

ALTER TABLE ONLY platform.role_assignments
    ADD CONSTRAINT role_assignments_created_by_fkey FOREIGN KEY (created_by) REFERENCES platform.users(id);

ALTER TABLE ONLY platform.role_assignments
    ADD CONSTRAINT role_assignments_updated_by_fkey FOREIGN KEY (updated_by) REFERENCES platform.users(id);

ALTER TABLE ONLY platform.role_permissions
    ADD CONSTRAINT role_permissions_created_by_fkey FOREIGN KEY (created_by) REFERENCES platform.users(id);

ALTER TABLE ONLY platform.role_permissions
    ADD CONSTRAINT role_permissions_permission_id_fkey FOREIGN KEY (permission_id) REFERENCES platform.permissions(id);

ALTER TABLE ONLY platform.role_permissions
    ADD CONSTRAINT role_permissions_role_id_fkey FOREIGN KEY (role_id) REFERENCES platform.roles(id);

ALTER TABLE ONLY platform.roles
    ADD CONSTRAINT roles_created_by_fkey FOREIGN KEY (created_by) REFERENCES platform.users(id);

ALTER TABLE ONLY platform.roles
    ADD CONSTRAINT roles_updated_by_fkey FOREIGN KEY (updated_by) REFERENCES platform.users(id);

ALTER TABLE ONLY platform.user_credentials
    ADD CONSTRAINT user_credentials_user_id_fkey FOREIGN KEY (user_id) REFERENCES platform.users(id);

ALTER TABLE ONLY platform.users
    ADD CONSTRAINT users_created_by_fkey FOREIGN KEY (created_by) REFERENCES platform.users(id);

ALTER TABLE ONLY platform.users
    ADD CONSTRAINT users_updated_by_fkey FOREIGN KEY (updated_by) REFERENCES platform.users(id);

CREATE POLICY as_app_self_revoke ON platform.auth_sessions FOR UPDATE TO agnohire_app USING (((user_id = platform.app_user_id()) AND (revoked_at IS NULL))) WITH CHECK (((user_id = platform.app_user_id()) AND (revoked_reason = 'user_revoked'::text)));

CREATE POLICY as_app_self_select ON platform.auth_sessions FOR SELECT TO agnohire_app USING ((user_id = platform.app_user_id()));

CREATE POLICY as_auth_insert ON platform.auth_sessions FOR INSERT TO agnohire_auth WITH CHECK ((user_id = platform.auth_user_id()));

CREATE POLICY as_auth_select ON platform.auth_sessions FOR SELECT TO agnohire_auth USING (((user_id = platform.auth_user_id()) OR (id IN ( SELECT refresh_tokens.session_id
   FROM platform.refresh_tokens
  WHERE (refresh_tokens.token_hash = platform.auth_refresh_hash())))));

CREATE POLICY as_auth_update ON platform.auth_sessions FOR UPDATE TO agnohire_auth USING (((user_id = platform.auth_user_id()) OR (id IN ( SELECT refresh_tokens.session_id
   FROM platform.refresh_tokens
  WHERE (refresh_tokens.token_hash = platform.auth_refresh_hash()))))) WITH CHECK (((user_id = platform.auth_user_id()) OR (id IN ( SELECT refresh_tokens.session_id
   FROM platform.refresh_tokens
  WHERE (refresh_tokens.token_hash = platform.auth_refresh_hash())))));

CREATE POLICY as_platform_revoke ON platform.auth_sessions FOR UPDATE TO agnohire_platform USING (((audience = 'platform'::text) AND (EXISTS ( SELECT 1
   FROM platform.users u
  WHERE ((u.id = auth_sessions.user_id) AND (u.account_type = 'PLATFORM'::text)))) AND (revoked_at IS NULL))) WITH CHECK (((audience = 'platform'::text) AND (EXISTS ( SELECT 1
   FROM platform.users u
  WHERE ((u.id = auth_sessions.user_id) AND (u.account_type = 'PLATFORM'::text)))) AND (revoked_reason = 'admin_revoked'::text)));

CREATE POLICY as_platform_select ON platform.auth_sessions FOR SELECT TO agnohire_platform USING (((audience = 'platform'::text) AND (EXISTS ( SELECT 1
   FROM platform.users u
  WHERE ((u.id = auth_sessions.user_id) AND (u.account_type = 'PLATFORM'::text))))));

CREATE POLICY audit_app_insert ON platform.audit_events FOR INSERT TO agnohire_app WITH CHECK (((organization_id = platform.app_organization_id()) AND (NOT (workspace_id IS DISTINCT FROM platform.app_workspace_id()))));

CREATE POLICY audit_app_select ON platform.audit_events FOR SELECT TO agnohire_app USING (((organization_id = platform.app_organization_id()) AND (NOT (workspace_id IS DISTINCT FROM platform.app_workspace_id()))));

CREATE POLICY audit_auth_insert ON platform.audit_events FOR INSERT TO agnohire_auth WITH CHECK ((action = ANY (ARRAY['auth.login_succeeded'::text, 'auth.login_failed'::text, 'auth.logout'::text, 'auth.refresh'::text, 'auth.refresh_reuse_detected'::text, 'auth.session_revoked'::text, 'auth.account_locked'::text, 'auth.access_denied'::text, 'invitation.accepted'::text, 'invitation.accept_failed'::text])));

ALTER TABLE platform.audit_events ENABLE ROW LEVEL SECURITY;

CREATE POLICY audit_platform_insert ON platform.audit_events FOR INSERT TO agnohire_platform WITH CHECK (true);

CREATE POLICY audit_platform_select ON platform.audit_events FOR SELECT TO agnohire_platform USING (true);

ALTER TABLE platform.auth_sessions ENABLE ROW LEVEL SECURITY;

ALTER TABLE platform.customer_profiles ENABLE ROW LEVEL SECURITY;

CREATE POLICY customer_profiles_platform_all ON platform.customer_profiles TO agnohire_platform USING (true) WITH CHECK (true);

ALTER TABLE platform.email_settings ENABLE ROW LEVEL SECURITY;

CREATE POLICY email_settings_platform_all ON platform.email_settings TO agnohire_platform USING (true) WITH CHECK (true);

CREATE POLICY inv_app_workspace ON platform.invitations TO agnohire_app USING (((scope = 'workspace'::text) AND (workspace_id = platform.app_workspace_id()) AND (organization_id = platform.app_organization_id()))) WITH CHECK (((scope = 'workspace'::text) AND (workspace_id = platform.app_workspace_id()) AND (organization_id = platform.app_organization_id()) AND (status = ANY (ARRAY['PENDING'::text, 'REVOKED'::text]))));

CREATE POLICY inv_auth_select ON platform.invitations FOR SELECT TO agnohire_auth USING (((token_hash = platform.auth_invitation_token_hash()) OR (id = platform.auth_invitation_id())));

CREATE POLICY inv_auth_update ON platform.invitations FOR UPDATE TO agnohire_auth USING (((id = platform.auth_invitation_id()) AND (status = 'PENDING'::text) AND (expires_at > now()))) WITH CHECK (((id = platform.auth_invitation_id()) AND (status = 'ACCEPTED'::text)));

CREATE POLICY inv_platform_all ON platform.invitations TO agnohire_platform USING (true) WITH CHECK ((status = ANY (ARRAY['PENDING'::text, 'REVOKED'::text])));

ALTER TABLE platform.invitations ENABLE ROW LEVEL SECURITY;

CREATE POLICY ra_app_self_select ON platform.role_assignments FOR SELECT TO agnohire_app USING ((user_id = platform.app_user_id()));

CREATE POLICY ra_auth_insert ON platform.role_assignments FOR INSERT TO agnohire_auth WITH CHECK (((status = 'ACTIVE'::text) AND (user_id = platform.auth_user_id()) AND (expires_at IS NULL) AND (resource_ids = '{}'::jsonb) AND (EXISTS ( SELECT 1
   FROM platform.invitations i
  WHERE ((i.id = platform.auth_invitation_id()) AND (i.status = 'PENDING'::text) AND (i.expires_at > now()) AND (i.role_id = role_assignments.role_id) AND (i.scope = role_assignments.scope) AND (NOT (i.organization_id IS DISTINCT FROM role_assignments.organization_id)) AND (NOT (i.workspace_id IS DISTINCT FROM role_assignments.workspace_id)) AND (EXISTS ( SELECT 1
           FROM platform.users u
          WHERE ((u.id = role_assignments.user_id) AND (u.email = i.email) AND (u.deleted_at IS NULL)))))))));

CREATE POLICY ra_platform_all ON platform.role_assignments TO agnohire_platform USING (true) WITH CHECK (true);

ALTER TABLE platform.refresh_tokens ENABLE ROW LEVEL SECURITY;

ALTER TABLE platform.role_assignments ENABLE ROW LEVEL SECURITY;

ALTER TABLE platform.role_permissions ENABLE ROW LEVEL SECURITY;

ALTER TABLE platform.roles ENABLE ROW LEVEL SECURITY;

CREATE POLICY roles_app_insert ON platform.roles FOR INSERT TO agnohire_app WITH CHECK (((is_system = false) AND (organization_id = platform.app_organization_id()) AND (((scope = 'workspace'::text) AND (workspace_id = platform.app_workspace_id())) OR ((scope = 'organization'::text) AND (workspace_id IS NULL) AND (platform.app_workspace_id() IS NULL)))));

CREATE POLICY roles_app_select ON platform.roles FOR SELECT TO agnohire_app USING ((((scope = 'platform'::text) AND ((platform.app_organization_id() IS NOT NULL) OR (platform.app_user_id() IS NOT NULL)) AND (is_system OR (EXISTS ( SELECT 1
   FROM platform.role_assignments ra
  WHERE ((ra.role_id = roles.id) AND (ra.user_id = platform.app_user_id())))))) OR ((scope = 'organization'::text) AND (organization_id = platform.app_organization_id())) OR ((scope = 'workspace'::text) AND (workspace_id = platform.app_workspace_id()) AND (organization_id = platform.app_organization_id()))));

CREATE POLICY roles_app_update ON platform.roles FOR UPDATE TO agnohire_app USING (((is_system = false) AND (organization_id = platform.app_organization_id()) AND (((scope = 'workspace'::text) AND (workspace_id = platform.app_workspace_id())) OR ((scope = 'organization'::text) AND (workspace_id IS NULL) AND (platform.app_workspace_id() IS NULL))))) WITH CHECK (((is_system = false) AND (organization_id = platform.app_organization_id()) AND (((scope = 'workspace'::text) AND (workspace_id = platform.app_workspace_id())) OR ((scope = 'organization'::text) AND (workspace_id IS NULL) AND (platform.app_workspace_id() IS NULL)))));

CREATE POLICY roles_platform_all ON platform.roles TO agnohire_platform USING (true) WITH CHECK (true);

CREATE POLICY rp_app_delete ON platform.role_permissions FOR DELETE TO agnohire_app USING ((EXISTS ( SELECT 1
   FROM platform.roles r
  WHERE ((r.id = role_permissions.role_id) AND ((r.is_system = false) AND (r.organization_id = platform.app_organization_id()) AND (((r.scope = 'workspace'::text) AND (r.workspace_id = platform.app_workspace_id())) OR ((r.scope = 'organization'::text) AND (r.workspace_id IS NULL) AND (platform.app_workspace_id() IS NULL))))))));

CREATE POLICY rp_app_insert ON platform.role_permissions FOR INSERT TO agnohire_app WITH CHECK ((EXISTS ( SELECT 1
   FROM platform.roles r
  WHERE ((r.id = role_permissions.role_id) AND ((r.is_system = false) AND (r.organization_id = platform.app_organization_id()) AND (((r.scope = 'workspace'::text) AND (r.workspace_id = platform.app_workspace_id())) OR ((r.scope = 'organization'::text) AND (r.workspace_id IS NULL) AND (platform.app_workspace_id() IS NULL))))))));

CREATE POLICY rp_app_select ON platform.role_permissions FOR SELECT TO agnohire_app USING ((EXISTS ( SELECT 1
   FROM platform.roles r
  WHERE (r.id = role_permissions.role_id))));

CREATE POLICY rp_platform_all ON platform.role_permissions TO agnohire_platform USING (true) WITH CHECK (true);

CREATE POLICY rt_auth_insert ON platform.refresh_tokens FOR INSERT TO agnohire_auth WITH CHECK ((user_id = platform.auth_user_id()));

CREATE POLICY rt_auth_select ON platform.refresh_tokens FOR SELECT TO agnohire_auth USING (((token_hash = platform.auth_refresh_hash()) OR (user_id = platform.auth_user_id())));

CREATE POLICY rt_auth_update ON platform.refresh_tokens FOR UPDATE TO agnohire_auth USING (((token_hash = platform.auth_refresh_hash()) OR (user_id = platform.auth_user_id()))) WITH CHECK (((token_hash = platform.auth_refresh_hash()) OR (user_id = platform.auth_user_id())));

CREATE POLICY uc_auth_insert ON platform.user_credentials FOR INSERT TO agnohire_auth WITH CHECK (((user_id = platform.auth_user_id()) AND (EXISTS ( SELECT 1
   FROM platform.invitations i
  WHERE ((i.id = platform.auth_invitation_id()) AND (i.status = 'PENDING'::text) AND (i.expires_at > now()) AND (EXISTS ( SELECT 1
           FROM platform.users u
          WHERE ((u.id = user_credentials.user_id) AND (u.email = i.email) AND (u.deleted_at IS NULL)))))))));

CREATE POLICY uc_auth_select ON platform.user_credentials FOR SELECT TO agnohire_auth USING ((user_id = platform.auth_user_id()));

CREATE POLICY uc_auth_update ON platform.user_credentials FOR UPDATE TO agnohire_auth USING ((user_id = platform.auth_user_id())) WITH CHECK ((user_id = platform.auth_user_id()));

ALTER TABLE platform.user_credentials ENABLE ROW LEVEL SECURITY;

ALTER TABLE platform.users ENABLE ROW LEVEL SECURITY;

CREATE POLICY users_auth_insert ON platform.users FOR INSERT TO agnohire_auth WITH CHECK (((status = 'ACTIVE'::text) AND (id = platform.auth_user_id()) AND (EXISTS ( SELECT 1
   FROM platform.invitations i
  WHERE ((i.id = platform.auth_invitation_id()) AND (i.status = 'PENDING'::text) AND (i.expires_at > now()) AND (i.email = users.email) AND (users.account_type =
        CASE
            WHEN (i.scope = 'platform'::text) THEN 'PLATFORM'::text
            ELSE 'TENANT'::text
        END))))));

CREATE POLICY users_auth_select ON platform.users FOR SELECT TO agnohire_auth USING (((deleted_at IS NULL) AND ((email = platform.auth_email()) OR (id = platform.auth_user_id()))));

CREATE POLICY users_platform_insert ON platform.users FOR INSERT TO agnohire_platform WITH CHECK (true);

CREATE POLICY users_platform_select ON platform.users FOR SELECT TO agnohire_platform USING (true);

CREATE POLICY users_platform_update ON platform.users FOR UPDATE TO agnohire_platform USING (true) WITH CHECK (true);

REVOKE ALL ON FUNCTION platform.app_organization_id() FROM PUBLIC;

GRANT ALL ON FUNCTION platform.app_organization_id() TO agnohire_app;

GRANT ALL ON FUNCTION platform.app_organization_id() TO agnohire_platform;

REVOKE ALL ON FUNCTION platform.app_user_id() FROM PUBLIC;

GRANT ALL ON FUNCTION platform.app_user_id() TO agnohire_app;

GRANT ALL ON FUNCTION platform.app_user_id() TO agnohire_platform;

REVOKE ALL ON FUNCTION platform.app_workspace_id() FROM PUBLIC;

GRANT ALL ON FUNCTION platform.app_workspace_id() TO agnohire_app;

GRANT ALL ON FUNCTION platform.app_workspace_id() TO agnohire_platform;

REVOKE ALL ON FUNCTION platform.auth_email() FROM PUBLIC;

GRANT ALL ON FUNCTION platform.auth_email() TO agnohire_auth;

REVOKE ALL ON FUNCTION platform.auth_invitation_id() FROM PUBLIC;

GRANT ALL ON FUNCTION platform.auth_invitation_id() TO agnohire_auth;

REVOKE ALL ON FUNCTION platform.auth_invitation_token_hash() FROM PUBLIC;

GRANT ALL ON FUNCTION platform.auth_invitation_token_hash() TO agnohire_auth;

REVOKE ALL ON FUNCTION platform.auth_refresh_hash() FROM PUBLIC;

GRANT ALL ON FUNCTION platform.auth_refresh_hash() TO agnohire_auth;

REVOKE ALL ON FUNCTION platform.auth_user_id() FROM PUBLIC;

GRANT ALL ON FUNCTION platform.auth_user_id() TO agnohire_auth;

GRANT SELECT,INSERT ON TABLE platform.audit_events TO agnohire_app;

GRANT SELECT,INSERT ON TABLE platform.audit_events TO agnohire_platform;

GRANT INSERT ON TABLE platform.audit_events TO agnohire_auth;

GRANT SELECT ON TABLE platform.auth_sessions TO agnohire_app;

GRANT SELECT,INSERT,UPDATE ON TABLE platform.auth_sessions TO agnohire_auth;

GRANT SELECT(id) ON TABLE platform.auth_sessions TO agnohire_platform;

GRANT SELECT(user_id) ON TABLE platform.auth_sessions TO agnohire_platform;

GRANT SELECT(audience) ON TABLE platform.auth_sessions TO agnohire_platform;

GRANT SELECT(created_at) ON TABLE platform.auth_sessions TO agnohire_platform;

GRANT SELECT(last_used_at) ON TABLE platform.auth_sessions TO agnohire_platform;

GRANT SELECT(expires_at) ON TABLE platform.auth_sessions TO agnohire_platform;

GRANT UPDATE(revoked_at) ON TABLE platform.auth_sessions TO agnohire_app;

GRANT SELECT(revoked_at),UPDATE(revoked_at) ON TABLE platform.auth_sessions TO agnohire_platform;

GRANT UPDATE(revoked_reason) ON TABLE platform.auth_sessions TO agnohire_app;

GRANT SELECT(revoked_reason),UPDATE(revoked_reason) ON TABLE platform.auth_sessions TO agnohire_platform;

GRANT SELECT(user_agent) ON TABLE platform.auth_sessions TO agnohire_platform;

GRANT SELECT,INSERT,UPDATE ON TABLE platform.customer_profiles TO agnohire_platform;

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE platform.email_settings TO agnohire_platform;

GRANT SELECT ON TABLE platform.invitations TO agnohire_auth;

GRANT SELECT(id),INSERT(id) ON TABLE platform.invitations TO agnohire_app;

GRANT SELECT(id),INSERT(id) ON TABLE platform.invitations TO agnohire_platform;

GRANT SELECT(scope),INSERT(scope) ON TABLE platform.invitations TO agnohire_app;

GRANT SELECT(scope),INSERT(scope) ON TABLE platform.invitations TO agnohire_platform;

GRANT SELECT(organization_id),INSERT(organization_id) ON TABLE platform.invitations TO agnohire_app;

GRANT SELECT(organization_id),INSERT(organization_id) ON TABLE platform.invitations TO agnohire_platform;

GRANT SELECT(workspace_id),INSERT(workspace_id) ON TABLE platform.invitations TO agnohire_app;

GRANT SELECT(workspace_id),INSERT(workspace_id) ON TABLE platform.invitations TO agnohire_platform;

GRANT SELECT(email),INSERT(email) ON TABLE platform.invitations TO agnohire_app;

GRANT SELECT(email),INSERT(email) ON TABLE platform.invitations TO agnohire_platform;

GRANT SELECT(role_id),INSERT(role_id) ON TABLE platform.invitations TO agnohire_app;

GRANT SELECT(role_id),INSERT(role_id) ON TABLE platform.invitations TO agnohire_platform;

GRANT INSERT(token_hash),UPDATE(token_hash) ON TABLE platform.invitations TO agnohire_app;

GRANT INSERT(token_hash),UPDATE(token_hash) ON TABLE platform.invitations TO agnohire_platform;

GRANT SELECT(token_version),UPDATE(token_version) ON TABLE platform.invitations TO agnohire_app;

GRANT SELECT(token_version),UPDATE(token_version) ON TABLE platform.invitations TO agnohire_platform;

GRANT SELECT(status),UPDATE(status) ON TABLE platform.invitations TO agnohire_app;

GRANT SELECT(status),UPDATE(status) ON TABLE platform.invitations TO agnohire_platform;

GRANT UPDATE(status) ON TABLE platform.invitations TO agnohire_auth;

GRANT SELECT(expires_at),INSERT(expires_at),UPDATE(expires_at) ON TABLE platform.invitations TO agnohire_app;

GRANT SELECT(expires_at),INSERT(expires_at),UPDATE(expires_at) ON TABLE platform.invitations TO agnohire_platform;

GRANT SELECT(invited_by),INSERT(invited_by) ON TABLE platform.invitations TO agnohire_app;

GRANT SELECT(invited_by),INSERT(invited_by) ON TABLE platform.invitations TO agnohire_platform;

GRANT SELECT(accepted_by) ON TABLE platform.invitations TO agnohire_app;

GRANT SELECT(accepted_by) ON TABLE platform.invitations TO agnohire_platform;

GRANT UPDATE(accepted_by) ON TABLE platform.invitations TO agnohire_auth;

GRANT SELECT(accepted_at) ON TABLE platform.invitations TO agnohire_app;

GRANT SELECT(accepted_at) ON TABLE platform.invitations TO agnohire_platform;

GRANT UPDATE(accepted_at) ON TABLE platform.invitations TO agnohire_auth;

GRANT SELECT(revoked_at),UPDATE(revoked_at) ON TABLE platform.invitations TO agnohire_app;

GRANT SELECT(revoked_at),UPDATE(revoked_at) ON TABLE platform.invitations TO agnohire_platform;

GRANT SELECT(last_sent_at),INSERT(last_sent_at),UPDATE(last_sent_at) ON TABLE platform.invitations TO agnohire_app;

GRANT SELECT(last_sent_at),INSERT(last_sent_at),UPDATE(last_sent_at) ON TABLE platform.invitations TO agnohire_platform;

GRANT SELECT(resend_count),UPDATE(resend_count) ON TABLE platform.invitations TO agnohire_app;

GRANT SELECT(resend_count),UPDATE(resend_count) ON TABLE platform.invitations TO agnohire_platform;

GRANT SELECT(created_at) ON TABLE platform.invitations TO agnohire_app;

GRANT SELECT(created_at) ON TABLE platform.invitations TO agnohire_platform;

GRANT SELECT(updated_at) ON TABLE platform.invitations TO agnohire_app;

GRANT SELECT(updated_at) ON TABLE platform.invitations TO agnohire_platform;

GRANT SELECT(updated_by),UPDATE(updated_by) ON TABLE platform.invitations TO agnohire_app;

GRANT SELECT(updated_by),UPDATE(updated_by) ON TABLE platform.invitations TO agnohire_platform;

GRANT SELECT(version) ON TABLE platform.invitations TO agnohire_app;

GRANT SELECT(version) ON TABLE platform.invitations TO agnohire_platform;

GRANT SELECT ON TABLE platform.permissions TO agnohire_app;

GRANT SELECT,INSERT,UPDATE ON TABLE platform.permissions TO agnohire_platform;

GRANT SELECT,INSERT,UPDATE ON TABLE platform.refresh_tokens TO agnohire_auth;

GRANT SELECT,INSERT,UPDATE ON TABLE platform.role_assignments TO agnohire_app;

GRANT SELECT,INSERT,UPDATE ON TABLE platform.role_assignments TO agnohire_platform;

GRANT INSERT ON TABLE platform.role_assignments TO agnohire_auth;

GRANT SELECT,INSERT,DELETE ON TABLE platform.role_permissions TO agnohire_app;

GRANT SELECT,INSERT,DELETE ON TABLE platform.role_permissions TO agnohire_platform;

GRANT SELECT,INSERT,UPDATE ON TABLE platform.roles TO agnohire_app;

GRANT SELECT,INSERT,UPDATE ON TABLE platform.roles TO agnohire_platform;

GRANT SELECT,INSERT,UPDATE ON TABLE platform.user_credentials TO agnohire_auth;

GRANT SELECT ON TABLE platform.users TO agnohire_app;

GRANT SELECT(id) ON TABLE platform.users TO agnohire_platform;

GRANT SELECT(id),INSERT(id) ON TABLE platform.users TO agnohire_auth;

GRANT SELECT(email),INSERT(email) ON TABLE platform.users TO agnohire_platform;

GRANT SELECT(email),INSERT(email) ON TABLE platform.users TO agnohire_auth;

GRANT SELECT(full_name),INSERT(full_name),UPDATE(full_name) ON TABLE platform.users TO agnohire_platform;

GRANT SELECT(full_name),INSERT(full_name) ON TABLE platform.users TO agnohire_auth;

GRANT SELECT(status),INSERT(status),UPDATE(status) ON TABLE platform.users TO agnohire_platform;

GRANT SELECT(status),INSERT(status) ON TABLE platform.users TO agnohire_auth;

GRANT SELECT(created_at) ON TABLE platform.users TO agnohire_platform;

GRANT SELECT(updated_at) ON TABLE platform.users TO agnohire_platform;

GRANT SELECT(created_by),INSERT(created_by) ON TABLE platform.users TO agnohire_platform;

GRANT SELECT(updated_by),INSERT(updated_by),UPDATE(updated_by) ON TABLE platform.users TO agnohire_platform;

GRANT SELECT(deleted_at),UPDATE(deleted_at) ON TABLE platform.users TO agnohire_platform;

GRANT SELECT(deleted_at) ON TABLE platform.users TO agnohire_auth;

GRANT SELECT(version) ON TABLE platform.users TO agnohire_platform;

GRANT SELECT(account_type) ON TABLE platform.users TO agnohire_platform;

GRANT SELECT(account_type),INSERT(account_type) ON TABLE platform.users TO agnohire_auth;
