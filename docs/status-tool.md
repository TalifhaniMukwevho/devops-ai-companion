# Status Tool

The MCP `status` tool returns:

- Application name and version
- MCP readiness
- Whether Azure DevOps URL, project, and PAT are present
- Ollama endpoint and model settings
- Log level

It never returns credential values.

It also reports the configured Ollama endpoint and model name. Ollama availability is not required for the MVP to be ready.
