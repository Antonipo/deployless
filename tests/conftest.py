"""Shared fixtures for deployless tests."""
import os
import textwrap

import pytest

from deployless.core.metadata import reset_registry


@pytest.fixture(autouse=True)
def _clean_registry():
    """Reset the global registry before each test."""
    reset_registry()
    os.environ.pop("DEPLOYLESS_RUNTIME", None)
    yield
    reset_registry()
    os.environ.pop("DEPLOYLESS_RUNTIME", None)


@pytest.fixture
def tmp_project(tmp_path):
    """
    Create a minimal deployless project structure in tmp_path.
    Returns a helper object to add features, config, etc.
    """
    class ProjectBuilder:
        def __init__(self, root):
            self.root = root
            self.features_dir = root / "app" / "features"
            self.shared_dir = root / "app" / "shared"
            self.features_dir.mkdir(parents=True)

        def add_feature(self, name, routes_code):
            feature_dir = self.features_dir / name
            feature_dir.mkdir(exist_ok=True)
            (feature_dir / "routes.py").write_text(textwrap.dedent(routes_code))
            return feature_dir

        def add_feature_entry(self, name, entry_path, routes_code):
            """Add a feature with a custom entry file (e.g. 'routes/user_routes.py')."""
            feature_dir = self.features_dir / name
            entry_file = feature_dir / entry_path
            entry_file.parent.mkdir(parents=True, exist_ok=True)
            entry_file.write_text(textwrap.dedent(routes_code))
            return feature_dir

        def add_shared(self, filename, code=""):
            self.shared_dir.mkdir(exist_ok=True)
            (self.shared_dir / filename).write_text(textwrap.dedent(code))

        def add_config(self, yaml_content):
            (self.root / "deployless.yaml").write_text(textwrap.dedent(yaml_content))

        def add_requirements(self, content="flask\n"):
            (self.root / "requirements.txt").write_text(content)

        def add_env_file(self, content, filename=".env"):
            (self.root / filename).write_text(textwrap.dedent(content))

    builder = ProjectBuilder(tmp_path)
    builder.add_requirements()
    return builder
