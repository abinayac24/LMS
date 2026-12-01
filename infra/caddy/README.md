# HTTPS gateway (Caddy)

| | Development | Production |
|---|---|---|
| Compose | `docker-compose.yml` | `docker-compose.prod.yml` |
| Caddyfile | `Caddyfile` | `Caddyfile.prod` |
| Certificates | local CA (`dev-certs.sh`) | Let's Encrypt / ZeroSSL (automatic) |
| Frontend | Vite dev server (`frontend` service) | static build (`frontend/Dockerfile.prod`) |
| HSTS / CSP | none (temporary hosts) | HSTS 1 year (no includeSubDomains/preload), strict CSP |

## Development

```
docker compose up -d        # first run issues the certificate and exports infra/caddy/root.crt
```

Open `https://localhost`, `https://127.0.0.1`, `https://192.168.24.119` or `https://172.22.32.1`
(http:// redirects to https://).

- The `caddy-certs` service (`dev-certs.sh`) signs ONE certificate listing every name and IP as a SAN,
  with Caddy's local CA root. One certificate is needed because a browser opening an IP address
  sends no SNI. It is valid 365 days and is reissued automatically when the host list changes or it
  has < 30 days left (it runs on every `docker compose up`).
- The CA private key stays inside the `caddy_data` volume. Only the public `root.crt` is exported.
  Keep the volume (`docker compose down` is fine, `down -v` makes a new CA that clients must trust again).
- LAN address changed (DHCP)? Set `LOCAL_TLS_HOSTS` in `.env` (default
  `localhost,127.0.0.1,::1,172.22.32.1,192.168.24.119,caddy`) and run `docker compose up -d`.
  Clients keep trusting the same root; no new install.
- Docker pins the compose network to `172.30.250.0/24` and gives Caddy the fixed address
  `172.30.250.2`. The backend (`uvicorn --proxy-headers --forwarded-allow-ips`) believes
  `X-Forwarded-For/-Proto` ONLY from that address. Change `LMS_SUBNET`, `CADDY_IP` and
  `LMS_DYNAMIC_RANGE` together if the subnet collides with another network.
- Behind Docker Desktop the backend sees Docker's NAT address as the client IP (a Docker Desktop
  property); on a Linux host it is the real address.

### Trust the root CA on Windows (PowerShell)

```powershell
# current user (a confirmation dialog appears)
Import-Certificate -FilePath .\infra\caddy\root.crt -CertStoreLocation Cert:\CurrentUser\Root
# or machine-wide, from an elevated PowerShell
Import-Certificate -FilePath .\infra\caddy\root.crt -CertStoreLocation Cert:\LocalMachine\Root
```

Restart the browser. Firefox uses its own store unless `security.enterprise_roots.enabled` is true
(or import the file under Settings > Privacy & Security > Certificates > Authorities).
Remove later: `Get-ChildItem Cert:\CurrentUser\Root | ? Subject -like "*Caddy Local Authority*" | Remove-Item`.

### Trust it on other LAN devices

Copy `infra/caddy/root.crt` to the device (it is public), then install it as a trusted CA:

- **Windows**: as above.
- **macOS**: double-click, add to *System* keychain, then Get Info > Trust > "Always Trust".
- **Linux**: `sudo cp root.crt /usr/local/share/ca-certificates/agnohire-local.crt && sudo update-ca-certificates`.
- **iOS**: AirDrop/open the file, install the profile, then Settings > General > About > Certificate
  Trust Settings > enable full trust.
- **Android**: Settings > Security > Encryption & credentials > Install a certificate > CA certificate
  (apps and Chrome honour user CAs on recent versions).

The PC must allow inbound 80/443 from the LAN (Windows Firewall: allow Docker Desktop / ports 80 and 443).

## Production (`lms.agnocon.com`)

```
cp .env.production.example .env.production      # fill in every secret; never commit it
docker compose -f docker-compose.prod.yml --env-file .env.production up -d --build
```

External requirements (not done by this repository):

1. DNS: `A` (and `AAAA` if IPv6) record `lms.agnocon.com` -> the server's public IP, propagated
   before the first start (a failing challenge is rate limited by the CA).
2. Firewall/security group: inbound `80/tcp` (ACME challenge + redirect), `443/tcp` and `443/udp`
   (HTTP/3). Nothing else: PostgreSQL, Redis and the backend are not published.
3. `ACME_EMAIL` set to a monitored mailbox. Keep the `caddy_data` volume (certificates, account key).
4. Production secrets (`JWT_*`, DB passwords) and `COOKIE_SECURE=true` (enforced at startup).
   Seed the tenant host: the tenant for `lms.agnocon.com` must exist in `tenant_domains`
   (or use `<slug>.agnocon.com`, which would need a wildcard certificate / DNS challenge).
5. HSTS preload / includeSubDomains are deliberately off. Enable them only after every subdomain
   serves HTTPS, by editing `Caddyfile.prod` (preload also needs submission to hstspreload.org).

## Student Portal (separate origin)

The student UI is the same code base built as a student-only app (`VITE_PORTAL=student`: no admin or
platform routes in the bundle). It talks to the same backend.

| | Admin Portal | Student Portal |
|---|---|---|
| Vite dev server | `frontend` service, `:5173` | `student-portal` service, `:5174` |
| HTTPS (Caddy) | `https://localhost` (`:443`) | `https://localhost:8443` |
| Refresh cookie | `lms_refresh` | `lms_refresh_student` |
| Request header | `X-Portal: admin` | `X-Portal: student` |
| Email link setting | `LOGIN_URL_TEMPLATE` | `STUDENT_LOGIN_URL_TEMPLATE` |

- Browsers share cookies across ports of one host, hence the separate cookie name; both portals can
  be signed in at the same time in one browser.
- The API refuses the wrong kind of account at sign-in and refresh (`WRONG_PORTAL`): student
  accounts only on the Student Portal, staff/admin accounts only on the Admin Portal. Requests
  without the header (scripts) are not portal-restricted.
- Running Vite on the host instead of in Docker: `VITE_PORTAL=student pnpm dev --port 5174` and set
  `STUDENT_UPSTREAM=host.docker.internal:5174` for Caddy.
- The certificate does not depend on the port, so the existing local root CA covers `:8443`.

### Production (not implemented here; configuration to prepare)

Use host names, not ports. Example: Admin `https://lms.agnocon.com`, Student
`https://student.lms.agnocon.com`.

1. **DNS**: A/AAAA record for `student.lms.agnocon.com` (or a wildcard `*.student.lms.agnocon.com`
   when each institution gets its own student host).
2. **Build**: a second static image built with `VITE_PORTAL=student` (copy of `frontend/Dockerfile.prod`
   with the build argument) and a second compose service, e.g. `frontend-student`.
3. **Caddy (`Caddyfile.prod`)**: a second site block `student.lms.agnocon.com { ... }` that copies the
   existing one: same `handle /api/* { reverse_proxy backend:8000 }`, SPA served from
   `frontend-student:80`, same headers/CSP. Certificates are issued automatically.
4. **Backend environment**: `STUDENT_LOGIN_URL_TEMPLATE=https://student.lms.agnocon.com/login`
   (`{slug}` is replaced when hosts are per institution), `CORS_ORIGINS` gains
   `https://student.lms.agnocon.com`. Keep `COOKIE_DOMAIN` empty (host-only cookies) and
   `COOKIE_SECURE=true`; the student cookie name already differs.
5. **Tenant resolution**: the host decides the institution. `student.lms.agnocon.com` would be read as
   the slug `student` by the `{slug}.BASE_DOMAIN` rule, so register each institution's student host in
   `tenant_domains` (exact-host match, already supported and checked first), or add a
   `{slug}.student.<BASE_DOMAIN>` rule to `modules/tenants/resolver.py` for wildcard hosts.
6. **Email**: SMTP is unchanged; the email worker (`dispatch_invitations`) builds the link from
   `STUDENT_LOGIN_URL_TEMPLATE`, so nothing production-specific is hard-coded.
