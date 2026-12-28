# Brief for Manus: self-updating Michigan scratch-off tracker

## Goal
Host a public website that shows, for every on-sale Michigan Lottery scratch-off (instant) game, how many tickets and how much prize money is left. It must refresh its own data every day with no manual step.

## Start from the attached page
`index.html` is a finished single-file page (light/dark theme, search by name or 4-digit game number, price filter chips, sort menu, expandable per-tier prize bars, and a "top prizes all claimed" list). Keep the layout and behavior. It already loads `data.json` from the same folder and shows the update date. Do not change the layout or math. Your job is to host it and produce `data.json` every day.

## Data source
- Primary: Michigan Lottery "prizes remaining" page, https://www.michiganlottery.com/resources/instant-games-prizes-remaining
- Fallback / cross-check: ScratchOdds, https://scratchodds.com/michigan (one page per game, e.g. https://scratchodds.com/michigan/games/pocket-change-0741; the FAQ paragraph "odds of each prize" has exact counts like "$10+ at 1 in 61.1 (78,847 of 279,746 left)". Use those exact integers, not the abbreviated 280K style numbers in the prize list.)

## data.json shape
```json
{
  "updated": "2026-12-28T06:00:00Z",
  "games": [
    {"n":"0741","name":"Pocket Change","price":1,"total":16806676,"left":5469774,
     "tiers":[[500,15,51],[100,150,557]]}
  ],
  "dead": [["Game name","0715",20]]
}
```
- `tiers` entries are `[prize in dollars, number left, number at start]`, highest prize first. Each tier is one prize amount (a "+" in the source text is only an odds label).
- `total` = tickets printed, `left` = estimated tickets still unsold.
- `dead` = games still on sale whose top prizes are all claimed (listed without tiers).

## Daily job
Run once a day (early morning Eastern). Steps: fetch the game list, fetch each game, build data.json, validate, then publish.
Validation before publishing (if any check fails, keep yesterday's file and log the error):
- every tier has 0 <= left <= start, and `left` <= `total`
- game count is within 15% of the previous run
- no game's tier counts went UP since the last run

## Math used on the page (keep identical)
- value left per $1 = (sum of prize x left) / left tickets / price
- value at launch per $1 = (sum of prize x start) / total tickets / price
- "vs. launch" = value left minus value at launch, shown in cents
- tickets left % = left / total

## Notes to keep on the page
- Prizes count as gone only when claimed, so value left is a high estimate; unsold ticket count is an estimate.
- Compare games at the same price.
- Odds do not change from ticket to ticket. Include "Problem gambling help: 1-800-GAMBLER."
- Credit both data sources and link to them.
