"""Abstain. The grouped output in src/meltano/cli/config.py:list_settings depends on a live project, migrated project_engine session, tracker and plugin registry. The public command has no offline settings-injection boundary. Isolating the order computation would require patching internal services or running project initialization outside the allowed probe."""
CASES = []
