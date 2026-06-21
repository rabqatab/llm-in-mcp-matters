# MCP Client Method Usage Divergence

**Generated:** 2026-03-05 14:54
**Production logs:** 64 files, 105823 raw entries, 3137 sessions
**Controlled test:** 11 client types, 550 sessions

## A. Production Data (Real Client Behavior)

| Client | Sessions | tools/list | resources/list | prompts/list | resources/read | prompts/get | tools/call |
|--------|----------|------------|----------------|--------------|----------------|-------------|------------|
| PlayMCP | 1582 | 1% | 0% | 0% | 0% | 0% | 1% |
| Anthropic | 456 | 92% | 92% | 94% | 0% | 0% | 0% |
| unknown | 391 | 45% | 3% | 3% | 0% | 0% | 67% |
| cursor-vscode | 191 | 96% | 5% | 5% | 0% | 0% | 95% |
| mcp-gateway | 166 | 42% | 0% | 0% | 0% | 0% | 2% |
| Anthropic/ClaudeAI | 121 | 96% | 48% | 64% | 0% | 0% | 4% |
| mcp | 96 | 100% | 0% | 0% | 0% | 0% | 86% |
| mcp-remote-fallback-test | 41 | 0% | 0% | 0% | 0% | 0% | 0% |
| claude-ai | 26 | 100% | 0% | 0% | 0% | 0% | 0% |
| claude-ai (via mcp-remote 0.1.37) | 23 | 100% | 100% | 100% | 0% | 0% | 0% |
| openai-mcp | 14 | 0% | 0% | 0% | 0% | 0% | 100% |
| sheet-add-in | 11 | 64% | 0% | 0% | 0% | 0% | 27% |
| smithery-host | 7 | 43% | 14% | 14% | 0% | 0% | 29% |
| Anthropic/Toolbox | 2 | 100% | 0% | 0% | 0% | 0% | 0% |
| gitmc-org-mcp-scanner | 2 | 100% | 0% | 0% | 0% | 0% | 0% |
| openai-mcp (ChatGPT) | 2 | 50% | 50% | 0% | 0% | 0% | 0% |
| gemini-mcp-client (via mcp-remote 0.1.37) | 1 | 100% | 0% | 0% | 0% | 0% | 0% |
| inspector-client | 1 | 0% | 0% | 0% | 0% | 0% | 0% |
| mcp-streaming-test | 1 | 100% | 0% | 0% | 0% | 0% | 100% |
| smithery-registry | 1 | 0% | 0% | 0% | 0% | 0% | 0% |
| test-mcp-client (via mcp-remote 0.1.37) | 1 | 100% | 0% | 0% | 0% | 0% | 100% |
| validator | 1 | 100% | 0% | 0% | 0% | 0% | 0% |

## B. Controlled Test (Simulated Client Behavior)

| Client | Sessions | tools/list | resources/list | prompts/list | resources/read | prompts/get | tools/call |
|--------|----------|------------|----------------|--------------|----------------|-------------|------------|
| Anthropic | 50 | 100% | 100% | 100% | 0% | 0% | 100% |
| Claude-User | 50 | 100% | 100% | 100% | 0% | 0% | 100% |
| PlayMCP | 50 | 100% | 0% | 0% | 0% | 0% | 100% |
| cline | 50 | 100% | 100% | 0% | 0% | 0% | 100% |
| continue-dev | 50 | 100% | 0% | 0% | 0% | 0% | 100% |
| copilot-mcp | 50 | 100% | 0% | 0% | 0% | 0% | 100% |
| cursor-vscode | 50 | 100% | 0% | 0% | 0% | 0% | 100% |
| mcp-baseline-full | 50 | 100% | 100% | 100% | 100% | 100% | 100% |
| openai-mcp | 50 | 100% | 0% | 0% | 0% | 0% | 100% |
| windsurf | 50 | 100% | 0% | 0% | 0% | 0% | 100% |
| zed-editor | 50 | 100% | 0% | 0% | 0% | 0% | 100% |

## C. Combined View

| Client | Sessions | tools/list | resources/list | prompts/list | resources/read | prompts/get | tools/call |
|--------|----------|------------|----------------|--------------|----------------|-------------|------------|
| PlayMCP (prod) | 1582 | 1% | 0% | 0% | 0% | 0% | 1% |
| Anthropic (prod) | 456 | 92% | 92% | 94% | 0% | 0% | 0% |
| unknown (prod) | 391 | 45% | 3% | 3% | 0% | 0% | 67% |
| cursor-vscode (prod) | 191 | 96% | 5% | 5% | 0% | 0% | 95% |
| mcp-gateway (prod) | 166 | 42% | 0% | 0% | 0% | 0% | 2% |
| Anthropic/ClaudeAI (prod) | 121 | 96% | 48% | 64% | 0% | 0% | 4% |
| mcp (prod) | 96 | 100% | 0% | 0% | 0% | 0% | 86% |
| Anthropic (test) | 50 | 100% | 100% | 100% | 0% | 0% | 100% |
| Claude-User (test) | 50 | 100% | 100% | 100% | 0% | 0% | 100% |
| PlayMCP (test) | 50 | 100% | 0% | 0% | 0% | 0% | 100% |
| cline (test) | 50 | 100% | 100% | 0% | 0% | 0% | 100% |
| continue-dev (test) | 50 | 100% | 0% | 0% | 0% | 0% | 100% |
| copilot-mcp (test) | 50 | 100% | 0% | 0% | 0% | 0% | 100% |
| cursor-vscode (test) | 50 | 100% | 0% | 0% | 0% | 0% | 100% |
| mcp-baseline-full (test) | 50 | 100% | 100% | 100% | 100% | 100% | 100% |
| openai-mcp (test) | 50 | 100% | 0% | 0% | 0% | 0% | 100% |
| windsurf (test) | 50 | 100% | 0% | 0% | 0% | 0% | 100% |
| zed-editor (test) | 50 | 100% | 0% | 0% | 0% | 0% | 100% |
| mcp-remote-fallback-test (prod) | 41 | 0% | 0% | 0% | 0% | 0% | 0% |
| claude-ai (prod) | 26 | 100% | 0% | 0% | 0% | 0% | 0% |
| claude-ai (via mcp-remote 0.1.37) (prod) | 23 | 100% | 100% | 100% | 0% | 0% | 0% |
| openai-mcp (prod) | 14 | 0% | 0% | 0% | 0% | 0% | 100% |
| sheet-add-in (prod) | 11 | 64% | 0% | 0% | 0% | 0% | 27% |
| smithery-host (prod) | 7 | 43% | 14% | 14% | 0% | 0% | 29% |
| Anthropic/Toolbox (prod) | 2 | 100% | 0% | 0% | 0% | 0% | 0% |
| gitmc-org-mcp-scanner (prod) | 2 | 100% | 0% | 0% | 0% | 0% | 0% |
| openai-mcp (ChatGPT) (prod) | 2 | 50% | 50% | 0% | 0% | 0% | 0% |
| gemini-mcp-client (via mcp-remote 0.1.37) (prod) | 1 | 100% | 0% | 0% | 0% | 0% | 0% |
| inspector-client (prod) | 1 | 0% | 0% | 0% | 0% | 0% | 0% |
| mcp-streaming-test (prod) | 1 | 100% | 0% | 0% | 0% | 0% | 100% |
| smithery-registry (prod) | 1 | 0% | 0% | 0% | 0% | 0% | 0% |
| test-mcp-client (via mcp-remote 0.1.37) (prod) | 1 | 100% | 0% | 0% | 0% | 0% | 100% |
| validator (prod) | 1 | 100% | 0% | 0% | 0% | 0% | 0% |

## D. Canonical Method Sequences

### Production

- **PlayMCP** (1582 sessions): `initialize` (98.6%)
- **Anthropic** (456 sessions): `initialize → tools/list → prompts/list → resources/list` (15.8%)
- **unknown** (391 sessions): `initialize → tools/call → tools/list` (40.4%)
- **cursor-vscode** (191 sessions): `initialize → tools/call → tools/list` (90.6%)
- **mcp-gateway** (166 sessions): `initialize` (56.0%)
- **Anthropic/ClaudeAI** (121 sessions): `initialize → tools/list` (29.8%)
- **mcp** (96 sessions): `initialize → tools/call → tools/list` (84.4%)
- **mcp-remote-fallback-test** (41 sessions): `initialize` (100.0%)
- **claude-ai** (26 sessions): `initialize → tools/list` (100.0%)
- **claude-ai (via mcp-remote 0.1.37)** (23 sessions): `initialize → tools/list → resources/list → prompts/list` (30.4%)
- **openai-mcp** (14 sessions): `initialize → tools/call` (100.0%)
- **sheet-add-in** (11 sessions): `initialize → tools/list` (36.4%)
- **smithery-host** (7 sessions): `initialize` (57.1%)
- **Anthropic/Toolbox** (2 sessions): `initialize → tools/list` (100.0%)
- **gitmc-org-mcp-scanner** (2 sessions): `initialize → tools/list` (100.0%)
- **openai-mcp (ChatGPT)** (2 sessions): `initialize → tools/list` (50.0%)
- **gemini-mcp-client (via mcp-remote 0.1.37)** (1 sessions): `initialize → tools/list` (100.0%)
- **inspector-client** (1 sessions): `initialize` (100.0%)
- **mcp-streaming-test** (1 sessions): `initialize → tools/list → tools/call` (100.0%)
- **smithery-registry** (1 sessions): `initialize` (100.0%)
- **test-mcp-client (via mcp-remote 0.1.37)** (1 sessions): `initialize → tools/list → tools/call` (100.0%)
- **validator** (1 sessions): `initialize → tools/list` (100.0%)

### Controlled Test

- **Anthropic** (50 sessions): `initialize → tools/list → resources/list → prompts/list → tools/call` (100.0%)
- **Claude-User** (50 sessions): `initialize → tools/list → resources/list → prompts/list → tools/call` (100.0%)
- **PlayMCP** (50 sessions): `initialize → tools/list → tools/call` (100.0%)
- **cline** (50 sessions): `initialize → tools/list → resources/list → tools/call` (100.0%)
- **continue-dev** (50 sessions): `initialize → tools/list → tools/call` (100.0%)
- **copilot-mcp** (50 sessions): `initialize → tools/list → tools/call` (100.0%)
- **cursor-vscode** (50 sessions): `initialize → tools/list → tools/call` (100.0%)
- **mcp-baseline-full** (50 sessions): `initialize → tools/list → resources/list → prompts/list → resources/read → prompts/get → tools/call` (100.0%)
- **openai-mcp** (50 sessions): `initialize → tools/list → tools/call` (100.0%)
- **windsurf** (50 sessions): `initialize → tools/list → tools/call` (100.0%)
- **zed-editor** (50 sessions): `initialize → tools/list → tools/call` (100.0%)

## E. Key Findings

- **resources/read**: 0% usage across ALL production clients — no client has ever consumed a resource via MCP protocol
- **prompts/get**: 0% usage across ALL production clients — prompts are discovered but never consumed
- **PlayMCP**: never calls resources/list or prompts/list (1582 sessions) — resources/prompts invisible
- **claude-ai**: never calls resources/list or prompts/list (26 sessions) — resources/prompts invisible
- **mcp**: never calls resources/list or prompts/list (96 sessions) — resources/prompts invisible
- **mcp-gateway**: never calls resources/list or prompts/list (166 sessions) — resources/prompts invisible
- **mcp-remote-fallback-test**: never calls resources/list or prompts/list (41 sessions) — resources/prompts invisible
- **openai-mcp**: never calls resources/list or prompts/list (14 sessions) — resources/prompts invisible
- **sheet-add-in**: never calls resources/list or prompts/list (11 sessions) — resources/prompts invisible
- **Baseline validation**: mcp-baseline-full achieved 100% on all 7 method types across 50 sessions
