"""Apply or create database migrations.

    python -m {{package}}.migrate                    apply every migration (make migrate)
    python -m {{package}}.migrate upgrade <rev>      apply up to one revision
    python -m {{package}}.migrate new "add users"    create the next migration from the
                                                 model changes (make migration MSG=...)
    python -m {{package}}.migrate new "..." --empty  create an empty one to fill by hand

The Alembic configuration is built in code, here only: there is no alembic.ini, so plain
`alembic` commands do not work. Use this module (or the make targets) instead.

The migrations ship inside the package, so the same image that serves traffic can run
them as a one-shot job before a release (see the kubernetes skill). Migrations must be
backward compatible with the previous release (see the database-migrations skill).
"""

from __future__ import annotations

import argparse
import shutil
from collections.abc import Sequence
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory

from {{package}}.adapters.sql import driver_url
from {{package}}.settings import get_migration_settings

MIGRATIONS = Path(__file__).parent / "migrations"


def alembic_config(url: str, *, script_location: Path = MIGRATIONS) -> Config:
    """Build the Alembic configuration in code; there is no alembic.ini to ship."""
    config = Config()
    config.set_main_option("script_location", str(script_location))
    config.set_main_option("sqlalchemy.url", driver_url(url).replace("%", "%%"))
    return config


def upgrade(url: str, revision: str = "head", *, script_location: Path = MIGRATIONS) -> None:
    """Bring the database at `url` up to `revision`."""
    command.upgrade(alembic_config(url, script_location=script_location), revision)


def revision(
    url: str, *, message: str, autogenerate: bool, script_location: Path = MIGRATIONS
) -> None:
    """Create the next migration file, numbered after the latest (0002, 0003, ...).

    With `autogenerate`, Alembic compares the database at `url` (which must be at the
    latest revision) with the table models and writes the difference; review it, since
    it misses renames and some type changes. Without it, the file is empty and no
    database is needed.
    """
    config = alembic_config(url, script_location=script_location)
    if shutil.which("ruff"):  # format the new file so `ruff format --check` passes
        hooks = "post_write_hooks"
        config.set_section_option(hooks, "hooks", "ruff")
        config.set_section_option(hooks, "ruff.type", "exec")
        config.set_section_option(hooks, "ruff.executable", "ruff")
        config.set_section_option(hooks, "ruff.options", "format REVISION_SCRIPT_FILENAME")
    head = ScriptDirectory.from_config(config).get_current_head()
    next_id = f"{int(head) + 1:04d}" if head is not None and head.isdigit() else None
    command.revision(config, message=message, autogenerate=autogenerate, rev_id=next_id)


def main(argv: Sequence[str] | None = None) -> int:
    """Apply or create migrations with the job's settings; return the exit code."""
    parser = argparse.ArgumentParser(prog="python -m {{package}}.migrate")
    commands = parser.add_subparsers(dest="command")
    up = commands.add_parser("upgrade", help="apply migrations (the default)")
    up.add_argument("revision", nargs="?", default="head")
    new = commands.add_parser("new", help="create the next migration")
    new.add_argument("message", help="what the migration changes, such as 'add users'")
    new.add_argument("--empty", action="store_true", help="do not compare with the models")
    args = parser.parse_args(argv)

    url = get_migration_settings().database_url.get_secret_value()
    if args.command == "new":
        revision(url, message=args.message, autogenerate=not args.empty)
    else:
        upgrade(url, getattr(args, "revision", "head"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
