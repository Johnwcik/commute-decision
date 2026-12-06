# Installation guide for AI agents (Cline etc.)

This is a zero-dependency Python MCP server (stdio). No API keys, no network access, no virtual environment needed.

## Steps

1. Clone the repository to a permanent location:
   git clone https://github.com/Johnwcik/commute-decision.git
2. Verify Python 3.8+ is available: python --version
3. Run the unit tests (optional but recommended):
   cd commute-decision && python -m unittest test_server -v
4. Add to the MCP client configuration (replace with the absolute clone path):

{
  "mcpServers": {
    "commute-decision": {
      "command": "python",
      "args": ["<ABSOLUTE_PATH>/server.py"],
      "env": {}
    }
  }
}

5. Restart/reload the MCP client. The server exposes commute_decision, weather_summary via tools/list.

## Troubleshooting

- On Windows the Python launcher may be "py" instead of "python"; use whichever resolves to Python 3.8+.
- The server speaks newline-delimited JSON-RPC 2.0 over stdin/stdout (MCP protocol 2024-11-05). It must NOT be run as an HTTP server.
- No dependencies to install. If pip install is attempted, there is no requirements.txt by design.
