# Sarna BattleTech MCP Server

An [MCP (Model Context Protocol)](https://modelcontextprotocol.io/) server that gives Claude and other LLM clients direct access to the **[Sarna.net](https://www.sarna.net/) BattleTech wiki**: 65,000+ articles covering BattleMechs, factions, planets, characters, technology, lore, and more.

All data is fetched live from the Sarna.net MediaWiki API. No scraping, no authentication required for reads.

---

## Installation

**Requirements:** Python 3.13+

```bash
# Clone the repo
git clone https://github.com/your-org/battletech-mcp.git
cd battletech-mcp

# Install pinned dependencies + the package (editable)
pip install -r requirements-dev.lock
pip install --no-deps -e .

# Or with uv
uv sync
```

---

## Skill Installation (Claude Code)

The BattleTech skill teaches Claude Code how to use the MCP tools effectively, routing queries to the right tool, chaining calls, and citing sources.

**Requires:** The MCP server must already be configured (local, Docker, or Lambda).

### From source (if you cloned the repo)

```bash
# macOS / Linux
mkdir -p ~/.claude/skills
cp -r skills/sarna-battletech ~/.claude/skills/
```

```powershell
# Windows (PowerShell)
$dest = "$env:USERPROFILE\.claude\skills"
New-Item -ItemType Directory -Force -Path $dest | Out-Null
Copy-Item -Recurse -Force skills\sarna-battletech $dest
```

### From the latest release

```bash
# macOS / Linux
curl -L https://github.com/louis-byers/battletech-mcp/releases/latest/download/sarna-battletech-skill.zip | \
  unzip -o -d ~/.claude/skills -
```

```powershell
# Windows (PowerShell)
$dest = "$env:USERPROFILE\.claude\skills"
New-Item -ItemType Directory -Force -Path $dest | Out-Null
Invoke-WebRequest -Uri "https://github.com/louis-byers/battletech-mcp/releases/latest/download/sarna-battletech-skill.zip" `
  -OutFile "$env:TEMP\sarna-battletech-skill.zip"
Expand-Archive -Path "$env:TEMP\sarna-battletech-skill.zip" -DestinationPath $dest -Force
Remove-Item "$env:TEMP\sarna-battletech-skill.zip"
```

After installing, restart Claude Code. The skill activates automatically on BattleTech queries.

---

## Running the Server

```bash
# Start with stdio transport (for Claude Desktop / Claude Code)
python -m sarna_mcp

# With verbose logging to stderr
python -m sarna_mcp --verbose

# With full debug logging
python -m sarna_mcp --debug
```

---

## Docker

Build the image:

```bash
docker build -t sarna_mcp .
```

Run standalone to verify it starts:

```bash
docker run -i --rm sarna_mcp
```

`-i` keeps stdin open (required for the MCP stdio transport); `--rm` removes the container when it exits.

---

## Claude Code Configuration

The repo ships two example `.mcp.json` files. Copy the one matching your setup to activate it:

```bash
# Python (run after: pip install -e .)
cp .mcp.json.python-example .mcp.json

# Docker (run after: docker build -t sarna_mcp .)
cp .mcp.json.docker-example .mcp.json

# Lambda (fill in your API Gateway URL and API key)
cp .mcp.json.lambda-example .mcp.json
```

---

## Claude Desktop Configuration

Add the following to your Claude Desktop config file:

**macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`
**Windows:** `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "sarna": {
      "command": "python",
      "args": ["-m", "sarna_mcp"]
    }
  }
}
```

If you installed via `uv`, use:

```json
{
  "mcpServers": {
    "sarna": {
      "command": "uv",
      "args": ["run", "--project", "/path/to/battletech-mcp", "python", "-m", "sarna_mcp"]
    }
  }
}
```

If you prefer Docker (build the image first with `docker build -t sarna_mcp .`):

```json
{
  "mcpServers": {
    "sarna": {
      "command": "docker",
      "args": ["run", "-i", "--rm", "sarna_mcp"]
    }
  }
}
```

---

## Available Tools

| Tool | Description |
|------|-------------|
| `sarna_search` | Full-text search across all 65,000+ wiki articles. Returns relevance-ranked results with excerpts. |
| `sarna_opensearch` | Autocomplete-style title search. Fast way to confirm exact page titles or discover variants. |
| `sarna_get_page` | Retrieve any wiki article. Supports `summary`, `full`, and `sections` formats. |
| `sarna_get_mech` | Structured BattleMech data: tonnage, class, armament, engine, armor, battle value, manufacturer, overview. |
| `sarna_get_planet` | Structured planet/star-system data: coordinates, star type, affiliation, population, HPG class, industries. |
| `sarna_get_faction` | Structured faction/state data: founding year, capital world, ruler, military branch, overview. |
| `sarna_get_character` | Structured character data: affiliation, rank, birth/death, associated units, biography. |
| `sarna_list_category` | List pages in a wiki category (paginated). |
| `sarna_get_subcategories` | List immediate subcategories of a wiki category. |
| `sarna_page_categories` | List all categories a given page belongs to. |

All tools accept an `output_format` parameter: `"markdown"` (default, human-readable) or `"json"` (structured, for programmatic use).

### Key Categories

`BattleMechs` · `Planets` · `Characters` · `Factions` · `Weapons` · `Combat Vehicles` · `DropShip classes` · `WarShip classes` · `Technology` · `Military Commands`

---

## Example Conversations

### Looking up a BattleMech

> **User:** Tell me about the Atlas BattleMech.
>
> **Claude** calls `sarna_get_mech("Atlas")` →
> Returns: 100-ton Assault Mech, IS tech base, 330 XL Engine, 19 tons of armor, AC/20 + LRM-20 + SRM-6 × 2 + 4 Medium Lasers, BV 2.0: 1,897. Built by Defiance Industries on Hesperus II since 2755.

### Searching for lore

> **User:** What happened during the Battle of Tukayyid?
>
> **Claude** calls `sarna_search("Battle of Tukayyid")` →
> Finds the article, then calls `sarna_get_page("Battle of Tukayyid", format="full")` →
> Returns the full account of the 3052 battle where the ComStar Com Guards halted the Clan invasion.

### Exploring a faction

> **User:** What's the capital of the Draconis Combine and who rules it?
>
> **Claude** calls `sarna_get_faction("Draconis Combine")` →
> Returns: Capital: Luthien, Ruler: Coordinator of the Draconis Combine, Government: Feudal Dictatorship, Military: Draconis Combine Mustered Soldiery (DCMS).

### Browsing by category

> **User:** List some Clan BattleMechs for me.
>
> **Claude** calls `sarna_get_subcategories("BattleMechs")` to find `Clan BattleMechs`,
> then `sarna_list_category("Clan BattleMechs", limit=20)` →
> Returns: Timber Wolf, Summoner, Dire Wolf, Warhawk, Nova Cat, Mad Dog, ...

### Planet details

> **User:** Where is Hesperus II and who controls it?
>
> **Claude** calls `sarna_get_planet("Hesperus II")` →
> Returns: X/Y coordinates, Lyran Commonwealth affiliation, manufacturing center for BattleMechs (Defiance Industries), HPG class A, population data.

---

## Deploy to AWS Lambda

The server can optionally run on AWS Lambda behind API Gateway with API key authentication.

```
Client (Claude, curl, etc.)
  │
  │  x-api-key header required
  ▼
API Gateway (REST API)
  │
  ▼
Lambda (Python 3.13, Mangum ASGI adapter)
  │
  ▼
FastMCP ASGI app  (same server.py + tools as local)
  │
  ▼
Sarna.net MediaWiki API  (public, no auth)
```

### Quick Start

```bash
# 1. Build the Lambda package
bash scripts/build_lambda.sh

# 2. Deploy with Terraform
cd terraform
terraform init
terraform apply

# 3. Create an API key in the AWS Console and attach it to the usage plan
terraform output usage_plan_id

# 4. Smoke test
bash scripts/smoke_test_lambda.sh <api_url> <api_key>
```

For full instructions see [docs/lambda-deploy.md](docs/lambda-deploy.md).

### Claude Code Configuration (Lambda)

```bash
cp .mcp.json.lambda-example .mcp.json
# Then edit .mcp.json to fill in your API Gateway URL and API key
```

---

## Rate Limiting

The server enforces a **1-request-per-second** rate limit to be a respectful client of Sarna's servers. All requests are read-only and unauthenticated. Please don't modify the rate limit. Sarna is a volunteer-run fan wiki and the community depends on it.

If you run many queries in a session, the built-in throttling ensures you stay well within acceptable usage.

---

## Architecture

- **Transport:** stdio (MCP standard, compatible with Claude Desktop and Claude Code)
- **HTTP client:** `httpx.AsyncClient` managed via FastMCP lifespan (single shared connection)
- **Wiki API:** Sarna.net MediaWiki API (`https://www.sarna.net/wiki/api.php`)
- **Wikitext parsing:** `mwparserfromhell` for infobox and section extraction
- **Framework:** [FastMCP](https://github.com/jlowin/fastmcp) with Pydantic input validation

```
src/sarna_mcp/
├── server.py          # FastMCP instance + lifespan (HTTP client management)
├── __main__.py        # Entry point (CLI flags, logging setup)
├── api/
│   ├── client.py      # MediaWikiClient (async, rate-limited)
│   └── types.py       # Pydantic response models
├── tools/
│   ├── search.py      # sarna_search, sarna_get_page, sarna_opensearch
│   ├── mech.py        # sarna_get_mech
│   ├── planet.py      # sarna_get_planet
│   ├── faction.py     # sarna_get_faction
│   ├── character.py   # sarna_get_character
│   └── category.py    # sarna_list_category, sarna_get_subcategories, sarna_page_categories
└── utils/
    ├── parser.py       # mwparserfromhell helpers (infobox, sections, see also)
    ├── formatter.py    # Output formatting (markdown / json)
    └── html_to_text.py # HTML → plain text conversion
```

---

## Development

```bash
# Run tests (after installing per the Installation section above)
pytest

# Regenerate lock files after editing pyproject.toml
bash scripts/lock.sh

# Manual smoke test (requires network)
python scripts/test_client.py
```

All logging goes to **stderr**; stdout is reserved for the MCP stdio protocol.
