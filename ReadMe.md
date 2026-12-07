# Spawn

Spawn creates local, browser-based C++ development workspaces in Docker. Each workspace runs code-server, has its own persistent Docker volume, and is accessible through a port bound to `127.0.0.1` on the Docker host.

This release provides a **Python API** for one Docker host and a local MCP server over stdio. The MCP server currently exposes one tool, `health_check`. It does not include a workspace management CLI, hosted service, or user management system.

## What you get

- A C++ environment with a browser-based editor, `build-essential`, CMake, and GDB.
- Workspace creation, listing, inspection, stopping, resuming, and container removal.
- A separate named volume for each workspace, mounted at `/workspace`.
- A randomly generated password for each new workspace.
- Per-container limits of 2 GB memory, 2 CPUs, and 512 processes.
- An MCP health check tool for clients that support stdio servers.

## Requirements

- Python 3.11 or newer and `pip` (required by the MCP Python SDK).
- A running Docker Engine or Docker Desktop installation that your user can access.
- Network access during the initial image build to download the code-server base image and system packages.

Run the commands below from the repository root. Spawn is used directly from this checkout; it is not currently distributed as a Python package.

## Quick start

### 1. Install the Python dependencies

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Use any installed Python 3.11+ interpreter in place of `python3.12` if needed.

### 2. Build the C++ workspace image

```bash
docker build -t spawn-cpp:0.1 environments/cpp
```

The image name and tag must match the value configured in `SpawnOrchestrator.IMAGES`.

### 3. Create a workspace

```bash
python - <<'PY'
from src.orchestrator import SpawnOrchestrator

spawn = SpawnOrchestrator()
print("Docker available:", spawn.health_check())

workspace = spawn.create_workspace(name="cpp-experiment", language="cpp")
print("Open:", workspace["url"])
print("Password:", workspace["password"])
PY
```

Open the printed URL in a browser on the Docker host and sign in with the printed password. The editor opens the persistent `/workspace` directory. Treat the password as a secret: it is returned when the workspace is created, but `get_workspace()` and `list_workspaces()` do not return it.

If you use a remote Docker host, the returned `127.0.0.1` URL refers to that host. Arrange your own secure access to its loopback port.

## MCP server

Start the stdio server from the repository root with the virtual environment activated:

```bash
python -m src.server
```

Configure an MCP client to launch that command with the repository root as its working directory. The `health_check` tool returns `{"service": "Spawn", "docker_connected": true}` when Docker responds to the ping. Docker connection errors propagate to the client. Workspace creation and lifecycle operations are currently available through the Python API below, not as MCP tools.

## Manage workspaces

Use the Python API from the repository root:

```python
from src.orchestrator import SpawnOrchestrator

spawn = SpawnOrchestrator()

spawn.list_workspaces()                 # All Spawn-managed containers
spawn.get_workspace("cpp-experiment")  # Status and URL if running
spawn.stop_workspace("cpp-experiment") # Stop the container; keep its volume
spawn.resume_workspace("cpp-experiment")
```

`get_workspace()` returns `url: None` when the container is stopped. Call it again after resuming to obtain the current URL.

To remove a workspace container:

```python
spawn.destroy_workspace("cpp-experiment", confirm=True)
```

**Data retention:** `destroy_workspace()` removes the container but intentionally keeps its named volume. For the example above, the volume is `spawn-cpp-experiment-workspace`. Delete it only when you no longer need the files:

```bash
docker volume rm spawn-cpp-experiment-workspace
```

Volume deletion permanently removes the workspace files. Spawn does not currently provide a volume deletion API.

## API reference

| Method | Behavior |
| --- | --- |
| `health_check()` | Pings Docker and returns the Docker SDK result. |
| `create_workspace(name, language)` | Creates a volume and container; returns its ID, name, language, status, local URL, password, and volume name. |
| `list_workspaces()` | Lists containers labeled `spawn.managed=true`, including stopped containers. |
| `get_workspace(name)` | Returns the managed container's ID, name, language, status, and URL when running. |
| `stop_workspace(name)` | Stops a running container and returns its updated details. |
| `resume_workspace(name)` | Starts a stopped container and returns its updated details. |
| `destroy_workspace(name, confirm=True)` | Removes the container and reports that storage was retained. Explicit confirmation is required. |

Currently, `cpp` is the only supported language. Workspace names must contain 1–40 lowercase letters, digits, or hyphens, and must start with a letter or digit. The Docker container is named `spawn-<name>` and its volume is named `spawn-<name>-workspace`. A workspace name cannot be reused while its container exists.

## Security and deployment scope

Spawn publishes the editor on the Docker host's loopback interface over HTTP and enables code-server password authentication. It runs the editor as the image's `coder` user, sets `no-new-privileges`, and applies the resource limits listed above.

Use Spawn only with users and code you trust on a host you control. The current release has no TLS termination, central identity or access controls, audit log, network isolation policy, or multi-host coordination. Docker daemon access is highly privileged; limit who can run the orchestrator. Do not expose workspace ports to the public internet without adding appropriate security controls.

The Dockerfile currently uses the `codercom/code-server:latest` base image, and `requirements.txt` does not pin a Docker SDK version. For reproducible deployments, pin and review these dependencies as part of your release process.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Docker connection or permission error | Start Docker and verify that your user can run `docker ps`. |
| `ImageNotFound` during creation | Run the image build command above and confirm `docker image inspect spawn-cpp:0.1` succeeds. |
| `Workspace already exists` | Choose a new name or inspect the existing container with `get_workspace(name)`. |
| `Workspace not found` | Check `list_workspaces()`; removed containers do not appear there. |
| Browser cannot connect | Check `get_workspace(name)` for a running status and URL, then inspect `docker logs spawn-<name>`. |

Container creation can fail after its volume has been created. If that happens, inspect `docker volume ls --filter label=spawn.managed=true` and remove an unused volume only after confirming it contains no data you need.

## Current limitations

- Workspaces are managed on one Docker host through a Python API; the local stdio MCP server currently exposes only `health_check`. There is no workspace management CLI, web control plane, or remote access layer.
- The generated password is not available through Spawn's inspection methods after creation. Store it securely when creating the workspace.
- Container removal retains storage. Backups, volume cleanup, and failed-provisioning cleanup are operator responsibilities.
- The scripts in `tests/` are interactive Docker integration scripts; they are not an isolated automated test suite.

## License

No license file is included in this repository. Obtain usage and redistribution terms from the project distributor before redistributing Spawn.
