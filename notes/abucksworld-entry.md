# abucksworld entry — NYS PEJADAC Explorer

Two pieces: the one-paragraph project statement for the projects index, and the full write-up beneath it.

---

## Project statement (index card / intro)

New York State uses two separate designations to decide which communities get priority for environmental and climate funding: Potential Environmental Justice Areas, defined at the census block group level, and Disadvantaged Communities, defined at the census tract level. They overlap, but not completely, and the difference can decide whether a project is eligible at all. The NYS PEJADAC Explorer maps both designations across the state, reports them for any address, and shows where they disagree — including the underlying scores that explain why a place qualifies under one test and not the other. It began with a community center in Jackson Heights that is a designated environmental justice area but not a designated disadvantaged community.

---

## Full write-up

### What it is

The NYS PEJADAC Explorer shows which communities in New York State are designated as Potential Environmental Justice Areas, which are designated Disadvantaged Communities, and where those two designations disagree. It answers that for a single address, and it shows the pattern across the whole state.

### Why the distinction matters

State programs increasingly use these designations to decide who is eligible for funding. They are not the same designation, and they do not cover the same places.

A Potential Environmental Justice Area is a census block group where a majority of residents are minority or a substantial share are below the poverty line. A Disadvantaged Community is a census tract that the Climate Justice Working Group scored on both environmental burden and socioeconomic vulnerability, and only designated when the combined picture clears its thresholds.

Because the tests differ, a neighborhood can be one and not the other. That decides eligibility, and until now there was no single place to see it.

The site that prompted this work is 70-02 34th Avenue in Jackson Heights. It is a designated Potential Environmental Justice Area and it is not a Disadvantaged Community tract. The tract carries a heavy environmental burden — projected 2050 heat days in the 96th percentile statewide, almost no tree canopy, in the 87th percentile for low vegetation cover — but its socioeconomic vulnerability score sits at the 62nd percentile, below the working group's threshold. High burden, moderate income. It passes one test and fails the other.

### What it does

- Reports, for any location in the state, whether the site is a Potential Environmental Justice Area, a Disadvantaged Community, both, or neither.
- Names the census tract, the block group, the municipality, the county and, in New York City, the borough.
- Where a site is one designation and not the other, shows the scores that produced the result: environmental burden percentile, socioeconomic vulnerability percentile, projected heat days, vegetation cover, income share, rent burden.
- Shades the statewide pattern: environmental justice areas are shown in one color where they fall inside a Disadvantaged Community tract and another where they do not.
- Summarizes by county. Statewide, 2,462 of 6,732 environmental justice block groups — 37 percent — fall outside every Disadvantaged Community tract. Queens accounts for 62 percent of its own block groups, Nassau 56, Brooklyn 45, the Bronx 8.

### Who it is for

Anyone screening a site before applying for state funding, or deciding where to site a project: a planner, a nonprofit, a developer, a grant writer. It replaces an afternoon of cross-referencing two datasets and a map viewer with a one-minute answer.

### The data

- Disadvantaged Communities: New York State Final Disadvantaged Communities 2023, published by the Climate Justice Working Group through data.ny.gov.
- Potential Environmental Justice Areas: DEC's environmental justice layer, 2020 update, built on 2014–2018 American Community Survey data.
- Boundaries: US Census Bureau TIGER 2023 for counties, towns, cities, villages, hamlets and New York City boroughs.

### Limits

The two designations are drawn on different geographies: environmental justice areas on 2010 census block groups, disadvantaged communities on 2020 census tracts. A parcel sitting on a boundary can be approximated. The tool reports what the state has published and explains the result; it does not determine eligibility, and agencies make that call.

### Where it runs

Publicly at bckaroo.github.io/nys-pejadac-explorer, and locally as a small Python service. The published version runs entirely in the browser, so there is no server to maintain and no login.
