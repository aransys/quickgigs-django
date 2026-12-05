"""requirements.txt and pyproject.toml must pin the same runtime packages.

Docker and pip install from requirements.txt; Vercel may install from
pyproject.toml. If they drift, the two deployments run different code.
"""

from __future__ import annotations

import tomllib

from django.conf import settings


def test_requirements_match_pyproject():
    lines = (settings.BASE_DIR / "requirements.txt").read_text().splitlines()
    requirements = {line.strip() for line in lines if line.strip() and not line.startswith("#")}
    with (settings.BASE_DIR / "pyproject.toml").open("rb") as f:
        pyproject = set(tomllib.load(f)["project"]["dependencies"])
    assert requirements == pyproject
