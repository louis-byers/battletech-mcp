# Category Map

## Top-Level Categories Worth Knowing

| Category | Subcategory count | Notes |
|---|---|---|
| BattleMechs | 59 | Richest tree — by weight class, faction, tech base |
| Characters | 80 | Primarily by faction affiliation |
| Factions | 11 | Sparse — major factions have their own top-level trees |
| Planets | Large | Use with pagination (`limit` + `continue_from`) |
| Weapons | — | Weapon systems and equipment |
| Combat Vehicles | — | Non-mech military vehicles |
| DropShip classes | — | DropShip designs |
| WarShip classes | — | WarShip designs |
| Technology | — | Engineering and tech concepts |
| Military Commands | — | Military units and formations |

---

## BattleMechs — Subcategory Branches

### By Weight Class
- **Ultralight BattleMechs** — under 20 tons
- **Light BattleMechs** — 20-35 tons
- **Medium BattleMechs** — 40-55 tons
- **Heavy BattleMechs** — 60-75 tons
- **Assault BattleMechs** — 80-100 tons
- **Superheavy BattleMechs** — over 100 tons

### By Tech Base
- Inner Sphere BattleMechs
- Clan BattleMechs
- Mixed-tech BattleMechs

### By Faction (major — 10 Successor State categories, 18+ Clan categories)
Examples: "Clan Wolf BattleMechs", "Lyran Commonwealth BattleMechs", "Draconis Combine BattleMechs"

Pattern: `[Faction Name] BattleMechs`

### By Tonnage (discovered via `sarna_page_categories`)
- "100 ton BattleMechs" (other tonnage values likely exist as categories too)

---

## Characters — Subcategory Branches

Almost entirely organized by faction affiliation.

Pattern: `[Faction Name] Characters`

Key categories:
- Federated Suns Characters, Lyran Commonwealth Characters, Draconis Combine Characters, etc.
- Clan Characters (umbrella — likely has per-Clan subcategories)
- Mercenary Characters
- **Characters by Profession** — the only non-faction axis (by role rather than allegiance)
- Characters with Undetermined Affiliation

---

## Factions — Subcategory Branches

Only 11 subcategories — mostly Dark Age splinter factions (Dragon's Fury, Spirit Cats, Steel Wolves, Stormhammers, Swordsworn) and Star League iterations. **Major factions (Lyran Commonwealth, Clan Wolf, etc.) are NOT subcategories of "Factions"** — they have their own independent top-level category structures.

---

## Category Browsing Recipes

### "List all assault mechs"
```
sarna_get_subcategories("BattleMechs")  →  find "Assault BattleMechs"
sarna_list_category("Assault BattleMechs", limit=20)  →  get page list
```

### "List all Clan Wolf mechs"
```
sarna_get_subcategories("BattleMechs")  →  find "Clan Wolf BattleMechs"
sarna_list_category("Clan Wolf BattleMechs", limit=20)  →  get page list
```

### "What type of mech is the Atlas?"
```
sarna_page_categories("Atlas")  →  returns "Assault BattleMechs", "100 ton BattleMechs", "Inner Sphere BattleMechs", etc.
```

### "List characters from the Federated Suns"
```
sarna_get_subcategories("Characters")  →  find "Federated Suns Characters"
sarna_list_category("Federated Suns Characters", limit=20)  →  get page list
```

---

## When to Use Category Browsing vs Search

| Use category browsing when... | Use search when... |
|---|---|
| User wants a **list** of things | User wants a **specific** thing |
| Filtering by classification (weight, faction) | Searching by concept or description |
| Need comprehensive results | Need relevance-ranked results |
| Exploring what exists in a domain | Looking for articles about a topic |
| The attribute maps to a known category name | The query is free-form text |
