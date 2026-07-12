"""Question-bank domain services.

Import concrete functions from ``importer`` or ``validation``. Keeping this module
side-effect free lets Django load URL and model metadata before management-command
only curriculum dependencies are imported.
"""
