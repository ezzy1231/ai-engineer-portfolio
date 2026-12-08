# 07 · MCP Server for a Real API

**Customer story:** "We want developers to use our product from inside Claude Code, Cursor, and other AI tools."

## What to build
- An open-source **Model Context Protocol** server for a real API (GitHub, Linear, Notion, read-only Postgres, or your own app)
- 5–8 tools with clear descriptions, typed inputs, pagination, helpful errors; resources and prompts too
- Read-only by default; write tools behind a flag; auth through env vars / OAuth
- Transports: stdio and Streamable HTTP
- Published to **npm or PyPI**, with setup docs for Claude Code and Claude Desktop

## Evaluation
- Unit tests with mocked HTTP
- 20 natural-language tasks run through an LLM: does it pick the right tool with the right arguments? Improve tool descriptions until it does

## Skills shown
Developer platform work, API integration, protocol design, open-source publishing
