# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "pyyaml",
# ]
# ///

import argparse
from pathlib import Path
from string import Template

import yaml

CADDYFILE_TEMPLATE = Template("""{
        email $email

        servers {
                protocols h1 h2
        }
}

(evidence_cache) {
        encode zstd gzip

        header /*/_app/immutable/* {
                Cache-Control "public, max-age=31536000, immutable"
        }

        header /*/data/* {
                Cache-Control "private, max-age=300"
        }

        header {
                Cache-Control "private, max-age=300"
        }
}

$auth_blocks
$site {
        import evidence_cache

        root * $root

$dashboard_handles
        handle {
                respond "Not found" 404
        }
}
""")


def load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def build_user_hashes(users_config: dict) -> dict[str, str]:
    user_hashes = {}

    for user in users_config.get("users", []):
        username = user.get("username")
        password_hash = user.get("hash")

        if not username:
            raise ValueError(f"User without username: {user}")

        if not password_hash:
            raise ValueError(f"User '{username}' does not have hash.")

        user_hashes[username] = password_hash

    return user_hashes


def expand_dashboard_users(
    dashboard_name: str,
    dashboard_config: dict,
    groups: dict,
) -> list[str]:
    expanded_users = []

    for group_name in dashboard_config.get("groups", []):
        group_users = groups.get(group_name)

        if group_users is None:
            raise ValueError(
                f"Dashboard '{dashboard_name}' references unknown group '{group_name}'."
            )

        expanded_users.extend(group_users)

    expanded_users.extend(dashboard_config.get("users", []))

    unique_users = sorted(set(expanded_users))

    if not unique_users:
        raise ValueError(f"Dashboard '{dashboard_name}' has no users.")

    return unique_users


def render_auth_block(
    dashboard_name: str,
    users: list[str],
    user_hashes: dict[str, str],
) -> str:
    auth_lines = []

    for username in users:
        password_hash = user_hashes.get(username)

        if not password_hash:
            raise ValueError(f"User '{username}' does not have hash in users file.")

        auth_lines.append(f"                {username} {password_hash}")

    auth_entries = "\n".join(auth_lines)

    return f"""({dashboard_name}_auth) {{
        basic_auth {{
{auth_entries}
        }}
}}"""


def render_dashboard_handle(dashboard_name: str, dashboard_config: dict) -> str:
    path = dashboard_config["path"].rstrip("/")

    return f"""        handle {path}/* {{
                import {dashboard_name}_auth
                file_server
        }}"""


def render_caddyfile(access_config: dict, user_hashes: dict[str, str]) -> str:
    email = access_config.get("email", "elcone@gmail.com")
    site = access_config["site"]
    root = access_config["root"]
    groups = access_config.get("groups", {})
    dashboards = access_config.get("dashboards", {})

    if not dashboards:
        raise ValueError("No dashboards defined.")

    auth_blocks = []
    dashboard_handles = []

    for dashboard_name, dashboard_config in dashboards.items():
        dashboard_users = expand_dashboard_users(
            dashboard_name=dashboard_name,
            dashboard_config=dashboard_config,
            groups=groups,
        )

        auth_blocks.append(
            render_auth_block(
                dashboard_name=dashboard_name,
                users=dashboard_users,
                user_hashes=user_hashes,
            )
        )

        dashboard_handles.append(
            render_dashboard_handle(
                dashboard_name=dashboard_name,
                dashboard_config=dashboard_config,
            )
        )

    return CADDYFILE_TEMPLATE.substitute(
        email=email,
        site=site,
        root=root,
        auth_blocks="\n\n".join(auth_blocks),
        dashboard_handles="\n\n".join(dashboard_handles),
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a Caddyfile from access and users YAML files."
    )
    parser.add_argument("--access", type=Path, required=True)
    parser.add_argument("--users", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)

    args = parser.parse_args()

    access_config = load_yaml(args.access)
    users_config = load_yaml(args.users)

    user_hashes = build_user_hashes(users_config)
    caddyfile = render_caddyfile(access_config, user_hashes)

    args.out.write_text(caddyfile, encoding="utf-8")

    print(f"Generated {args.out}")


if __name__ == "__main__":
    main()
