
from src.orchestrator import SpawnOrchestrator
from pprint import pprint

spawn = SpawnOrchestrator()

name = "cpp-experiment"

print("\n1. Current workspace:")
pprint(spawn.get_workspace(name))

print("\n2. Stopping workspace:")
pprint(spawn.stop_workspace(name))

input("\nPress Enter to resume workspace...")

print("\n3. Resuming workspace:")
pprint(spawn.resume_workspace(name))

print("\n4. Available workspaces:")
pprint(spawn.list_workspaces())
