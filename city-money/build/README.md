# Where Your City's Money Goes

Static pages, one per city, from the Census Bureau's 2024 city finance file. Served at https://dloverstreet.github.io/city-money/

- `data/city-finances-2024.csv` holds every city that passed the data checks (`prep.py` makes it)
- `data/notes.json` holds one or two sentences of sourced local context per city, required before a city can publish
- `data/published.json` holds what's live and what's next

Weekly update:

1. For each of the next 5 cities in `queue`, find one recent, checkable fact about its budget or taxes from the city's own site or local news, and add it to `notes.json` with its source link. Never write one without a source.
2. `python3 city-money/build/build.py --next 5`. It stops with an error if a page fails its checks.
3. Commit only `city-money/`, push to `main`, wait until the new pages load, then `python3 city-money/build/ping.py <new slugs>`.
4. When the queue drops below 10, add more cities from the CSV.

Writing rules: neutral, plain language, contractions, the % symbol, no em-dashes, no semicolons, round millions and up.
