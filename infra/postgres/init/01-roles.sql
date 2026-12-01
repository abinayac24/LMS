-- Runs once on first container start (docker-entrypoint-initdb.d).
-- Passwords here are DEVELOPMENT defaults; override via secrets in real environments.

-- Schema owner: runs Alembic migrations. Owner of tables is NOT exempt from RLS
-- because migrations use FORCE ROW LEVEL SECURITY.
CREATE ROLE lms_owner LOGIN PASSWORD 'lms_owner_dev_password';

-- Runtime role: DML only, never BYPASSRLS, never owner.
CREATE ROLE lms_app LOGIN PASSWORD 'lms_app_dev_password'
  NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;

GRANT CONNECT ON DATABASE lms TO lms_owner, lms_app;
-- CREATE lets lms_owner install trusted extensions (citext) during migrations.
GRANT CREATE ON DATABASE lms TO lms_owner;
GRANT ALL ON SCHEMA public TO lms_owner;
GRANT USAGE ON SCHEMA public TO lms_app;

-- Separate database for the automated test-suite (destroyed/recreated by the tests).
CREATE DATABASE lms_test OWNER lms_owner;
GRANT CONNECT ON DATABASE lms_test TO lms_app;

-- Tables/sequences created later by lms_owner automatically grant DML to lms_app.
-- (Migrations also grant explicitly, so they are self-sufficient in any database.)
ALTER DEFAULT PRIVILEGES FOR ROLE lms_owner IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO lms_app;
ALTER DEFAULT PRIVILEGES FOR ROLE lms_owner IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO lms_app;
ALTER DEFAULT PRIVILEGES FOR ROLE lms_owner IN SCHEMA public
  GRANT EXECUTE ON FUNCTIONS TO lms_app;
