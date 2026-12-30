# Plant Manager für Home Assistant

🇬🇧 [English instructions](README.md)

Aus Sensoren werden Pflanzen: Der Plant Manager fasst die Messwerte eines Pflanzensensors (zum Beispiel Xiaomi Flower Care / MiFlora) zu einem Gerät je Pflanze zusammen, vergleicht sie mit den Grenzwerten der Art und zeigt alles auf einer Dashboard-Karte.

> [!IMPORTANT]
> **Alles in diesem Repository wurde mit KI generiert**: Code, Anleitungen, Übersetzungen, Grenzwerte der Arten und die Pflanzenbilder. Es gibt keine Gewährleistung. Bitte prüfe die Grenzwerte an einer verlässlichen Quelle, bevor du dich darauf verlässt.

![Karte mit vier Demo-Pflanzen](docs/images/card-de.png)

## Was dabei ist

- **Integration `plant_manager`**: ein Gerät je Pflanze mit Feuchtigkeit, Temperatur, Licht, Leitfähigkeit und Batterie. Die Grenzwerte kommen aus der Art.
- **Dashboard-Karte `custom:pm-plant-card`**: wird mit der Integration geliefert und automatisch geladen, mit grafischem Editor.
- **Blueprint**: tägliche Benachrichtigung über Pflanzen, die Wasser oder Dünger brauchen.
- **Sensor-Vorschläge**: Pflanzensensoren, die schon in Home Assistant sind, erscheinen unter „Entdeckt“, bis sie einer Pflanze gehören.
- **Bilder** lädst du direkt im Dialog hoch.
- **22 Arten** sind eingebaut, weitere holst du über [Open Plantbook](https://open.plantbook.io) oder legst sie selbst an.
- Deutsch und Englisch, weitere Sprachen lassen sich in [einer Datei](languages.json) ergänzen.

## Installation

### Über den Marketplace

Es sind zwei Schritte: Der erste Button lädt die Dateien herunter, der zweite richtet die Integration ein.

**Schritt 1: Herunterladen.** Repository im Marketplace öffnen und herunterladen, danach Home Assistant neu starten. Für Repositorys außerhalb des Katalogs braucht der Marketplace ein verbundenes GitHub-Konto.

[![Schritt 1: Dieses Repository im Marketplace öffnen](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Kallimeister&repository=plant-card&category=integration)

**Schritt 2: Einrichten, erst nach dem Neustart.** Integration hinzufügen und danach den Browser einmal neu laden, damit die Karte verfügbar ist.

[![Schritt 2: Integration Plant Manager hinzufügen](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=plant_manager)

Falls der erste Button nicht geht: **Einstellungen → Marketplace → Über Link hinzufügen**, `https://github.com/Kallimeister/plant-card` eintragen und den Typ **Integration** wählen.

### Von Hand

1. `plant_manager.zip` aus dem [neuesten Release](https://github.com/Kallimeister/plant-card/releases/latest) laden und nach `/config/custom_components/plant_manager/` entpacken.
2. Home Assistant neu starten.
3. **Plant Manager** unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** einrichten.

Die Integration braucht Home Assistant 2026.12 oder neuer. Getestet ist sie mit 2026.12.4.

## Pflanzen einrichten

### 1. Pflanze anlegen

**Einstellungen → Geräte & Dienste → Plant Manager** öffnen. Dort gibt es zwei Wege:

- **Vorschlag annehmen:** Sensorgeräte, die Feuchtigkeit und Leitfähigkeit messen und noch zu keiner Pflanze gehören, stehen unter **Entdeckt**. Mit **Hinzufügen** wird daraus eine Pflanze. Willst du keine, blendest du den Vorschlag unter **Geräte & Dienste** mit **Ignorieren** dauerhaft aus.
- **Pflanze hinzufügen:** Mit einem Sensorgerät werden Name, Standort und Quellen vorgeschlagen. Ohne Gerät trägst du alles von Hand ein.

![Übersicht mit einem Vorschlag und vier Pflanzen](docs/images/plants-de.png)

Jede Pflanze ist ein eigener Eintrag. Das Zahnrad bearbeitet sie, das Menü mit den drei Punkten löscht sie. Wird ein Quellsensor in Home Assistant umbenannt, folgt die Pflanze automatisch.

### 2. Art wählen

Die Arten stehen mit ihrem lateinischen Namen in der Liste. Tippen filtert sie.

![Suche in der Artenliste](docs/images/search-de.png)

Fehlt eine Art, gibt es zwei Möglichkeiten:

- **Open Plantbook:** Auf [open.plantbook.io](https://open.plantbook.io) kostenlos registrieren und Client-ID und Client-Secret im Plant Manager über das Zahnrad des Eintrags unter **Einstellungen** eintragen. Danach gibst du im Pflanzendialog den lateinischen Namen oder einen Teil davon ein, wählst **Benutzerdefiniertes Element hinzufügen** und danach einen der Treffer. Die Grenzwerte landen mit Quellenangabe in deiner eigenen Artendatei.
- **Selbst anlegen:** Über das Zahnrad des Eintrags unter **Art anlegen oder ändern**.

### 3. Bild hochladen (optional)

![Pflanzendialog mit Bild-Upload](docs/images/plant-de.png)

Das Bild wird auf höchstens 1024 Pixel verkleinert und ohne Metadaten gespeichert, also auch ohne Aufnahmeort. Es liegt in der Bild-Ablage von Home Assistant, in der auch die Bilder von Personen liegen, und ist damit im Backup enthalten. Ersetzt oder löschst du die Pflanze oder ihr Bild, räumt die Integration das hochgeladene Bild weg. Andere Bilder fasst sie nicht an.

> [!NOTE]
> Home Assistant liefert hochgeladene Bilder ohne Anmeldung aus. Geschützt sind sie durch eine zufällige, nicht erratbare Adresse. Wer die Adresse kennt, kann das Bild öffnen.

Dateien unter `/config/www/plant-pictures/` lassen sich weiterhin als **Vorhandenes Bild** auswählen. Der Ordner ist in den Einstellungen änderbar.

### 4. Karte hinzufügen

Dashboard bearbeiten, **Karte hinzufügen** wählen und nach **Plant Manager Card** suchen. Nach der Auswahl eines Pflanzengeräts füllt die Karte Sensoren, Name und Standort selbst aus. Das Bild kommt von der Pflanze. Ein eigenes Bild in der Karte gilt nur, solange für die Pflanze keines hochgeladen ist.

![Karten-Editor](docs/images/editor-de.png)

<details>
<summary>YAML-Beispiel</summary>

```yaml
type: custom:pm-plant-card
title: Meine Pflanzen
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
    location: Wohnzimmer
    image: /local/plant-pictures/monstera.png
    moisture: sensor.monstera_moisture
    temp: sensor.monstera_temp
    light: sensor.monstera_light
    conduct: sensor.monstera_conduct
    battery: sensor.monstera_battery
```

Statt der einzelnen Sensoren geht auch `entity: sensor.monstera_moisture`. Die Karte findet die übrigen dann über ihre Endung.
</details>

## Was die Pfeile bedeuten

| Pfeil | Bedeutung | Grenze |
| --- | --- | --- |
| einer nach unten, orange | zu niedrig | unter `low1` |
| zwei nach unten, rot | kritisch niedrig | unter `low2` |
| einer nach oben, orange | zu hoch | über `high1` |
| zwei nach oben, rot | kritisch hoch | über `high2` |

Automationen können das Attribut `chevron_level` jedes Sensors nutzen: `-2`, `-1`, `0`, `1` oder `2`.

## Artenprofile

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

Profile nur mit `min` und `max` funktionieren auch: Bis 20 % außerhalb gilt der Wert als zu niedrig oder zu hoch, darüber hinaus als kritisch. Für die Batterie gibt es mit `battery_warn` einen Warnwert für alle Pflanzen. Die eigene Datei hat Vorrang vor den mitgelieferten Profilen.

Die eigene Datei liegt unter `/config/plant_manager/custom_profiles.json`, der Pfad ist in den Einstellungen änderbar. [`examples/custom_profiles.json`](examples/custom_profiles.json) zeigt den Aufbau. Ein fehlerhaftes Profil wird ausgelassen und unter **Einstellungen → Reparaturen** gemeldet, alle anderen funktionieren weiter. Ist die ganze Datei nicht lesbar, gelten bis zur Korrektur nur die eingebauten Arten.

## Benachrichtigungen

[![Blueprint importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FKallimeister%2Fplant-card%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant_manager%2Fpflanzenwarnung.yaml)

Der Blueprint prüft einmal täglich Feuchtigkeit und Leitfähigkeit (nur untere Grenzen). Räume werden Personen zugeordnet, ein globaler Empfänger bekommt alle Räume. Die Texte sind deutsch.

- Maßgeblich ist der **Bereich des Pflanzengeräts**. Jede Pflanze braucht also einen Bereich.
- Für jede Person muss es eine Benachrichtigungs-Aktion geben. Für `person.alex` ist das `notify.notify_alex`, das Muster lässt sich im Blueprint ändern.
- Für eine Prüfung zwischendurch löst ein Skript dieses Ereignis aus. Ohne `modus: alle` kommen nur die eigenen Räume.

```yaml
actions:
  - event: pflanzenpruefung_manuell
    event_data:
      modus: alle
```

## Update von 1.0.0

Version 1.0.0 war nur eine Karte. Die alte Karte `custom:plant-card` ist weiter enthalten, bestehende Dashboards funktionieren also weiter. Neue Funktionen gibt es nur in `custom:pm-plant-card`. Wer das Repository als Typ **Dashboard** installiert hat, deinstalliert es und installiert es als Typ **Integration** neu. Einzelheiten stehen im [Changelog](CHANGELOG.md) (englisch).

Wer eine frühere Fassung der Karte von Hand nach `/config/www/` kopiert hat, entfernt deren Dashboard-Ressource, damit nicht zuerst die alte Kopie lädt.

## Update von 0.2.3

Die von Hand kopierte Fassung 0.2.3 wird beim ersten Start umgestellt: Jede Pflanze wird ein eigener Eintrag. Entitäts-IDs, Verlauf, Bereiche, Labels und eigene Namen bleiben erhalten.

1. Vorher ein Backup anlegen.
2. Den Ordner `/config/custom_components/plant_manager/` ersetzen und Home Assistant neu starten.
3. Die Dashboard-Ressource der alten Karte entfernen.

Es ändern sich die Anzeigenamen der Sensoren (zum Beispiel „Feuchtigkeit“ statt „Moisture“), falls du keinen eigenen vergeben hast. Die Langzeitstatistik beginnt mit dem Update, ältere Werte trägt Home Assistant nicht nach. Ein Weg zurück auf 0.2.3 ist möglich, danach fehlen aber Pflanzen und Änderungen, die erst mit 2.0.0 dazugekommen sind.

## Sprache ergänzen

1. In [`languages.json`](languages.json) den Block `en` kopieren, nach dem Sprachkürzel benennen (zum Beispiel `fr`) und die Texte übersetzen. Fehlende Texte erscheinen auf Englisch.
2. `npm install` und `npm run build` ausführen. Das schreibt die Karte und die Dateien unter `translations/`, die Home Assistant verlangt.
3. Einen Pull Request öffnen.

## Entwicklung

| Pfad | Inhalt |
| --- | --- |
| `custom_components/plant_manager/` | Integration, mit der gebauten Karte in `www/` |
| `src/` | Quellcode der Karte |
| `languages.json` | alle Texte von Integration, Karte und Editor |
| `blueprints/`, `examples/` | Blueprint und Artenprofile |

`npm run build` erzeugt die generierten Dateien, `npm run check` prüft vor einem Release die Versionen und die generierten Dateien. Die Versionen folgen [Semantic Versioning](https://semver.org/lang/de/).

## Quellen und Lizenzen

**Dieses Repository** steht unter der [MIT-Lizenz](LICENSE). Pflanzenbilder und Icon wurden für dieses Projekt mit KI als Grafik erstellt und nicht aus dem Netz übernommen.

**Eingebaute Arten:** Die Grenzwerte sind mit KI geschätzt und keine Messreihen. Belegt ist die Orientierung an folgenden Seiten:

| Art | Herangezogene Seiten |
| --- | --- |
| *Crassula ovata* | Harvest to Table, Gartenjournal, Plantura, Grüne Schule der Universität Wien, Soltech |
| *Pilosocereus pachycladus* | British Cactus & Succulent Society, Royal Horticultural Society, Mountain Crest Gardens |
| *Rhaphidophora tetrasperma* | leafyplace.com, epicgardening.com |

Bei den übrigen Arten ist die Herkunft der einzelnen Werte nicht dokumentiert.

**Open Plantbook:** Werte von [Open Plantbook](https://open.plantbook.io) sind nicht Teil dieses Repositorys. Sie werden nur mit deinem eigenen Zugang abgefragt und in deiner eigenen Datei gespeichert, dort mit Quellenangabe. Eine Lizenz für die Daten haben wir auf der Seite nicht gefunden. Kläre deshalb die Bedingungen, bevor du übernommene Werte weitergibst.

**Bewusst nicht enthalten** sind Werte aus der Datenbank der Xiaomi-App Flower Care und Kopien davon, weil es dafür keine freie Lizenz gibt.

## Hilfe und Lizenz

Probleme bitte als [Issue](https://github.com/Kallimeister/plant-card/issues) melden. Lizenz: [MIT](LICENSE).
