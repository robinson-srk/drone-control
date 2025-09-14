#!/usr/bin/env python3
import os
import sys


def _add_project_root_to_syspath() -> None:
    # Dossier projet = parent du dossier tests
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)


_add_project_root_to_syspath()


