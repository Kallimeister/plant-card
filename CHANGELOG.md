# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), versions follow [Semantic Versioning](https://semver.org/).

## [2.0.0] - 2026-12-30

First release as a complete package. Everything in it was generated with AI.

### Before you update

- Create a backup first.
- Home Assistant 2026.12 or later is required.
- The repository is now an **integration** that brings the card along. If you installed 1.0.0 as type Dashboard, uninstall it and install it again as type Integration.
- Remove the dashboard resource of any copy of the card in `/config/www/`.
- If you used the earlier, unpublished integration 0.2.3: each plant is moved to its own entry on the first start. Entity IDs, history, areas, labels and own names are kept. The display names of the sensors follow the language of Home Assistant, for example "Monstera Feuchtigkeit" instead of "Monstera Moisture".

### Added

- Integration `plant_manager`: one device per plant, limits per species, attribute `chevron_level`.
- Each plant is its own entry that can be edited and deleted on its own.
- Suggestions for plant sensors that are already in Home Assistant and do not belong to a plant yet.
- Upload of pictures in the plant dialog. They are scaled down, saved without metadata in the image storage of Home Assistant and removed when they are no longer used.
- 22 built-in species with a searchable list of Latin names. Own species take precedence.
- Search for further species at [Open Plantbook](https://open.plantbook.io) with your own free access, the source is saved along with the values.
- Long-term statistics for all readings.
- Plants follow when a source sensor is renamed.
- New card `custom:pm-plant-card` with visual editor: fill in from a device, reorder, collapse and expand all. It is loaded by the integration, no dashboard resource needed.
- Blueprint for daily notifications with free assignment of areas and people.
- German and English for the integration, the card and the editor, all in `languages.json`.
- Icon, changelog, automatic checks, buttons for installation, new instructions in English and German with an AI notice, sources and licenses.

### Changed

- One version number for the integration and the card. Before, the integration was at 0.2.3 and the card at 0.2.10.
- The card uses the language of the Home Assistant profile.
- The card shows the picture of the plant. A picture uploaded in the integration takes precedence over one set in the card.
- Conductivity has the matching device class and unit of Home Assistant.

### Fixed

- Card editor in current Home Assistant versions: the title field was missing and the buttons had no style.
- With several entries of the integration, reloading one no longer removes the species profiles for the others.
- A faulty species profile is skipped and reported under Repairs. Before, the whole list was lost.
- Special characters in names, locations and picture paths no longer break the card.
- `hacs.json` was not valid JSON.

### Deprecated

- The card `custom:plant-card` from 1.0.0 is still included, but no longer developed. The buttons in its editor do not work in current Home Assistant versions.

## [1.0.0] - 2025-08-15

- First release: dashboard card `custom:plant-card` (tag `Release`).

[2.0.0]: https://github.com/Kallimeister/plant-card/compare/Release...v2.0.0
[1.0.0]: https://github.com/Kallimeister/plant-card/releases/tag/Release
