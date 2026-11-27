
import docker
import secrets
import re


class SpawnOrchestrator:

    IMAGES = {
        "cpp": "spawn-cpp:0.1"
    }

    LABELS = {
        "spawn.managed": "true"
    }

    def __init__(self):
        self.client = docker.from_env()

    def health_check(self):
        return self.client.ping()

    def create_workspace(self, name: str, language: str):

        # 1. Validate the request
        if language not in self.IMAGES:
            raise ValueError(f"Unsupported language: {language}")

        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,39}", name):
            raise ValueError("Invalid workspace name")

        container_name = f"spawn-{name}"
        volume_name = f"{container_name}-workspace"

        # 2. Check for existing workspace
        try:
            self.client.containers.get(container_name)
        except docker.errors.NotFound:
            pass
        else:
            raise ValueError("Workspace already exists")

        # 3. Resolve the environment image
        image = self.IMAGES[language]
        self.client.images.get(image)

        # 4. Create persistent storage
        self.client.volumes.create(
            name=volume_name,
            labels=self.LABELS
        )

        # 5. Generate a secure password
        password = secrets.token_hex(16)

        # 6. Provision the sandbox
        container = self.client.containers.run(
            image=image,
            name=container_name,
            detach=True,
            command=[
                "--bind-addr", "0.0.0.0:8080",
                "--auth", "password",
                "/workspace"
            ],
            user="coder",
            ports={
                "8080/tcp": ("127.0.0.1", 0)
            },
            environment={
                "PASSWORD": password
            },
            volumes={
                volume_name: {
                    "bind": "/workspace",
                    "mode": "rw"
                }
            },
            mem_limit="2g",
            nano_cpus=2_000_000_000,
            pids_limit=512,
            security_opt=["no-new-privileges:true"],
            labels={
                **self.LABELS,
                "spawn.language": language
            }
        )

        # 7. Retrieve workspace information
        container.reload()

        port = container.ports["8080/tcp"][0]["HostPort"]

        return {
            "id": container.short_id,
            "name": container.name,
            "language": language,
            "status": container.status,
            "url": f"http://127.0.0.1:{port}",
            "password": password,
            "volume": volume_name
        }

    def list_workspaces(self):
        containers = self.client.containers.list(
            all=True,
            filters={"label": "spawn.managed=true"}
        )

        return [
            {
                "id": container.short_id,
                "name": container.name,
                "status": container.status,
                "language": container.labels.get(
                    "spawn.language"
                )
            }
            for container in containers
        ]

    def _get_managed_container(self, name: str):
        container_name = f"spawn-{name}"
        try:
            container = self.client.containers.get(container_name)
        except docker.errors.NotFound:
            raise ValueError("Workspace not found")

        if container.labels.get("spawn.managed") != "true":
            raise PermissionError("Workspace is not managed by Spawn")

        return container

    def get_workspace(self, name: str):
        container = self._get_managed_container(name)
        container.reload()

        bindings = container.ports.get("8080/tcp") or []

        url = None

        if container.status == "running" and bindings:
            port = bindings[0]["HostPort"]
            url = f"http://127.0.0.1:{port}"

        return {
            "id": container.short_id,
            "name": container.name,
            "language": container.labels.get("spawn.language"),
            "status": container.status,
            "url": url
        }

    def stop_workspace(self, name: str):
        container = self._get_managed_container(name)

        if container.status == "running":
            container.stop()

        return self.get_workspace(name)

    def resume_workspace(self, name: str):
        container = self._get_managed_container(name)

        if container.status != "running":
            container.start()

        return self.get_workspace(name)

    def destroy_workspace(
        self,
        name: str,
        confirm: bool = False
    ):
        if not confirm:
            raise ValueError(
                "Explicit confirmation is required"
            )

        container = self._get_managed_container(name)

        container.remove(force=True)

        return {
            "name": name,
            "status": "destroyed",
            "storage_retained": True
        }
