# 03 · MCP Server for a Real API

**Customer story:** "We want our developers to use our product from inside Claude Code and their IDE."

## Scope
- An open-source MCP server for a real API (ideas: Notion, Linear, Postgres read-only, a public weather/transit API, or your own app)
- 5–8 well-described tools, typed inputs, clear error messages, pagination, auth via env vars
- Read-only by default; write tools behind a flag
- Setup guide for Claude Code and Claude Desktop, plus a short demo video

## Quality
- Unit tests per tool with mocked HTTP; an eval of 20 natural-language tasks run through Claude to check it picks the right tools
- Publish to npm or PyPI so others can install it

## Stack
TypeScript (`@modelcontextprotocol/sdk`) or Python (`mcp`), GitHub Actions for release
