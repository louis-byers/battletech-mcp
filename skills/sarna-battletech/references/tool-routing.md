# Tool Routing — Quick Reference

## Decision Tree

| If the user asks about... | First call | Then if needed |
|---|---|---|
| A specific BattleMech by name | `sarna_get_mech(name=X)` | `sarna_get_page(title=X, format='full')` for full history, variants, notable pilots |
| Comparing two BattleMechs | `sarna_get_mech(name=X, output_format='json')` for each | — (compare structured fields directly) |
| A specific character by name | `sarna_get_character(name=X)` | `sarna_get_page(title=X, format='full')` for full bio and career |
| Comparing two characters | `sarna_get_character(name=X, output_format='json')` for each | — |
| A specific faction or state | `sarna_get_faction(name=X)` | `sarna_get_page(title=X, format='full')` for complete history |
| Comparing two factions | `sarna_get_faction(name=X, output_format='json')` for each | — |
| A specific planet or system | `sarna_get_planet(name=X)` | `sarna_get_page(title=X, format='full')` for owner history, manufacturing |
| Comparing two planets | `sarna_get_planet(name=X, output_format='json')` for each | — |
| A weapon or equipment type | `sarna_opensearch(query=X)` to confirm title | `sarna_get_page(title=RESULT, format='full')` to read the article |
| A battle or historical event | `sarna_search(query=X)` | `sarna_get_page(title=RESULT, format='full')` |
| An era or time period | `sarna_search(query=X)` | `sarna_get_page(title=RESULT, format='full')` |
| Technology or engineering concept | `sarna_search(query=X)` | `sarna_get_page(title=RESULT, format='full')` |
| DropShip, JumpShip, WarShip class | `sarna_opensearch(query=X)` to confirm title | `sarna_get_page(title=RESULT, format='full')` |
| A list ("all assault mechs") | `sarna_get_subcategories(category=X)` | `sarna_list_category(category=SUBCATEGORY, limit=20)` |
| "What categories does X belong to?" | `sarna_page_categories(title=X)` | `sarna_list_category` on interesting categories |
| A vague or partial name | `sarna_opensearch(query=X)` | Appropriate specialized getter with confirmed title |

---

## Entity Keyword → Tool Mapping

Scan the user's query for these keywords to pick the right specialized getter:

| Keywords in query | Tool |
|---|---|
| Mech, BattleMech, OmniMech, 'Mech, LAM, IndustrialMech | `sarna_get_mech` |
| character, pilot, commander, MechWarrior, warrior, general, Khan, prince, Archon, colonel, captain, Elemental (person) | `sarna_get_character` |
| faction, House, Clan, state, nation, Commonwealth, Combine, League, republic, Confederation, alliance, empire | `sarna_get_faction` |
| planet, world, system, star, moon | `sarna_get_planet` |
| weapon, laser, PPC, autocannon, missile, LRM, SRM, Gauss, battle, war, era, technology, DropShip, JumpShip, WarShip | `sarna_search` → `sarna_get_page` |

If no keyword matches, default to `sarna_opensearch` → inspect results → pick the right getter.

### Clan OmniMech Titles

Clan OmniMech wiki articles use the format `"ClanName (ISName)"`. Use the canonical title directly to avoid redirects:

| User says | Use this title |
|---|---|
| Timber Wolf / Mad Cat | `Timber Wolf (Mad Cat)` |
| Dire Wolf / Daishi | `Dire Wolf (Daishi)` |
| Mad Dog / Vulture | `Mad Dog (Vulture)` |
| Summoner / Thor | `Summoner (Thor)` |
| Hellbringer / Loki | `Hellbringer (Loki)` |
| Stormcrow / Ryoken | `Stormcrow (Ryoken)` |
| Kit Fox / Uller | `Kit Fox (Uller)` |
| Adder / Puma | `Adder (Puma)` |
| Executioner / Gladiator | `Executioner (Gladiator)` |
| Warhawk / Masakari | `Warhawk (Masakari)` |

### Numbered Planet Redirects

Numbered planets often redirect to the system page. Try the base name first:
- "Hesperus II" → use `"Hesperus"`

---

## "Not Sure Which Tool?" Fallback Flow

```
1. sarna_opensearch(query=USER_TERM)
   ↓
2. Read the returned titles:
   - Title contains "(BattleMech)" or is a known mech name → sarna_get_mech
   - Title matches a character name → sarna_get_character
   - Title matches a faction/state name → sarna_get_faction
   - Title contains "(system)" or is a planet name → sarna_get_planet
   - Anything else → sarna_get_page
   ↓
3. If opensearch returns 0 results:
   → Try sarna_search(query=USER_TERM) for full-text matching
   → If still 0 results, try rephrasing or category browsing
```

---

## Search Tool Selection

| Scenario | Use this tool |
|---|---|
| Know the exact name, need to confirm the title | `sarna_opensearch` |
| Have a partial or uncertain name | `sarna_opensearch` |
| Searching by concept or description | `sarna_search` |
| Looking for articles that mention a topic | `sarna_search` |
| Need to find all pages in a category | `sarna_list_category` (NOT search) |
| Want to explore what subcategories exist | `sarna_get_subcategories` |

---

## Output Format Selection

| Scenario | Use `output_format=` |
|---|---|
| Narrative answer, overview, "tell me about" | `'markdown'` (default) |
| Comparison between entities | `'json'` |
| Building a table or data summary | `'json'` |
| Extracting specific stats (tonnage, BV, coords) | `'json'` |
| Document generation — stats section | `'json'` |
| Document generation — history/lore section | `'markdown'` |

---

## `sarna_get_page` Format Selection

| Scenario | Use `format=` |
|---|---|
| Quick overview or first look at an article | `'summary'` (default) |
| Need the table of contents before committing | `'sections'` |
| Need full article text for lore/history | `'full'` |

---

## Error Recovery

| Symptom | Cause | Fix |
|---|---|---|
| `data: {}` with overview starting "REDIRECT" | Redirect page | Extract target title from overview, re-call with that title |
| `data: {}` with overview listing "may refer to" | Disambiguation page | Read the list, pick the specific entry, re-call |
| `data: {}` with normal overview text | Wrong getter for entity type | Try a different specialized getter or use `sarna_get_page` |
| Error string mentioning "not found" | Page doesn't exist | Use `sarna_opensearch` to find the correct title |
| Error string mentioning "missingtitle" | Page doesn't exist | Use `sarna_opensearch` or `sarna_search` |
