# MapOut – Data Sources and Attribution

## Overview

MapOut uses publicly available geographic, cultural and tourism information to support personalized attraction recommendations and itinerary planning in North Macedonia.

The dataset combines information from multiple sources, with additional classification, cleaning, filtering and enrichment performed during project development.

## Data Sources

| Source | Contribution | Licence |
|---|---|---|
| OpenStreetMap | Attraction names, coordinates and classification | ODbL 1.0 |
| OpenTripMap | Attraction discovery and geographic information | ODbL and applicable upstream licences |
| Wikipedia | Historical, cultural and geographical information | CC BY-SA 4.0 for adapted text |
| Wikivoyage | Tourism and destination information | CC BY-SA 4.0 for adapted text |
| Wikidata | Structured factual information | CC0 1.0 |
| geoBoundaries | North Macedonia administrative boundary | CC BY 4.0 |
| Official tourism websites | Destination and attraction information | Source-specific conditions |
| Museums and municipalities | Cultural, historical and visitor information | Source-specific conditions |

## Source References

- OpenStreetMap contributors: https://www.openstreetmap.org/copyright
- OpenTripMap: https://opentripmap.com/
- OpenTripMap API: https://dev.opentripmap.org/
- Wikipedia contributors: https://www.wikipedia.org/
- Wikivoyage contributors: https://www.wikivoyage.org/
- Wikidata: https://www.wikidata.org/
- geoBoundaries: https://www.geoboundaries.org/

## Geographic Boundary Attribution

The North Macedonia administrative boundary was obtained from geoBoundaries.

- Original providers: EuroGeographics and Regional IM Working Group – Europe
- Boundary identifier: MKD-ADM0-76076483
- Reference year: 2016
- Licence: CC BY 4.0
- Original source: https://data.humdata.org/dataset/fyrom-administrative-levels-1-4-from-eurogeographics-and-ntes

The original boundary metadata is retained in `boundaries/boundary_metadata.json`.

## Individual Attraction Sources

Individual source references are retained through the `source` and, where available, `description_source` fields.

The enriched dataset also includes metadata identifying the origin and quality of attraction descriptions.

## Dataset Processing and Modifications

The original information was processed during MapOut development through:

- Geographic filtering
- Duplicate removal
- Attraction classification
- Destination and municipality assignment
- Dataset validation
- Description generation and enrichment
- Visit duration estimation
- Visitor relevance classification

AI-assisted tools were used to support dataset research, expansion and enrichment.

Automatically generated descriptions and estimated visitor information should not be treated as independently verified facts.

## Acknowledgements

MapOut acknowledges the original data providers, contributors, institutions and communities whose work supports this academic project.

No affiliation with or endorsement by these organizations is implied.

For licensing conditions and distribution limitations, see `LICENSE.md`.