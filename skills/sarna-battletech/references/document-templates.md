# Document Templates

Each template specifies the tool sequence, output formats, required sections, and minimum research depth.

---

## 1. BattleMech Profile

### Research Sequence
1. `sarna_get_mech(name=X, output_format='json')` — extract all infobox stats
2. `sarna_get_page(title=X, format='full')` — get full article for history, description, variants
3. `sarna_page_categories(title=X)` — discover weight class, faction, tech base classifications
4. (Optional) `sarna_get_page(title=VARIANT)` — if notable variants are mentioned, fetch 1-2

**Minimum articles fetched:** 2 (mech infobox + full article)

### Required Sections
1. **Overview** — 1-2 sentence summary: name, tonnage, class, role, tech base
2. **Technical Specifications** — table from JSON data: mass, engine, speed, armor, heat sinks, BV
3. **Armament** — weapon loadout from JSON `armament` field, with brief descriptions
4. **Description** — design philosophy, intended role, reputation (from article text)
5. **History** — development history, first deployment, notable campaigns (from article text)
6. **Variants** — list known variants with key differences (from article text)
7. **Notable Pilots** — if mentioned in the article
8. **Sources** — list every Sarna article consulted

---

## 2. Character Dossier

### Research Sequence
1. `sarna_get_character(name=X, output_format='json')` — extract infobox data
2. `sarna_get_page(title=X, format='full')` — get full biography
3. (Optional) `sarna_get_faction(name=AFFILIATION)` — if the character's faction context matters
4. (Optional) `sarna_search(query="CHARACTER_NAME")` — find related articles mentioning the character

**Minimum articles fetched:** 2 (character infobox + full article)

### Required Sections
1. **Summary** — 2-3 sentence overview: name, title/rank, affiliation, era, significance
2. **Personal Data** — table from JSON: birth, death, aliases, affiliation, rank, profession
3. **Biography** — chronological career narrative (from article text)
4. **Affiliations & Allegiances** — factions served, units commanded
5. **Notable Actions** — key battles, political moves, achievements
6. **Legacy** — lasting impact on BattleTech history
7. **Sources** — list every Sarna article consulted

---

## 3. Faction Overview

### Research Sequence
1. `sarna_get_faction(name=X, output_format='json')` — extract infobox data
2. `sarna_get_page(title=X, format='full')` — get full history
3. Extract key character names mentioned in the article's History section (leaders, military figures, etc.)
4. `sarna_get_character(name=KEY_FIGURE, output_format='json')` for 2-3 of the most prominent names — this surfaces notable characters far better than alphabetical category listings
5. (Optional) `sarna_list_category(category="[Faction] Characters", limit=10)` — to show breadth of characters, but do NOT rely on this for notable figures (results are alphabetical, not importance-ranked)
6. (Optional) `sarna_list_category(category="[Faction] BattleMechs", limit=10)` — sample signature units

**Minimum articles fetched:** 3 (faction infobox + full article + at least 1 notable character)

### Required Sections
1. **Overview** — founding, classification, capital, head of state title
2. **Key Data** — table from JSON: founding year, capital, systems, military, intelligence services
3. **History** — major eras and turning points (from article text)
4. **Government & Leadership** — political structure, succession, current ruler
5. **Military** — armed forces, doctrine, notable units
6. **Notable Characters** — key figures extracted from the article text and fetched via `sarna_get_character`, NOT from alphabetical category listings
7. **Territory** — scope, key worlds, borders
8. **Sources** — list every Sarna article consulted

---

## 4. Planetary Briefing

### Research Sequence
1. `sarna_get_planet(name=X, output_format='json')` — extract system data
2. `sarna_get_page(title=X, format='full')` — get full article for history, manufacturing, politics
3. `sarna_page_categories(title=X)` — discover what categories the planet belongs to
4. (Optional) `sarna_search(query="PLANET_NAME manufacturing")` — find manufacturing details if sparse

**Minimum articles fetched:** 2 (planet infobox + full article)

### Required Sections
1. **System Data** — table from JSON: coordinates, star class, recharge time, recharge stations
2. **Overview** — brief description of the world and its significance
3. **Political Affiliation** — current and historical owners/controllers
4. **Description** — geography, climate, population (from article text)
5. **Manufacturing** — industrial centers, what's produced (from article text — often not in infobox)
6. **Strategic Significance** — military importance, key battles fought there
7. **Owner History** — chronological list of controlling factions
8. **Sources** — list every Sarna article consulted

---

## 5. Technology / Weapon Report

### Research Sequence
1. `sarna_opensearch(query=X)` — confirm the exact article title
2. `sarna_get_page(title=CONFIRMED_TITLE, format='full')` — get full article
3. `sarna_search(query=X)` — find related articles (variants, derivative technologies)
4. (Optional) `sarna_get_page(title=RELATED)` — fetch 1-2 related articles for context

**Minimum articles fetched:** 2 (main article + at least 1 related/variant)

### Required Sections
1. **Overview** — what it is, what it does, basic classification
2. **Technical Details** — how it works, performance characteristics (from article text)
3. **Development History** — who developed it, when, why (from article text)
4. **Variants & Derivatives** — related weapon/tech variants
5. **Notable Uses** — famous deployments, battles, or units associated with this technology
6. **Game Statistics** — if available (damage, heat, range from article)
7. **Sources** — list every Sarna article consulted

---

## 6. Comparative Analysis

### Research Sequence
1. Appropriate specialized getter with `output_format='json'` for **each entity** being compared
2. (Optional) `sarna_get_page(title=X, format='full')` for each — if history/context needed
3. (Optional) `sarna_page_categories(title=X)` for each — to compare classifications

**Minimum articles fetched:** 2 (one per entity being compared, minimum 2 entities)

### Required Sections
1. **Intro** — One punchy sentence framing the matchup
2. **Comparison Table** — Side-by-side stats from JSON data: tonnage, class, speed, armor type, engine, armament, BV, cost. Follow with one callout line summarizing the core trade-off (e.g., "Hermes II = mobility, Vindicator = staying power.")
3. **Weapons & Combat Style** — Per-mech breakdown (repeat for each):
   - Typical loadout (bullet list from JSON armament field)
   - Strengths (2-3 bullets)
   - Weaknesses (1-2 bullets)
   - "Think: [role tagline]" closing line
4. **Mobility** — Narrative comparison of speed, jump capability, and terrain use. End with a one-line verdict.
5. **Durability** — Narrative comparison of armor tonnage, heat management, and staying power. End with a one-line verdict.
6. **Battlefield Roles** — Per-mech bullet list of what each excels at.
7. **Head-to-Head Verdict** — Scenario-based breakdown: long range, close range, mobility/terrain. One verdict line per scenario.
8. **Final Take** — One-liner summary per mech, then a combined lance note if the units complement each other.
9. **Variant Note** (optional) — If notable variants exist, offer to compare specific ones.
10. **Sources** — List every Sarna article consulted.

### Important
- Always use `output_format='json'` for comparisons — markdown output is narrative and hard to align
- The Comparison Table is the unified stats anchor; per-dimension sections (Weapons, Mobility, Durability) carry the analytical detail
- The analysis must compare, not just describe each entity independently
