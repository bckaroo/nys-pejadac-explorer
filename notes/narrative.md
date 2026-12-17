# Project Narrative — NYS PEJADAC Explorer

## What it is, plainly

A map you can click.

You open a page, search an address or click a spot anywhere in New York State, and it tells you three things: whether that site sits inside a state-designated Disadvantaged Community, whether it sits inside a DEC Potential Environmental Justice Area, and — if the answer is one but not the other — why.

That last part is the entire point. The first two are published by the state, but separately, in different formats, built on different census geographies, and never shown against each other. So the question "are we in?" has no obvious place to be answered.

## Why it exists

A client wants to build a community center in Queens and use a new state grant for resiliency hubs to pay for the pieces that would let the building keep working during a heat wave or a blackout. Whether they can apply at all turns on a designation question.

The site is 70-02 34th Avenue in Jackson Heights. It is inside a Potential Environmental Justice Area — designated since the state's environmental justice program is built around exactly this kind of neighborhood. It is not inside a Disadvantaged Community tract. Same address, two different answers, and depending on which one the grant program means, the project either qualifies or it doesn't.

Nobody did anything wrong. The two designations measure different things. The environmental justice area is a block group test that looks mainly at whether a community is largely minority or largely poor. The disadvantaged community test is a tract-level composite built by the Climate Justice Working Group that weighs pollution burden against socioeconomic vulnerability and only designates when both clear a threshold.

Jackson Heights is hot — projected 2050 heat days in the 96th percentile statewide — and has almost no tree canopy, in the 87th percentile for low vegetation cover. It is also middle-income, with a low/moderate income share just under the cutoff and a poverty rate of about half a percent. High burden, not enough vulnerability. So it fails the composite while passing the other test.

That is a real category of place, and it was invisible until someone asked.

## What it does

The map shades every environmental justice block group by whether it lands inside a disadvantaged community tract — teal where it does, orange where it doesn't. Click the orange and you get the numbers that explain the miss: burden percentile, vulnerability percentile, heat projection, canopy cover, income share.

It also answers the geography questions that come up right after: which municipality, which county, and in the city, which borough.

And it rolls up. Statewide, 2,462 of 6,732 environmental justice block groups — 37 percent — sit outside every disadvantaged community tract. The pattern isn't evenly spread. In Queens it's 62 percent. Brooklyn, 45. Nassau, 56. The Bronx, 8. So the Jackson Heights result isn't an oddity. In Queens it's the normal case.

## How it's built

Two pieces. A small Python service that loads the state's published datasets, keeps a spatial index, and answers a point with the polygons that contain it. And a static version of the same thing that runs entirely in the browser, which is what's published at bckaroo.github.io/nys-pejadac-explorer — no server, no login, nothing to keep alive.

The data comes from the state's own sources: the 2023 Disadvantaged Communities list, DEC's 2020 environmental justice areas, and Census boundaries for counties, towns, cities, villages and hamlets.

## The part that was wrong

The first version looked fine zoomed out and wrong zoomed in. Thin wedges and gaps along every shared border, because I had simplified each census polygon on its own and two neighbours therefore simplified their common edge two different ways.

The fix was to stop simplifying polygons and start simplifying topology — thinning the shared edges once and reusing them, so neighbours stay locked together. That is what mapshaper does, and it's now wired into the build with a note in the repo so it doesn't get undone.

## What it isn't

It is not an eligibility determination. It shows what the state has published and explains it; agencies decide. It also mixes vintages — the environmental justice areas are drawn on 2010 block groups, the disadvantaged communities on 2020 tracts — so parcels sitting right on a boundary are approximate. Good enough to know which conversation you're in, not good enough to certify anything.

Which is, honestly, the right level of confidence for a screening tool. The value is that it takes a question that used to cost an afternoon of digging and answers it in a click, with the reasoning visible instead of hidden.
