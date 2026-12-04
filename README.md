# DevOps AI Companion

A cross-platform Python MCP application for Azure DevOps and Salesforce development workflows.

## MVP status

The current implementation provides:

- A FastMCP server
- A `status` tool
- Environment-based configuration
- Structured application logging
- An Azure DevOps REST client
- Read-only MCP tools for listing pull requests and changed files
- Read-only GitHub pull request listing and review
- Automatic read-only GitHub Actions review summaries on pull requests
- PR review combining local-model analysis with deterministic secret/debug checks
- Salesforce user story requirement and metadata analysis
- Salesforce package planning XML, inventory, checklist, and in-memory ZIP
- Optional local Ollama text generation
- Automated Pytest coverage

## Requirements

- Python 3.11 or newer
- Git

Optional: Ollama for local-model AI review. No paid AI API is required.

## Setup

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
```

macOS:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[dev]'
cp .env.example .env
```

Never place real credentials in `.env.example` or commit `.env`.

## Run the MCP server

```sh
devops-ai-companion
```

The server exposes:

- `status` for application readiness and configuration presence
- `azure_list_pull_requests` for read-only Azure DevOps pull request retrieval
- `azure_list_changed_files` for read-only latest-iteration file retrieval
- `github_list_pull_requests` for read-only GitHub pull request retrieval
- `github_review_pull_request` for AI-assisted GitHub PR review when local Ollama review is enabled
- `review_pull_request` for read-only deterministic review findings; it never approves or modifies a PR
- `analyse_salesforce_user_story` for requirement gaps, improvement suggestions, and relevant Salesforce metadata
- `generate_salesforce_package` for planning-only package XML, inventory, checklist, and Base64 ZIP output
- `ollama_generate` for optional local AI text generation through Ollama

Azure credentials are read from `AZURE_DEVOPS_ORG_URL`, `AZURE_DEVOPS_PROJECT`, and `AZURE_DEVOPS_PAT`. GitHub uses `GITHUB_REPOSITORY` (`owner/name`) and `GITHUB_TOKEN`; a repository can also be supplied to either GitHub MCP tool. Use a fine-grained token with read-only Metadata, Contents, and Pull requests access. Tokens are never returned by status or review reports.

For GitHub Enterprise Server, set `GITHUB_API_URL` to its API root. The GitHub tools only read repository and pull request data; they do not post reviews, comments, approvals, or changes.

To test with a real GitHub repository, put the repository and token in `.env`, start the MCP server, call `github_list_pull_requests`, then use a returned PR number with `github_review_pull_request`. The token should be limited to the target repository and read-only permissions.

### On-demand and automatic GitHub reviews

On-demand reviews use `github_review_pull_request` from the MCP server. Automatic reviews use `.github/workflows/github-pr-review.yml`; after that workflow is on the repository's default branch, it runs when a PR is opened, updated, reopened, or marked ready for review. It checks out the trusted base revision, reads changed PR files through the GitHub API using the workflow's automatically provided `GITHUB_TOKEN`, and writes a report to the Actions run summary. It has only `contents: read` and `pull-requests: read` permissions and does not comment, approve, or change the PR.

Both modes include deterministic checks for likely hard-coded credentials and debugging statements. The Actions workflow runs Ollama locally on its GitHub-hosted runner using `qwen3:1.7b`; it does not call a paid AI API. For on-demand MCP AI review, install Ollama and its model locally, then set `OLLAMA_AI_REVIEW_ENABLED=true` in `.env`. With that setting disabled, MCP reviews remain deterministic. PRs from forks are supported for publicly readable files; oversized or non-text files are reported as skipped, and incomplete AI review fails the Actions check.

## Test

```sh
pytest
```

## Optional Ollama demo

Start Ollama separately, ensure the configured model is installed, then keep the default local endpoint or set:

```env
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen3:8b
```

Example model setup:

```sh
ollama pull qwen3:8b
ollama serve
```

Deterministic status, Salesforce story analysis, and package planning do not depend on Ollama. An AI-enabled PR review requires the local Ollama server to be running; automatic GitHub reviews start Ollama in the workflow job.

## Safety

The MVP never approves pull requests or deploys changes. The review workflow fails its check when it finds issues, but GitHub branch protection must require the check to block merging.
