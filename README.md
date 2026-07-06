# Caddy User Manager

A simple utility for managing users and generating a `Caddyfile` for Evidence dashboards.

## Requirements

The scripts use `uv` with inline dependencies.

No manual dependency installation is required.

---

## 1. Create users

Initial `users.yaml`:

```yaml
users:
  - username: alejandro
  - username: ana
  - username: director
```

Run:

```bash
uv run generate_users.py users.yaml
```

Result:

```yaml
users:
  - username: alejandro
    pin: "483920"
    hash: $2a$14$...

  - username: ana
    pin: "104882"
    hash: $2a$14$...

  - username: director
    pin: "774201"
    hash: $2a$14$...
```

### Modes

#### Development (default)

Generate password hashes using Python `bcrypt`.

```bash
uv run generate_users.py users.yaml
```

or

```bash
uv run generate_users.py users.yaml --mode dev
```

#### Production

Generate password hashes using `caddy hash-password`.

```bash
uv run generate_users.py users.yaml --mode prod
```

---

## 2. Define access rules

Create `access.yaml`:

```yaml
email: admin@example.com

site: rdbhs.example.com

root: /srv/evidence

groups:
  base:
    - alejandro
    - ana

dashboards:
  results_private:
    path: /results_private
    groups:
      - base

  account_status:
    path: /account_status
    groups:
      - base
    users:
      - director
```

Groups are provided only to avoid repeating users across multiple dashboards.

Each dashboard may define:

* groups
* additional users

---

## 3. Generate the Caddyfile

Run:

```bash
uv run generate_caddyfile.py \
    --access access.yaml \
    --users users.yaml \
    --out Caddyfile
```

The script:

* loads user hashes from `users.yaml`
* expands all groups
* removes duplicate users
* validates that every user has a hash
* generates the final `Caddyfile`

---

## Files

### users.yaml

Stores user authentication data.

```yaml
users:
  - username: alejandro
    pin: "483920"
    hash: $2a$14$...

  - username: ana
    pin: "104882"
    hash: $2a$14$...
```

This file **should not be committed**, since it contains user PINs.

---

### access.yaml

Stores authorization rules only.

```yaml
site: rdbhs.example.com

root: /srv/evidence

groups:
  operations:
    - alejandro
    - ana

dashboards:
  results_private:
    path: /results_private
    groups:
      - operations

  account_status:
    path: /account_status
    groups:
      - operations
    users:
      - director
```

This file **can be safely committed**.

---

## Recommended workflow

1. Add users to `users.yaml`.
2. Run `generate_users.py`.
3. Update `access.yaml` if needed.
4. Run `generate_caddyfile.py`.
5. Copy the generated `Caddyfile` to the server.
6. Validate and reload Caddy.

```bash
caddy validate --config /etc/caddy/Caddyfile
sudo systemctl reload caddy
```
