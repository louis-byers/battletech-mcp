# Sarna BattleTech MCP Server — Claude Code Task Plan

## Project Overview

Build an MCP (Model Context Protocol) server that wraps the **Sarna.net MediaWiki API** (`https://www.sarna.net/wiki/api.php`), enabling Claude and other LLM clients to query the full BattleTech wiki — 65,000+ articles covering BattleMechs, factions, planets, characters, technology, lore, and more.

**Stack:** Python 3.14 / FastMCP / httpx / mwparserfromhell
**Data Source:** Sarna.net MediaWiki API (no scraping, no auth required for reads)
**Server Name:** `sarna_mcp`
**Transport:** stdio (default), sse, or streamable-http — configurable via `--transport` flag

---

## Quick Reference: Key MediaWiki API Endpoints

| Endpoint | Use Case | Status |
|----------|----------|--------|
| `action=query&list=search&srsearch=...` | Full-text search | ✅ Tested |
| `action=opensearch&search=...` | Autocomplete / title matching | ✅ Tested |
| `action=parse&page=...&prop=text\|categories` | Rendered HTML of a page | ✅ Tested |
| `action=parse&page=...&prop=wikitext` | Raw wikitext (for infobox parsing) | ✅ Tested |
| `action=parse&page=...&prop=sections` | Section list for a page | Should work |
| `action=query&list=categorymembers&cmtitle=Category:...` | Pages in a category | ✅ Tested |
| `action=query&prop=categories&titles=...` | Categories of a page | Should work |
| `action=query&prop=links&titles=...` | Outgoing links from a page | Should work |
| `action=query&meta=siteinfo&siprop=general` | Wiki version/config info | ✅ Tested |
| ~~`action=query&prop=extracts`~~ | ~~Page summary~~ | ❌ Not available |
| ~~`action=paraminfo`~~ | ~~API module info~~ | ❌ Crashes |

---

## Key Python Libraries

| Library | Purpose |
|---------|---------|
| `mcp[cli]` | FastMCP framework — server, tool registration, stdio transport |
| `httpx` | Async HTTP client for MediaWiki API calls |
| `mwparserfromhell` | Parse wikitext templates, infoboxes, sections, links |
| `pydantic` | Input validation via `BaseModel` + `Field()` (bundled with MCP SDK) |

---

## Skills

This repo contains both the Sarna MCP server and a Claude Code skill for using it.

- MCP server: `src/`
- Skill: `skills/sarna-battletech/` (symlinked from `.claude/skills/sarna-battletech`)
- Skill development workspace: `skills/workspace/` (gitignored)

When working on the skill, always read `skills/sarna-battletech/SKILL.md` first.

---

## Lambda Deployment

The server can be deployed to AWS Lambda behind API Gateway, secured with API keys.

- **Entry point:** `src/sarna_mcp/lambda_handler.py` — wraps the FastMCP ASGI app with Mangum
- **Terraform config:** `terraform/` — Lambda function, API Gateway (REST), usage plan, custom domain
- **Build script:** `scripts/build_lambda.sh` — packages into `dist/lambda.zip`
- **Full instructions:** `docs/lambda-deploy.md`

API keys are managed in the AWS Console and attached to the Terraform-managed usage plan.