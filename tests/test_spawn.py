from src.orchestrator import SpawnOrchestrator
from pprint import pprint

spawn = SpawnOrchestrator()

print("Docker connected:", spawn.health_check())

workspace = spawn.create_workspace(
    name="cpp-experiment",
    language="cpp"
)

print("\nWorkspace created:")
pprint(workspace)

print("\nAvailable workspaces:")
pprint(spawn.list_workspaces())