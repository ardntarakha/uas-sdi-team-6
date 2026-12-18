"""Temporary test used only to demonstrate CI release blocking."""


def test_ci_failure_drill():
    assert False, "Intentional CI failure drill; do not merge this branch."
