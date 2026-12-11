"""Test Data to be used with the OPTIMADE server"""

from pathlib import Path

import bson.json_util

data_paths = {
    "structures": "test_structures.json",
    "references": "test_references.json",
    "links": "test_links.json",
    "files": "test_files.json",
    "trajectories": "test_trajectories.json",
    "providers": "providers.json",
}


for var, path in data_paths.items():
    try:
        with open(Path(__file__).parent / path) as f:
            globals()[var] = bson.json_util.loads(f.read())

        if var == "structures":
            globals()[var] = sorted(globals()[var], key=lambda x: x["task_id"])
    except FileNotFoundError:
        if var != "providers":
            raise
