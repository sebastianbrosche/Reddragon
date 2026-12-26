"""
Run inside Evennia:

  cd /workspace/reddragon/game
  ../venv/bin/evennia shell < ../scripts/import_world.py

Safe to re-run while the server is running. Updates in place.
"""

from world.import_world import import_world

stats = import_world()
print("IMPORT", stats)
