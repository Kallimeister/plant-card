# Plant Manager for Home Assistant

🇩🇪 [Deutsche Anleitung](README.de.md)

Turn your plant sensors into plants: Plant Manager combines the readings of a sensor (for example Xiaomi Flower Care / MiFlora) into one device per plant, compares them with limits for the species and shows everything on one dashboard card.

> [!IMPORTANT]
> **Everything in this repository was generated with AI**: code, documentation, translations, species limits and the plant pictures. It comes without warranty. Please check the limits against a source you trust before you rely on them.

![Card with four demo plants](docs/images/card-en.png)

## What you get

- **Integration `plant_manager`**: one device per plant with moisture, temperature, light, conductivity and battery. Limits come from the species.
- **Dashboard card `custom:pm-plant-card`**: ships with the integration and loads automatically. Visual editor included.
- **Blueprint**: daily notification about plants that need water or fertilizer.
- **Sensor suggestions**: plant sensors that are already in Home Assistant appear under "Discovered" until they belong to a plant.
- **Pictures** are uploaded right in the dialog.
- **22 species** are built in. Get more from [Open Plantbook](https://open.plantbook.io) or add your own.
- German and English, further languages can be added in [one file](languages.json).

<!-- ha-marketplace:exclude-start -->
## Installation

### With the Marketplace

There are two steps: the first button downloads the files, the second one sets up the integration.

**Step 1: Download.** Open the repository in the Marketplace and download it, then restart Home Assistant. The Marketplace needs a connected GitHub account for repositories that are not in its catalog.

[![Step 1: Open this repository in the Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Kallimeister&repository=plant-card&category=integration)

**Step 2: Set up, only after the restart.** Add the integration, then reload your browser once, so the card is available.

[![Step 2: Add the Plant Manager integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=plant_manager)

If the first button does not work: **Settings → Marketplace → Add from link**, enter `https://github.com/Kallimeister/plant-card` and choose the type **Integration**.

### Manually

1. Download `plant_manager.zip` from the [latest release](https://github.com/Kallimeister/plant-card/releases/latest) and unpack it to `/config/custom_components/plant_manager/`.
2. Restart Home Assistant.
3. Add **Plant Manager** under **Settings → Devices & services → Add integration**.

The integration needs Home Assistant 2026.12 or later. It was tested with 2026.12.4.
<!-- ha-marketplace:exclude-end -->

## Set up plants

### 1. Add a plant

Open **Settings → Devices & services → Plant Manager**. There are two ways:

- **Accept a suggestion:** sensor devices that measure moisture and conductivity and do not belong to a plant yet are listed under **Discovered**. **Add** turns one into a plant. If you do not want that, hide the suggestion for good with **Ignore** under **Devices & services**.
- **Add plant:** pick a sensor device to get suggestions for name, location and sources, or leave it empty and enter everything manually.

![Overview with one suggestion and four plants](docs/images/plants-en.png)

Each plant is its own entry. The gear icon edits it, the three-dot menu deletes it. If a source sensor is renamed in Home Assistant, the plant follows automatically.

### 2. Choose the species

Species are listed by their Latin name. Type to filter the list.

![Search in the species list](docs/images/search-en.png)

If a species is missing, you have two options:

- **Open Plantbook:** register for free at [open.plantbook.io](https://open.plantbook.io), then enter client ID and client secret in Plant Manager with the gear icon of the entry under **Settings**. In the plant dialog, type the Latin name or a part of it, choose **Add custom item** and then pick one of the matches. The limits are saved in your own species file together with their source.
- **Add your own:** with the gear icon of the entry under **Add or change a species**.

### 3. Upload a picture (optional)

![Plant dialog with picture upload](docs/images/plant-en.png)

The picture is scaled down to at most 1024 pixels and saved without metadata, so also without the place where it was taken. It is stored in the image storage of Home Assistant, which also holds the pictures of persons, and is part of your backup. If you replace or delete the plant or its picture, the integration removes the uploaded picture. It never touches other pictures.

> [!NOTE]
> Home Assistant serves uploaded pictures without a login. They are protected by a random address that cannot be guessed. Anyone who knows the address can open the picture.

Files in `/config/www/plant-pictures/` can still be selected as **Existing picture**. The folder can be changed in the settings.

### 4. Add the card

Edit your dashboard, select **Add card** and look for **Plant Manager Card**. Choose a plant device, and the card fills in all sensors, name and location. The picture comes from the plant. A picture set in the card only applies as long as none is uploaded for the plant.

![Card editor](docs/images/editor-en.png)

<details>
<summary>YAML example</summary>

```yaml
type: custom:pm-plant-card
title: My plants
show_title: true
show_header: true
show_images: true
show_location: true
show_species: true
hide_empty: true
icon_colors:
  moisture: "#2196f3"
  temp: "#f44336"
  light: "#ffb300"
  conduct: "#4caf50"
plants:
  - name: Monstera
    location: Living room
    image: /local/plant-pictures/monstera.png
    moisture: sensor.monstera_moisture
    temp: sensor.monstera_temp
    light: sensor.monstera_light
    conduct: sensor.monstera_conduct
    battery: sensor.monstera_battery
```

Instead of the single sensors you can set `entity: sensor.monstera_moisture`. The card then finds the others by their ending.
</details>

## What the arrows mean

| Arrow | Meaning | Limit |
| --- | --- | --- |
| one down, orange | low | below `low1` |
| two down, red | critically low | below `low2` |
| one up, orange | high | above `high1` |
| two up, red | critically high | above `high2` |

Automations can use the attribute `chevron_level` of each sensor: `-2`, `-1`, `0`, `1` or `2`.

## Species profiles

```json
{
  "meta": { "battery_warn": 10 },
  "profiles": {
    "Rhaphidophora tetrasperma": {
      "moisture": { "low2": 18, "low1": 25, "high1": 55, "high2": 65 },
      "conduct": { "low2": 300, "low1": 350, "high1": 1600, "high2": 1800 },
      "temp": { "low2": 13, "low1": 16, "high1": 29, "high2": 32 },
      "light": { "low2": 300, "low1": 400, "high1": 10000, "high2": 12000 }
    }
  }
}
```

Profiles with only `min` and `max` also work: up to 20 % outside counts as low or high, more as critical. For the battery there is one warning value for all plants, `battery_warn`. Your own file wins over the built-in profiles.

Your own file is `/config/plant_manager/custom_profiles.json`, the path can be changed in the settings. [`examples/custom_profiles.json`](examples/custom_profiles.json) shows the format. A faulty profile is skipped and reported under **Settings → Repairs**, all others keep working. If the whole file is not readable, only the built-in species are available until it is corrected.

## Notifications

[![Import the blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FKallimeister%2Fplant-card%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant_manager%2Fpflanzenwarnung.yaml)

The blueprint checks moisture and conductivity once a day (lower limits only). You assign areas to people, and a global recipient gets every room. The texts are German.

- Plants are assigned by the **area of the plant device**, so give each plant an area.
- For each person there has to be a notification action. `person.alex` uses `notify.notify_alex` by default, the pattern can be changed in the blueprint.
- To check at any time, fire this event from a script. Without `modus: alle` you only get your own rooms.

```yaml
actions:
  - event: pflanzenpruefung_manuell
    event_data:
      modus: alle
```

## Update from 1.0.0

Version 1.0.0 was only a card. The old card `custom:plant-card` is still included, so existing dashboards keep working. New features only go into `custom:pm-plant-card`. If you installed the repository as type **Dashboard**, uninstall it and install it again as type **Integration**. Details are in the [changelog](CHANGELOG.md).

If you copied an earlier version of the card to `/config/www/` by hand, remove its dashboard resource, so the old copy does not load first.

## Update from 0.2.3

Version 0.2.3, which was copied by hand, is converted on the first start: each plant becomes its own entry. Entity IDs, history, areas, labels and your own names are kept.

1. Create a backup first.
2. Replace the folder `/config/custom_components/plant_manager/` and restart Home Assistant.
3. Remove the dashboard resource of the old card.

The display names of the sensors change to the language of Home Assistant unless you set your own. Long-term statistics start with the update, Home Assistant does not add older values. Going back to 0.2.3 is possible, but plants and changes made with 2.0.0 are then missing.

## Add a language

1. Copy the block `en` in [`languages.json`](languages.json), name it after the language code (for example `fr`) and translate the texts. Missing texts appear in English.
2. Run `npm install` and `npm run build`. This writes the card and the files Home Assistant expects under `translations/`.
3. Open a pull request.

## Development

| Path | Content |
| --- | --- |
| `custom_components/plant_manager/` | integration, including the built card in `www/` |
| `src/` | source of the card |
| `languages.json` | all texts of the integration, the card and the editor |
| `blueprints/`, `examples/` | blueprint and species profiles |

`npm run build` creates the generated files, `npm run check` verifies versions and generated files before a release. Versions follow [Semantic Versioning](https://semver.org/).

## Sources and licenses

**This repository** is licensed under [MIT](LICENSE). Plant pictures and icon were drawn for this project with AI and not taken from the web.

**Built-in species:** the limits are estimates made with AI, not measurements. For these species it is documented which pages were used as orientation:

| Species | Pages used |
| --- | --- |
| *Crassula ovata* | Harvest to Table, Gartenjournal, Plantura, Grüne Schule (University of Vienna), Soltech |
| *Pilosocereus pachycladus* | British Cactus & Succulent Society, Royal Horticultural Society, Mountain Crest Gardens |
| *Rhaphidophora tetrasperma* | leafyplace.com, epicgardening.com |

For the other species the origin of the single values is not documented.

**Open Plantbook:** values from [Open Plantbook](https://open.plantbook.io) are not part of this repository. They are only requested with your own access and saved in your own file, together with their source. We did not find a license for the data on the site, so check the terms before you pass on values taken from there.

**Left out on purpose:** values from the database of the Xiaomi app Flower Care and copies of it, because there is no free license for them.

## Support and license

Please report problems as an [issue](https://github.com/Kallimeister/plant-card/issues). License: [MIT](LICENSE).
