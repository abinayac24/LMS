## Learning objectives

By the end of this lesson you will be able to:

- install PostgreSQL 16 from the official sources on Windows, macOS or Linux,
- connect with the `psql` command-line client and use its most important meta-commands,
- connect with pgAdmin, the graphical administration tool,
- check which server version you are running.

## What gets installed

A PostgreSQL installation has two parts:

| Part | What it is |
|---|---|
| **Server** (`postgres`) | a background service that owns the data directory and listens on port **5432** |
| **Clients** | programs that connect to the server: `psql` (terminal), pgAdmin (graphical), your applications |

The installer also creates a database superuser called **`postgres`**. You choose its password during
installation; write it down.

Always download from the official pages linked below this lesson. Third-party "SQL tool bundles" are
unnecessary and can be unsafe.

## Windows

1. Open the PostgreSQL download page for Windows and follow the link to the installer for **version 16**
   (packaged by EDB for the PostgreSQL project).
2. Run the installer. Keep the default components: *PostgreSQL Server*, *pgAdmin 4*, *Command Line Tools*.
   *Stack Builder* is optional.
3. Keep the default data directory and port **5432**, set the password for the `postgres` user and choose
   your locale (the default is fine).
4. After installation, open **SQL Shell (psql)** from the Start menu, press Enter to accept the defaults
   for server, database, port and user, and type the password.
5. Optional: add `C:\Program Files\PostgreSQL\16\bin` to your `PATH` so that `psql` works in any
   terminal (PowerShell or Command Prompt).

## macOS

Two official options are listed on the PostgreSQL macOS download page:

- **Interactive installer** (EDB): the same steps as on Windows; it installs the server, pgAdmin and
  command-line tools.
- **Postgres.app**: a single application you drag into *Applications*. Start it, click *Initialize*, and
  add its `bin` folder to your `PATH` as its documentation describes.

Developers who use Homebrew often run `brew install postgresql@16`; that works too, but the two options
above are the ones the PostgreSQL project links to directly.

## Linux

Most distributions ship PostgreSQL, but the version may be old. The PostgreSQL download page for Linux
explains how to add the official **PGDG** repository for your distribution and install version 16. On
Debian/Ubuntu the result is typically:

```text
sudo apt install postgresql-16
sudo -u postgres psql
```

On Linux the server runs as the operating-system user `postgres`; `sudo -u postgres psql` connects as the
database user of the same name without a password (so-called *peer* authentication).

## Optional: Docker

If you already use Docker, the official image gives you a disposable server in one command:

```text
docker run --name pg16 -e POSTGRES_PASSWORD=secret -p 5432:5432 -d postgres:16
docker exec -it pg16 psql -U postgres
```

This is exactly how the course's examples were tested.

## Connecting with psql

```text
psql -h localhost -p 5432 -U postgres -d postgres
```

| Option | Meaning |
|---|---|
| `-h` | host name of the server (`localhost` for your machine) |
| `-p` | port, 5432 by default |
| `-U` | database user name |
| `-d` | database to connect to |
| `-f file.sql` | run the statements in a file and exit |
| `-X` | do not read your personal `~/.psqlrc` start-up file |

At the prompt (`postgres=#`) you type SQL ending in `;`, or **meta-commands**, which start with a backslash
and are handled by psql itself, not the server:

| Meta-command | Purpose |
|---|---|
| `\l` | list databases |
| `\c dbname` | connect to another database |
| `\dt` | list tables |
| `\d name` | describe a table (columns, types, indexes, constraints) |
| `\dn`, `\df`, `\dv` | list schemas, functions, views |
| `\i file.sql` | run a file |
| `\x` | toggle expanded (vertical) display |
| `\timing` | show how long each statement takes |
| `\?` and `\h SELECT` | help for meta-commands and for SQL statements |
| `\q` | quit |

## Connecting with pgAdmin

pgAdmin 4 is a browser-based administration tool installed with the Windows and macOS installers (or
downloadable separately from the pgAdmin project).

1. Start pgAdmin and set a master password when asked (it protects saved connection passwords).
2. Right-click *Servers* > *Register* > *Server*. Name: `Local PG16`. On the *Connection* tab: host
   `localhost`, port `5432`, user `postgres`, your password.
3. Expand the server > *Databases* > `postgres`. Open *Tools* > *Query Tool*, type a query and press F5.

pgAdmin is convenient for browsing objects and viewing data. This course uses `psql` for examples because
its output is plain text that you can compare exactly.

## Checking your version

The query below returns the major version number of the server as an integer. On a correct installation it
prints 16.

#### Example: Check the server major version

```sql
-- server_version_num is e.g. 160004 for 16.4; dividing by 10000 keeps the major version.
SELECT current_setting('server_version_num')::integer / 10000 AS major_version;

-- The database encoding should be UTF8 so any language's text can be stored.
SELECT pg_encoding_to_char(encoding) AS encoding
FROM pg_database
WHERE datname = current_database();
```

Expected output:

```text
 major_version 
---------------
            16
(1 row)

 encoding 
----------
 UTF8
(1 row)
```

- `current_setting('server_version_num')` returns a setting as text; `::integer` converts (casts) it.
- Integer division `/ 10000` drops the minor version, so the result does not depend on the patch level.
- `pg_database` is a **system catalogue** table describing every database; `current_database()` is the one
  you are connected to.
- `pg_encoding_to_char` turns the internal encoding number into its name. `UTF8` is the default for new
  installations and the right choice.
- `SELECT version();` shows the full version string, including the operating system; it differs from machine
  to machine, which is why the example uses the numeric setting.

## Common mistakes

- **Forgetting the `postgres` password.** On Windows/macOS you set it in the installer; keep it in a password
  manager.
- **"psql: command not found"**: the `bin` folder is not on your `PATH`. Use the *SQL Shell (psql)* shortcut
  or add the folder to `PATH`.
- **Port 5432 already in use**: another PostgreSQL (or Docker container) is running. Stop it or choose port
  5433 and pass `-p 5433`.
- **Typing a meta-command with a semicolon** (`\dt;`) usually works, but SQL without a semicolon does not
  run: psql waits for more input (the prompt changes to `postgres-#`). Type `;` and press Enter.

## Key points

- Install from the official PostgreSQL download pages; the server listens on port 5432.
- `psql` runs SQL and backslash meta-commands; pgAdmin offers a graphical interface.
- `\d table`, `\dt`, `\l`, `\c` and `\q` are the meta-commands you will use most.
