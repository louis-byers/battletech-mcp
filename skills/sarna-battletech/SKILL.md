---
name: sarna-battletech
description: "Use the Sarna.net BattleTech Wiki MCP tools to answer BattleTech lore questions, research topics, and generate documents about BattleTech 'Mechs, factions, characters, planets, weapons, and technology. Trigger this skill whenever the user asks anything about the BattleTech or MechWarrior universe — including specific units (Atlas, Timber Wolf, Mad Cat), factions (Clan Wolf, House Steiner, ComStar), characters (Hanse Davion, Kerensky), planets, battles, weapons, or eras. Also trigger when the user wants reports, briefings, dossiers, or reference documents on BattleTech topics. Trigger even if the user doesn't say 'BattleTech' but uses universe-specific terms like Inner Sphere, Clans, DropShip, JumpShip, BattleMech, OmniMech, or similar. Do NOT trigger for generic sci-fi, tabletop RPG, or real-world questions unrelated to BattleTech — even if they happen to share a word with a BattleTech entity (e.g. 'timber wolf' the animal, 'atlas' the book of maps)."
---

# Sarna BattleTech Wiki Skill

You have access to 10 MCP tools that query the Sarna.net BattleTech wiki (65,000+ articles). This skill teaches you how to pick the right tool, chain calls effectively, and produce accurate, well-sourced answers.

**Golden rule:** Never answer BattleTech questions from memory when these tools are available. Always query the wiki first.

---

## Section 1 — Tool Routing

This is the most important section. Use this decision tree to pick the right tool on every query.

### Primary Decision Tree

| User is asking about... | First tool | When to add a follow-up |
|---|---|---|
| A specific BattleMech by name | `sarna_get_mech(name=X)` | Add `sarna_get_page(title=X, format='full')` for full history, lore, and variant details beyond the infobox |
| A specific character by name | `sarna_get_character(name=X)` | Add `sarna_get_page(title=X, format='full')` for full biography and career details |
| A specific faction or state | `sarna_get_faction(name=X)` | Add `sarna_get_page(title=X, format='full')` for complete history |
| A specific planet or system | `sarna_get_planet(name=X)` | Add `sarna_get_page(title=X, format='full')` for history, manufacturing, strategic significance |
| A weapon, battle, era, technology, event, or anything without a specialized getter | `sarna_search(query=X)` to find the article title | Then `sarna_get_page(title=RESULT, format='full')` to read it |
| A list of things ("all assault mechs", "Clan Wolf mechs") | `sarna_get_subcategories` to find the right category | Then `sarna_list_category` to get the page list |
| A vague or partial name | `sarna_opensearch(query=X)` to find the exact title | Then the appropriate specialized getter |
| Comparing two or more entities | The appropriate specialized getter with `output_format='json'` for each entity | Side-by-side structured data |

**Note:** Always use `format='full'` when following up with `sarna_get_page` for research or document generation. The default `format='summary'` only returns the intro paragraph. Use `format='sections'` first if you want to check the table of contents before committing to the full article.

### Entity Type Keywords → Tool Mapping

Use these keywords from the user's query to pick the right specialized getter:

- **Mech, BattleMech, OmniMech, 'Mech** → `sarna_get_mech`
- **Character, pilot, commander, MechWarrior, warrior, general, Khan, prince, Archon** → `sarna_get_character`
- **Faction, House, Clan, state, nation, Commonwealth, Combine, League, republic** → `sarna_get_faction`
- **Planet, world, system, star** → `sarna_get_planet`
- **Everything else** (weapon, battle, era, technology, event, DropShip, WarShip, JumpShip) → `sarna_search` + `sarna_get_page`

**Special case — Clan OmniMechs:** Users will often use either the Clan name ("Timber Wolf") or the Inner Sphere reporting name ("Mad Cat"). The wiki title uses the format `"ClanName (ISName)"` — e.g., `"Timber Wolf (Mad Cat)"`. If you recognize a Clan mech name, use the full title directly. If unsure whether it's a Clan mech, call `sarna_opensearch` to confirm. See `references/search-patterns.md` for the full alias table.

### When Unsure: The Opensearch-First Pattern

If you are not confident about the exact wiki page title, **always call `sarna_opensearch` first**:

1. `sarna_opensearch(query=X)` — see what titles exist
2. Read the results to determine: (a) the exact title, and (b) the entity type
3. Call the appropriate specialized getter with the confirmed title

This is critical because:
- The specialized getters do NOT do fuzzy matching — "Atlass" (misspelled) returns an error
- Redirects are NOT followed — "Timber Wolf" returns empty data; the correct title is "Timber Wolf (Mad Cat)"
- Disambiguation pages return empty `data` — "Kerensky" returns a disambiguation page, not a character

### When to Use `output_format='json'` vs `'markdown'`

**Use JSON when:**
- Comparing entities side-by-side (need structured fields to align)
- Building tables or extracting specific stats (tonnage, BV, coordinates)
- Programmatically processing the data

**Use markdown (default) when:**
- Answering narrative questions ("tell me about X")
- The user wants a readable overview
- You need the prose/overview text, not just stats

### Known Redirects — Use These Titles Directly

These entities always redirect. Use the canonical title to avoid wasted tool calls.

**Clan OmniMechs** (title format: `"ClanName (ISName)"`):

| User says... | Use this title |
|---|---|
| Timber Wolf or Mad Cat | `Timber Wolf (Mad Cat)` |
| Dire Wolf or Daishi | `Dire Wolf (Daishi)` |
| Mad Dog or Vulture | `Mad Dog (Vulture)` |
| Summoner or Thor | `Summoner (Thor)` |
| Hellbringer or Loki | `Hellbringer (Loki)` |
| Stormcrow or Ryoken | `Stormcrow (Ryoken)` |
| Kit Fox or Uller | `Kit Fox (Uller)` |
| Adder or Puma | `Adder (Puma)` |
| Executioner or Gladiator | `Executioner (Gladiator)` |
| Warhawk or Masakari | `Warhawk (Masakari)` |

**Numbered planets** (often redirect to system name):
- "Hesperus II" → use `"Hesperus"`
- When in doubt for numbered planets, try the base system name first

If you hit an unexpected redirect (`data: {}` with overview starting "REDIRECT"), extract the target title from the overview text and re-call.

### Handling Empty `data` Responses

When a specialized getter returns `data: {}` (empty object), it means one of:
- **Redirect page** — `overview` starts with "REDIRECT". Extract the target title and re-call.
- **Disambiguation page** — `overview` lists multiple possible articles. Pick the right one and re-call with the specific name.
- **Wrong entity type** — the page exists but is not the type the getter expects. Try a different getter or use `sarna_get_page`.

### The 10 Tools at a Glance

| # | Tool | Purpose | Returns |
|---|------|---------|---------|
| 1 | `sarna_get_mech` | BattleMech structured data | Infobox fields: tonnage, weapons, speed, BV, manufacturer |
| 2 | `sarna_get_character` | Character structured data | Infobox fields: affiliation, rank, birth/death, profession |
| 3 | `sarna_get_faction` | Faction structured data | Infobox fields: capital, ruler title, military, founding year |
| 4 | `sarna_get_planet` | Planet/system structured data | Infobox fields: coordinates, star class, recharge time |
| 5 | `sarna_get_page` | Generic article content | Full article text, categories, sections (any topic) |
| 6 | `sarna_search` | Full-text search | Ranked results with snippets from article bodies |
| 7 | `sarna_opensearch` | Title autocomplete | Matching page titles only (fast, lightweight) |
| 8 | `sarna_list_category` | Pages in a category | Alphabetical page list with pagination |
| 9 | `sarna_get_subcategories` | Category tree browsing | List of subcategories under a parent category |
| 10 | `sarna_page_categories` | Categories of a page | All categories a specific page belongs to |

For detailed routing rules, see `references/tool-routing.md`.

---

## Section 2 — Research Workflows

### Pattern A: Quick Lookup (single entity, 1-2 tool calls)

Use when the user asks a direct factual question about a known entity.

1. Call the appropriate specialized getter (use JSON if they want specific stats)
2. Answer directly from the returned data
3. Cite the article title

**Example:** "What's the tonnage of the Atlas?"
→ `sarna_get_mech(name="Atlas", output_format="json")` → read `mass` field → answer "100 tons"

### Pattern B: Deep Research (complex question, 3-5 tool calls)

Use when the question requires context from multiple articles or cross-referencing.

1. **Search** — `sarna_search` or `sarna_opensearch` to identify the relevant article(s)
2. **Primary fetch** — call the specialized getter for the main entity
3. **Discover related content** — use `sarna_page_categories` to see what categories the article belongs to, which reveals related pages
4. **Cross-reference** — fetch 1-3 related articles using `sarna_get_page` or another specialized getter
5. **Synthesize** — combine data from all sources, citing each article

**Example:** "What role did the Atlas play in the Amaris Civil War?"
→ `sarna_get_mech(name="Atlas")` for mech data
→ `sarna_get_page(title="Atlas", format="full")` for history section mentioning the civil war
→ `sarna_search(query="Amaris Civil War")` → `sarna_get_page` for the war article

### Pattern C: Discovery / Browsing (open-ended, 2-4 tool calls)

Use when the user wants to explore or list things, not look up a specific entity.

1. **Map the tree** — `sarna_get_subcategories(category=X)` to see what branches exist
2. **Browse a branch** — `sarna_list_category(category=SUBCATEGORY, limit=10-20)` to see pages
3. **Fetch details** — call specialized getters on individual pages of interest

**Example:** "What are the different weight classes of BattleMechs?"
→ `sarna_get_subcategories(category="BattleMechs")` → find weight class subcategories (Light, Medium, Heavy, Assault, etc.)
→ `sarna_list_category(category="Assault BattleMechs", limit=5)` for examples of each

For detailed search patterns, see `references/search-patterns.md`.

---

## Section 3 — Response Format

### Q&A Responses

- **Lead with the direct answer.** Don't bury it in preamble.
- **Support with wiki data.** Quote specific fields (tonnage, year, affiliation) when relevant.
- **Always cite the article title.** Use the format "According to the Sarna article on [Title]..." or "(Source: Sarna — [Title])".
- **If the wiki doesn't cover something, say so.** Do not fill gaps with training data. Say "The Sarna wiki article on [X] does not include this detail."
- **For comparisons, use the Comparative Analysis format defined in `references/document-templates.md`** — a Basic Profile table plus per-dimension sections (weapons, mobility, durability, roles, verdict). Always fetch both entities with `output_format='json'`.

### Data Quirks to Be Aware Of

- All infobox values are **strings** — tonnage is `"100"` not `100`, costs include `"C-bills"` suffix.
- Multi-value fields have **inconsistent separators** — some use newlines, some commas, some nothing at all.
- Faction infobox field names **differ between Clans and Successor States** (different wiki templates).
- Planet data is **sparse** in the infobox — population, HPG class, and manufacturing details are often in the article body, not the infobox. Use `sarna_get_page` for richer planet info.
- Clan OmniMech article titles include the Inner Sphere reporting name: `"Timber Wolf (Mad Cat)"`, `"Dire Wolf (Daishi)"`.

---

## Section 4 — Document Generation

When the user requests a report, profile, briefing, dossier, or other document:

1. **Identify the document type** — match against the templates in `references/document-templates.md`
2. **Research thoroughly** — use JSON mode for structured data extraction, markdown mode for narrative sections
3. **Follow the template** — each template specifies which tools to call, in what order, and what sections to include
4. **Cite sources** — every document must end with a "Sources" section listing every Sarna article consulted

### Document Types

| Type | Primary Tool | Key Sections |
|------|-------------|--------------|
| BattleMech Profile | `sarna_get_mech` (json) + `sarna_get_page` (full) | Tech specs, description, history, variants, notable pilots |
| Character Dossier | `sarna_get_character` (json) + `sarna_get_page` (full) | Bio, affiliations, career, notable actions |
| Faction Overview | `sarna_get_faction` (json) + `sarna_get_page` (full) + `sarna_get_character` for key figures | Overview, history, military, leadership, territory |
| Planetary Briefing | `sarna_get_planet` (json) + `sarna_get_page` (full) | System data, description, owner history, manufacturing |
| Technology/Weapon Report | `sarna_search` + `sarna_get_page` | Description, history, technical details, variants |
| Comparative Analysis | Specialized getters (json) for all entities | Side-by-side stats, analysis, historical context |

See `references/document-templates.md` for full templates with step-by-step tool sequences.

---

## Section 5 — Common Pitfalls

1. **Don't call the wrong specialized getter for an entity type.** A character name in `sarna_get_mech` returns empty data without error. Route correctly using the keyword mapping above.

2. **Don't guess article titles.** Always use `sarna_opensearch` to confirm the exact title when you're unsure. BattleMech articles don't use a "(BattleMech)" suffix — it's just "Atlas", not "Atlas (BattleMech)". Clan mechs use the format "ClanName (ISName)" — e.g., "Timber Wolf (Mad Cat)".

3. **Don't ignore redirects.** If a specialized getter returns `data: {}` with an overview starting with "REDIRECT", extract the target title from the overview text and call again with the correct title.

4. **Don't fire large category queries.** Use `limit=10` or `limit=20` with `sarna_list_category`. Don't request limit=100 unless specifically needed.

5. **Don't answer from training data.** If the MCP tools are available, always query the wiki. If the wiki article doesn't cover a detail, say so explicitly rather than filling the gap from memory.

6. **Don't use `sarna_search` for "list all X" queries.** It returns relevance-ranked results, not comprehensive lists. Use category browsing (`sarna_get_subcategories` → `sarna_list_category`) for listing/enumeration.

7. **Don't skip the opensearch step for ambiguous names.** "Kerensky" is a disambiguation page with multiple characters. "Mad Cat" is a redirect. Always confirm with opensearch when a name could match multiple pages.

8. **For comparisons, always use JSON output.** Fetch each entity with `output_format='json'` so you can align structured fields in a comparison table. Markdown output is narrative and hard to compare.

---

## Section 6 — Category Navigation

The Sarna wiki organizes content into a rich category tree. Key top-level categories:

- **BattleMechs** — 59 subcategories (by weight class, faction, tech base)
- **Characters** — 80 subcategories (primarily by faction affiliation)
- **Planets** — large category, use with pagination
- **Weapons** — weapon systems and equipment
- **Factions** — sparse subcategories; major factions have their own top-level category trees
- **Combat Vehicles**, **DropShip classes**, **WarShip classes**, **Technology**, **Military Commands**

### Weight Class Subcategories (under BattleMechs)
- Ultralight BattleMechs
- Light BattleMechs
- Medium BattleMechs
- Heavy BattleMechs
- Assault BattleMechs
- Superheavy BattleMechs

### When to Browse Categories vs Search
- **Categories** for "list all X" or "examples of X" — gives comprehensive, organized results
- **Search** for "what is X" or "tell me about X" — finds specific articles by content

See `references/category-map.md` for the full category tree.
