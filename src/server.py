from mcp.server import MCPServer
from src.orchestrator import SpawnOrchestrator

mcp = MCPServer("Spawn")

@mcp.tool()
def health_check() -> dict:
    """
    Checks whether the Spawn Docker engine is available.
    """
    spawn = SpawnOrchestrator()
    return {
        "service": "Spawn",
        "docker_connected": spawn.health_check()
    }

if __name__ == "__main__":
    mcp.run(transport="stdio")
