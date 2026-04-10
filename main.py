"""Compatibility entrypoint for DSL2Py runtime APIs."""

from backend.main import DSL2Py, WorkflowRunner

__all__ = ["DSL2Py", "WorkflowRunner"]


if __name__ == "__main__":
    import runpy

    runpy.run_module("backend.main", run_name="__main__")

