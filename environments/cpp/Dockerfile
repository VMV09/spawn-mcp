FROM codercom/code-server:latest

USER root

RUN apt-get update && apt-get install -y \
    build-essential \
    cmake \
    gdb \
    && rm -rf /var/lib/apt/lists/*

RUN mkdir -p /workspace \
    && chown coder:coder /workspace

USER coder