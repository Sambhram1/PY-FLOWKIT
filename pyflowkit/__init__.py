"""PyFlowKit - A CLI-first data/AI workflow builder.

PyFlowKit provides a simple way to build and execute data processing pipelines
using TOML configuration files and a pluggable step system.
"""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("pyflowkit")
except PackageNotFoundError:
    # Package is not installed
    __version__ = "0.0.0"

__all__ = ["__version__"]
