"""Creating migrations: `python -m {{package}}.migrate new "message"` (make migration)."""

import shutil
import subprocess
from pathlib import Path

import pytest
from sqlalchemy import Column, Integer, Table, create_engine, text

from {{package}}.adapters.sql import Base
from {{package}}.migrate import MIGRATIONS, main, revision, upgrade


@pytest.fixture
def scripts(tmp_path: Path) -> Path:
    """A copy of the migrations, so a test never writes into the source tree."""
    copy = tmp_path / "migrations"
    shutil.copytree(MIGRATIONS, copy, ignore=shutil.ignore_patterns("__pycache__"))
    return copy


def applied(url: str) -> str:
    with create_engine(url).connect() as connection:
        return connection.execute(text("select version_num from alembic_version")).scalar_one()


def test_a_model_change_becomes_the_next_numbered_migration(tmp_path: Path, scripts: Path) -> None:
    url = f"sqlite:///{tmp_path / 'app.db'}"
    upgrade(url, script_location=scripts)
    notes = Table("notes", Base.metadata, Column("id", Integer, primary_key=True))
    try:
        revision(url, message="add notes", autogenerate=True, script_location=scripts)
    finally:
        Base.metadata.remove(notes)

    created = scripts / "versions" / "0002_add_notes.py"
    source = created.read_text(encoding="utf-8").replace("'", '"')
    assert 'down_revision: str | None = "0001"' in source
    assert "op.create_table(" in source and '"notes"' in source
    upgrade(url, script_location=scripts)
    assert applied(url) == "0002"


@pytest.mark.skipif(shutil.which("ruff") is None, reason="ruff is not on PATH")
def test_a_new_migration_is_already_formatted(scripts: Path) -> None:
    revision("sqlite:///unused.db", message="add tags", autogenerate=False, script_location=scripts)
    created = scripts / "versions" / "0002_add_tags.py"
    check = subprocess.run(
        ["ruff", "format", "--check", str(created)], capture_output=True, text=True, check=False
    )
    assert check.returncode == 0, check.stdout


def test_an_empty_migration_needs_no_database(scripts: Path) -> None:
    revision(
        "sqlite:///unused.db", message="backfill names", autogenerate=False, script_location=scripts
    )
    assert (scripts / "versions" / "0002_backfill_names.py").exists()
    assert not Path("unused.db").exists()


def test_the_command_line_without_a_message_fails_clearly(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as stopped:
        main(["new"])
    assert stopped.value.code == 2
    assert "message" in capsys.readouterr().err
