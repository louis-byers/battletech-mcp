# Search Patterns Reference

## sarna_search vs sarna_opensearch

| Feature | `sarna_search` | `sarna_opensearch` |
|---|---|---|
| Matches against | Full article text (body content) | Page titles only |
| Returns | Title, snippet, word count, page ID | Titles only |
| Ranking | Relevance-ranked by content match | Alphabetical / prefix match |
| Best for | Conceptual queries, topic discovery | Exact name lookup, title confirmation |
| Speed | Slower (searches article bodies) | Faster (title index only) |
| Handles aliases | Yes — ranks substantive article higher than redirects | Yes — shows both the redirect and the target |
| Max results | 1–50 (default 10) | 1–20 (default 10) |

### Use `sarna_opensearch` when:
- You have a name and need to confirm the exact wiki title
- You want autocomplete-style suggestions ("what starts with Atlas?")
- You need to disambiguate (see all pages matching a name)
- Speed matters — it's lighter and faster

### Use `sarna_search` when:
- You're searching by concept or description, not a specific name
- You need context snippets to evaluate which result is relevant
- You're looking for articles that discuss a topic (e.g., "Battle of Tukayyid")
- The user's query is descriptive rather than a proper noun

### Use NEITHER (category browsing) when:
- The user wants a list ("all assault mechs", "Clan Wolf units")
- You need comprehensive results, not relevance-ranked
- You're filtering by classification (weight class, faction, tech base)

---

## Effective Query Patterns

### BattleMechs
- Use the Clan name OR Inner Sphere reporting name — both work
- `sarna_opensearch("Timber Wolf")` → finds "Timber Wolf (Mad Cat)"
- `sarna_opensearch("Mad Cat")` → finds "Mad Cat" (redirect) and "Timber Wolf (Mad Cat)"
- For variants: search "Atlas II", "Mad Cat Mk II" — variants have separate articles

### Characters
- Use full name for best results: "Hanse Davion", "Natasha Kerensky"
- Surname alone may hit disambiguation: "Kerensky" → disambiguation page listing 7+ Kerenskys
- Titles/ranks don't help: search "Archon Katrina Steiner" as "Katrina Steiner"

### Factions
- Use the full formal name: "Lyran Commonwealth", "Clan Wolf", "Free Worlds League"
- Short forms work via opensearch: "FWL" may not match, but "Free Worlds" will
- Clan names are straightforward: "Clan Jade Falcon", "Clan Ghost Bear"

### Planets
- Use the system/planet name: "Terra", "Luthien", "Tharkad"
- Numbered planets (e.g., "Hesperus II") may redirect to the system page ("Hesperus")
- If a redirect is returned, re-call with the base system name

### Weapons & Technology
- Abbreviations often have their own pages: "PPC", "LRM", "SRM", "AC/20"
- Full names also work: "Particle Projector Cannon"
- opensearch is best for finding the main article on a weapon

### Battles & Events
- Use `sarna_search` — battles are found by content, not always by exact title
- Common patterns: "Battle of Tukayyid", "Amaris Civil War", "Clan Invasion"
- Era names: "Age of War", "Succession Wars", "Jihad", "Dark Age"

---

## Common BattleTech Aliases

Many entities have multiple names. The wiki handles this via redirect pages.

### Clan OmniMech Naming Convention
Article titles use: `"ClanName (InnerSphereName)"`

| Inner Sphere Name | Clan Name | Wiki Title |
|---|---|---|
| Mad Cat | Timber Wolf | Timber Wolf (Mad Cat) |
| Daishi | Dire Wolf | Dire Wolf (Daishi) |
| Vulture | Mad Dog | Mad Dog (Vulture) |
| Thor | Summoner | Summoner (Thor) |
| Loki | Hellbringer | Hellbringer (Loki) |
| Ryoken | Stormcrow | Stormcrow (Ryoken) |
| Uller | Kit Fox | Kit Fox (Uller) |
| Puma | Adder | Adder (Puma) |
| Gladiator | Executioner | Executioner (Gladiator) |
| Masakari | Warhawk | Warhawk (Masakari) |

### Weapon Abbreviations

| Abbreviation | Full Name | Has own page? |
|---|---|---|
| PPC | Particle Projector Cannon | Yes — "PPC" redirects |
| ERPPC | Extended-Range Particle Projector Cannon | Yes — redirect |
| LRM | Long Range Missile | Yes |
| SRM | Short Range Missile | Yes |
| AC | Autocannon | Yes |
| LPPC | Light Particle Projector Cannon | Yes — redirect |

---

## Disambiguation Patterns

### Parenthetical Qualifiers in Titles
The wiki uses parenthetical suffixes to disambiguate:
- `"Atlas"` — the BattleMech (no suffix needed for BattleMechs)
- `"Atlas (system)"` — the star system
- `"Atlas II"` — a variant BattleMech (separate article)
- `"Mad Cat (disambiguation)"` — lists all uses of "Mad Cat"

### Key Rule: BattleMechs Do NOT Use "(BattleMech)" Suffix
- Correct: `"Atlas"`, NOT `"Atlas (BattleMech)"`
- Correct: `"Hunchback"`, NOT `"Hunchback (BattleMech)"`
- Exception: if there's a naming conflict with a non-mech article

### Character Disambiguation
- Single-name queries often hit disambiguation pages
- "Kerensky" → disambiguation listing Aleksandr, Nicholas, Natasha, Ulric, etc.
- Always use the full name: "Aleksandr Kerensky", "Natasha Kerensky"

---

## When Search Returns Nothing

1. **Rephrase** — try different terms, remove qualifiers
2. **Try opensearch** — maybe the title exists but content doesn't match your query terms
3. **Try category browsing** — `sarna_get_subcategories` on a parent category
4. **Check aliases** — the entity may be known by a different name (see alias tables above)
5. **Broaden the query** — remove specifics, search for the general topic first
