# Architecture

The application uses a `src` package layout and separates configuration, logging, MCP exposure, and domain integrations.

## Current modules

- `config.py`: environment and secret-presence loading
- `logging_setup.py`: cross-platform structured logging setup
- `status.py`: pure status report generation
- `azure_devops.py`: read-only Azure DevOps REST operations with HTTPX
- `github_client.py`: read-only GitHub REST operations with HTTPX
- `github_pr_reviewer.py`: shared GitHub PR fetch-and-review flow for MCP and Actions
- `github_review_cli.py`: GitHub Actions summary writer
- `pr_reviewer.py`: deterministic pull request finding generation
- `ai_pr_reviewer.py`: validated Ollama-backed code findings merged with deterministic checks
- `salesforce_story_analyser.py`: requirement and Salesforce metadata analysis
- `salesforce_package_generator.py`: package XML, inventory, checklist, and ZIP planning documents
- `ollama.py`: optional local Ollama text-generation client
- `server.py`: FastMCP transport and tool registration

## Planned modules

- Azure DevOps REST client
- Pull request reviewer
- Salesforce user story analyser
- Salesforce package planner

Each integration will expose small pure functions and narrow MCP tools, allowing unit tests without live credentials.
