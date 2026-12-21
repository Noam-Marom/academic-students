# Remote Moodle MCP server for claude.ai on the web and phone (see docs/remote.md).
# Build context: servers/moodle-mcp. Secrets come from the host's environment, never from this image.
FROM python:3.12-slim
RUN pip install --no-cache-dir uv==0.11.32
WORKDIR /app
COPY pyproject.toml uv.lock ./
COPY src ./src
RUN uv sync --frozen --no-editable && useradd --create-home app
USER app
ENV PORT=10000
EXPOSE 10000
CMD ["/app/.venv/bin/moodle-mcp", "serve", "--http"]
