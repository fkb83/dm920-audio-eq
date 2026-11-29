# DM920 Audio EQ

**Hardware-Equalizer und Kompressor für die Dreambox DM920** – ein Kernelmodul plus
Enigma2-Plugin, das den im Broadcom-Audiochip vorhandenen, aber nie freigeschalteten Equalizer
nutzbar macht und eine automatische Lautstärkeregelung gegen zu laute Werbung mitbringt.

Der EQ sitzt direkt im Audiopfad zwischen Decoder und den Ausgängen **HDMI, S/PDIF und DAC**.
Er rechnet in der Audio-Hardware des Chips – ohne CPU-Last, ohne Verzögerung, für Live-TV,
Aufnahmen, jeden Sender **und den HDMI-Eingang** der Box. Einstellen lässt er sich am Fernseher oder
live vom Handy aus.

<p align="center"><img src="docs/images/plugin-ui.png" width="640" alt="Plugin-Oberfläche"></p>

> *English summary:* Kernel module + Enigma2 plugin that enables the unused Broadcom BAPE hardware
> equalizer of the Dreambox DM920 (BCM7439) and inserts it between the audio decoder and the
> HDMI / S/PDIF outputs. 8-band parametric EQ with presets, plus an automatic level control
> ("ad brake") that measures loudness (ITU-R BS.1770) and attenuates when audio gets clearly louder
> than the programme. Verified by measuring the audio before and after the EQ inside the chip.

## Funktionen

- **8 Bänder** (60 Hz … 15 kHz, Shelf + Glockenfilter), je ±12 dB, Änderungen sofort hörbar
- **Wie ein echter EQ:** Bass anheben macht den Bass lauter, der Rest bleibt unverändert
- **Voreinstellungen:** Neutral, Mehr Bass, Sprache/Dialog, Loudness, Mehr Höhen, Nachtmodus
- **Übersteuerungsschutz** (optional): senkt beim Anheben automatisch so weit ab, dass die Gesamtverstärkung
  ≤ 0 dB bleibt. Ohne Schutz begrenzt die Hardware bei Vollaussteuerung sauber (kein Überlauf, gemessen)
- **Gesamtpegel** zum zusätzlichen Absenken
- **Kompressor** (Lautstärke-Automatik, *leicht / mittel / stark*): misst laufend die Lautheit und senkt
  ab, wenn es deutlich lauter wird als das laufende Programm – z. B. bei Werbung oder Trailern. Sie senkt nur
  ab, hebt nie an. Live-Anzeige der aktuellen Absenkung im Plugin
- **HDMI-Eingang:** Ton von einem angeschlossenen Gerät (z. B. Apple TV) läuft ebenfalls durch den EQ
  (nicht durch die Kompressor, die gilt nur fürs Fernsehen)
- **Zwei EQ-Profile:** eins fürs Fernsehen, eins für den HDMI-Eingang. Das Modul lädt beim Umschalten
  automatisch das passende – egal ob per Radio-Taste, Menü oder Web-Seite
- **Web-Seite fürs Handy** unter `http://<IP-der-Box>/eq` – EQ live einstellen, Quelle umschalten,
  Kompressor beobachten. Lässt sich auf dem iPhone als App-Symbol auf den Home-Bildschirm legen
- **Pegelanzeige im Frontdisplay** (abschaltbar): links/rechts über die volle Breite unter dem
  Sendernamen – Balken = Mittelwert (RMS), Strich = Spitzenwert, gemessen an dem, was die Box wirklich
  ausgibt (hinter EQ und Kompressor, auch beim HDMI-Eingang)
- **Lautstärke-Kennlinie** (wählbar): die leiseste Stufe der Fernbedienung bis zu 18 dB leiser, volle
  Lautstärke unverändert
- **Radio-Taste → HDMI-Eingang** (abschaltbar): ein Tastendruck statt Blau – 6 – Gelb; zurück mit Exit
- Übersteht Senderwechsel, Wechsel des Tonformats (MPEG ↔ AC3 ↔ DD+-Passthrough), Wechsel zwischen TV
  und HDMI-Eingang, Standby und Neustarts des Audio-Prozessors
- Startet automatisch mit Enigma2, Einstellungen bleiben gespeichert

## Gemessen, nicht geschätzt

Der Treiber enthält eine Mitschnittfunktion (`BAPE_OutputCapture`). Damit wurde das Audiosignal
gleichzeitig **vor und hinter dem EQ im Chip** aufgezeichnet und der Frequenzgang berechnet:

<p align="center"><img src="docs/images/measurement.svg" width="760" alt="Frequenzgang gemessen vs. berechnet"></p>

Messung und Rechnung stimmen auf Zehntel-dB überein (Details: [docs/MEASUREMENTS.md](docs/MEASUREMENTS.md)).

## Voraussetzungen

| | |
|---|---|
| Receiver | Dreambox **DM920** |
| Image | OE 2.5 (getestet mit **New Nigma 2**) |
| Kernel | `3.14-1.17-dm920` |
| Audiotreiber | `bcm7439.ko` Version `20200321-dm920` |
| Zugang | SSH als `root` |

Das Modul bindet sich an interne Strukturen genau dieses Treiberstands. Es prüft beim Laden, ob alles
passt, und verweigert sich andernfalls, statt etwas kaputtzumachen. Andere Boxen (DM900 o. ä.) sind
ungetestet.

## Installation

**Mit fertigem Modul** (aus den [Releases](../../releases)):

```sh
git clone https://github.com/fkb83/dm920-audio-eq.git
cd dm920-audio-eq
mkdir -p dist && cp ~/Downloads/dm920eq.ko dist/
./install.sh <IP-der-Box>
```

**Oder selbst bauen** (braucht nur Docker, siehe [docs/BUILD.md](docs/BUILD.md)):

```sh
./build/build.sh
./install.sh <IP-der-Box>
```

`install.sh` kopiert das Plugin nach `/usr/lib/enigma2/python/Plugins/Extensions/HardwareEQ/`
und startet Enigma2 neu.

## Bedienung

### Am Handy

Im Browser `http://<IP-der-Box>/eq` öffnen (iPhone: *Teilen → Zum Home-Bildschirm*).

<p align="center"><img src="docs/images/web-ui-1.jpg" width="270" alt="Web-Seite: Equalizer"> &nbsp;
<img src="docs/images/web-ui-2.jpg" width="270" alt="Web-Seite: Pegel, Kompressor, Radio-Taste"></p>

Regler ziehen ist sofort hörbar; beim Loslassen wird gespeichert. Mit „EQ fürs Fernsehen / EQ für
HDMI-Eingang“ wählt man das Profil; die Seite folgt von sich aus der Quelle, die gerade läuft. Oben lässt sich zwischen Fernsehen
und HDMI-Eingang umschalten. Die Seite läuft in der Weboberfläche der Box (gleicher Port 80, kein
Passwortschutz – wie die übrige Weboberfläche nur fürs Heimnetz gedacht).

### Am Fernseher

**Blaue Taste → Erweiterungen → Hardware-Equalizer**

| Taste | Funktion |
|---|---|
| ◀ ▶ | Wert ändern (sofort hörbar) |
| Grün | Speichern |
| Rot / Exit | Verwerfen (zurück zum gespeicherten Stand) |
| Gelb | Alle Bänder auf Neutral |
| Blau | EQ an/aus |

Unten zeigt das Plugin, auf welchen Ausgängen der EQ wirkt, die stärkste Anhebung und – bei
eingeschalteter Kompressor – live, ob und wie stark gerade abgesenkt wird.

### Kompressor

| Stufe | setzt ein ab | Verhältnis | max. Absenkung |
|---|---|---|---|
| leicht | 4 dB über Programmpegel | 2:1 | −6 dB |
| mittel | 3 dB über Programmpegel | 3:1 | −10 dB |
| stark | 2 dB über Programmpegel | 5:1 | −15 dB |

Den Programmpegel lernt sie selbst: nach dem Umschalten in 3 s grob, in der ersten Minute zügig, danach
langsam (+0,6 dB/min nach oben, −1,2 dB/min nach unten), damit eine Werbepause nicht als „neuer
Normalpegel“ gelernt wird. Absenken dauert etwa eine halbe Sekunde, zurück geht es mit 1,5 dB/s.
Ein schneller Spitzen-Limiter ist das nicht – kurze Knalle gehen durch.

### Pegelanzeige im Display

<p><img src="docs/images/display-meter.png" width="400" alt="Frontdisplay: Sendername, darunter Pegelanzeige L/R und Kompressor-Balken"></p>

Unter dem Sendernamen zeigt das Farbdisplay der DM920 den Pegel für links (oben) und rechts (unten),
darunter – an Stelle des Fortschrittsbalkens der Sendung – die Absenkung des Kompressors:

| | Bedeutung |
|---|---|
| Balken | Mittelwert (RMS, etwa 300 ms Integrationszeit, wie ein VU-Meter). Skala in dBFS nach AES17 – ein Sinus mit Vollaussteuerung zeigt 0 dB |
| Strich | Spitzenwert (Sample-Peak), bleibt 1 s stehen und fällt dann mit 20 dB in 1,7 s zurück (Rücklaufzeit nach IEC 60268-18) |
| Farben | grün bis −20 dBFS, gelb bis −6 dBFS, rot darüber |
| Kompressor | orangefarbener Balken vom rechten Rand nach links, wie die Gain-Reduction-Anzeige eines Kompressors im Rack. Volle Breite = die größte Absenkung der eingestellten Stufe (leicht 6 dB, mittel 10 dB, stark 15 dB; steht im Balken), halbe Breite also die Hälfte davon. „Kompressor aus“, wenn er abgeschaltet ist oder der HDMI-Eingang läuft |

Beim HDMI-Eingang steht oben „HDMI-Input“, darunter dieselben Balken, unten links die Uhrzeit (ohne
Restzeit, die gibt es dort nicht):

<p><img src="docs/images/display-hdmi-input.png" width="400" alt="Frontdisplay beim HDMI-Eingang"></p>

Sendername, Uhrzeit und Restzeit sind dabei weiß. Passt ein langer Sendername nicht in die Zeile, wird
seine Schrift so weit verkleinert, bis er passt.

Gemessen wird hinter EQ und Kompressor, beim Fernsehen und beim HDMI-Eingang, also das, was die Box
ausgibt (vor der Lautstärke der Fernbedienung). Bei DD+-Passthrough zeigt sie den PCM-Ton des
Analogausgangs. Im Standby ist sie aus. Ein- und ausschalten: im Plugin („Pegelanzeige im Display“) oder
auf der Web-Seite; ausgeschaltet ist das Display wieder wie vorher (Fortschrittsbalken, Farben). Sie aktualisiert 10-mal je Sekunde; das kostet Enigma2 etwa ein Drittel eines der
beiden Prozessorkerne, weil jede Aktualisierung das ganze Bild zum Display überträgt (ausgeschaltet:
nichts, siehe [docs/MEASUREMENTS.md](docs/MEASUREMENTS.md)). Die Anzeige wird in den Display-Bildschirmen des New-Nigma-Layouts eingeblendet
(„Sendername groß oben“), ohne eine Systemdatei zu ändern; bei anderen Display-Layouts bleibt alles, wie
es ist.

### Lautstärke: leiseste Stufe leiser

Die Lautstärke der Fernbedienung reicht bei der Box nur von 0 dB bis etwa −40 dB: Enigma2 übergibt dem
Treiber 63 Stufen, der Treiber macht daraus 0,64 dB je Stufe. Mit „Leiseste Lautstärke zusätzlich leiser
um“ (Plugin) bzw. „Lautstärke ganz leise“ (Web-Seite: aus, 6, 12, 18 dB) streckt das Modul die Skala
nach unten. Volle Lautstärke bleibt gleich, die leiseste Stufe wird um den gewählten Wert leiser,
dazwischen gleichmäßig (in dB). Beispiel 12 dB:

| Lautstärke | vorher | mit 12 dB |
|---|---|---|
| 100 | 0 dB | 0 dB |
| 75 | −10 dB | −13 dB |
| 50 | −20 dB | −27 dB |
| 25 | −31 dB | −40 dB |
| 0 | −40 dB | −52 dB |

Das wirkt ganz am Ende der Kette auf HDMI, S/PDIF (PCM) und Analog; Pegelanzeige und Kompressor sehen
davon nichts. Nach einem Senderwechsel setzt der Treiber kurz seine eigene Lautstärke, das Modul
korrigiert sie innerhalb von etwa 30 ms.

### HDMI-Eingang mit der Radio-Taste

Die Radio-Taste öffnet den HDMI-Eingang (wie *Blau → HDMI → Abspielen* des New-Nigma-Plugins), Exit
kehrt zum Sender zurück. Abschaltbar im Plugin („Radio-Taste schaltet auf HDMI-Eingang“) oder auf der
Web-Seite; dann öffnet sie wieder die Radioliste.

### Wichtig: Ton in der Box decodieren

Der EQ bearbeitet **PCM-Ton**. Wird Ton als Bitstream (Passthrough) ausgegeben, läuft er an EQ, Kompressor
und Lautstärke vorbei – und klingt nur, wenn das angeschlossene Gerät das Format selbst decodiert. Für
einen EQ auf allen Sendern in den Audio-Einstellungen der Box für AC3, AAC und DTS **„Downmix“** wählen,
für **Dolby Digital Plus „multichannel“** (DD+ kennt kein „Downmix“). Den DD+-Schalter gibt es auch im
Plugin und auf der Web-Seite („Dolby Digital Plus in der Box decodieren“).

Bei Mehrkanal-PCM legt der Treiber den Mehrkanal-Ausgang des Decoders auf HDMI. Das Modul leitet HDMI
stattdessen auf den Stereo-Ton hinter dem EQ um – wie Analog und S/PDIF (Modulparameter `mcstereo=1`,
Standard). Hintergrund: Ein Fernseher meldete „unterstützt DD+“, blieb mit DD+-Bitstream aber stumm.

## Wie es funktioniert

Kurzfassung – ausführlich in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md):

```
vorher:   Decoder ──stereo──▶ HDMI-Mixer ──▶ HDMI
nachher:  Decoder ──stereo──▶ Zwischen-Mixer ──▶ BAPE-Equalizer ──▶ HDMI-/S/PDIF-/DAC-Mixer
                               ▲ Lautstärke                           └─▶ Messabgriff
                               └──────────── Kompressor (Kernel-Thread) ◀──┘
```

1. Der Broadcom-Audiotreiber `bcm7439.ko` enthält die komplette *BAPE*-Audio-Engine inklusive
   Equalizer (Glocke, Shelf, Hoch-/Tiefpass, 8 frei programmierbare Biquads) – benutzt sie aber nie.
2. `dm920eq.ko` findet die internen Funktionen per `kallsyms_lookup_name` und den Audio-Kontext des
   Treibers über einen seiner `/proc/stb/audio`-Einträge.
3. Es hält den Decoder kurz an, baut die Kette um und trägt den EQ-Ausgang dort ein, wo der Treiber
   seinen Stereo-Ausgang verwaltet. Dadurch verdrahtet der Treiber bei jedem Formatwechsel selbst den EQ.
4. Das Plugin rechnet die Bänder (RBJ-Biquads) in Festkomma-Koeffizienten um und schreibt sie nach
   `/proc/dm920eq/biquads`. Die Hardware übernimmt sie im laufenden Betrieb.
5. Für die Kompressor hängt ein Abgriff (`BAPE_OutputCapture`) am DAC-Mixer des Treibers. Ein
   Kernel-Thread misst die Lautheit nach ITU-R BS.1770, rechnet die eigene Absenkung heraus und regelt
   die Eingangslautstärke des Zwischen-Mixers; die Mixer-Hardware blendet weich über.
6. Der HDMI-Eingang (zweiter Decoder des Treibers) speist ebenfalls den Zwischen-Mixer; die
   Kompressor regelt nur den TV-Eingang und ruht, solange der HDMI-Eingang läuft.
7. Der Equalizer-Baustein verarbeitet nur für die Ausgänge, die beim Anschließen seines Eingangs schon
   da waren. Hängt der Treiber Ausgänge neu an (DD+-Passthrough zurück, HDMI-Eingang), hält der Thread
   kurz die Decoder an, hängt alle Ausgänge an den EQ und schließt ihn neu an.
8. Alle Treiberaufrufe laufen unter den Sperren des Treibers selbst.

Entladen (`rmmod dm920eq`) stellt den Originalzustand wieder her.

## Versionen

- **1.7.1** – Display beim HDMI-Eingang: „HDMI-Input“, Pegel- und Kompressor-Balken, Uhrzeit (vorher zeigte
  das New-Nigma-HDMI-Plugin dort einen internen Bildschirmnamen).

- **1.7.0** – Dolby Digital Plus: Schalter „in der Box decodieren“ (Plugin, Web-Seite; setzt die
  DD+-Einstellung der Box auf „multichannel“). HDMI bekommt dann Stereo durch EQ, Kompressor und
  Lautstärke-Kennlinie statt Mehrkanal-PCM am EQ vorbei.

- **1.6.1** – Kompressor-Balken skaliert auf die größte Absenkung der eingestellten Stufe (volle Breite =
  6/10/15 dB) statt auf die Pegelskala – kleine Absenkungen sind so deutlich zu sehen. Lange Sendernamen
  bekommen eine kleinere Schrift, statt abgeschnitten zu werden.

- **1.6.0** – „Werbe-Bremse“ heißt jetzt **Kompressor**. Display: Kompressor-Balken (Absenkung, von rechts
  nach links) an Stelle des Fortschrittsbalkens, Farben grün bis −20 / gelb bis −6 dBFS, Sendername,
  Uhrzeit und Restzeit weiß. Neu: leiseste Lautstärke zusätzlich leiser (Lautstärke-Kennlinie nach unten
  gestreckt, `/proc/dm920eq/volume`).

- **1.5.0** – Pegelanzeige links/rechts im Frontdisplay (RMS-Balken und Spitzenwert-Strich), abschaltbar
  im Plugin und auf der Web-Seite. Neu: `/proc/dm920eq/meter`, Display-Bild unter
  `http://<IP-der-Box>/eq/api/lcd`.

- **1.4.0** – Getrennte EQ-Profile für Fernsehen und HDMI-Eingang (Plugin: „Equalizer einstellen für“,
  Web-Seite: Profil-Umschalter). Beim ersten Start übernimmt das HDMI-Profil die TV-Einstellung.

- **1.3.1** – Die Kompressor wirkt nur noch aufs Fernsehen, der HDMI-Eingang läuft nur durch den EQ.

- **1.3.0** – HDMI-Eingang: Der EQ wirkte nach einem Ausflug auf den HDMI-Eingang am HDMI-Ausgang nicht
  mehr (gemessen: 0 dB statt −12 dB). Behoben; außerdem läuft der Ton des HDMI-Eingangs jetzt selbst
  durch EQ und Kompressor. Neu: Web-Seite fürs Handy, Radio-Taste öffnet den HDMI-Eingang. Die
  Kompressor wertet Stille nicht mehr als leises Geräusch.

- **1.2.0** – Stabilität: Die Box konnte einfrieren, wenn der Audio-DSP neu startete, während die
  Kompressor maß (Absturz im Mess-Thread, Treibersperre blieb belegt). Der Messabgriff löste außerdem
  selbst DSP-Abstürze aus, wenn ein DD+-Sender (Passthrough) auf einen AC3-Sender folgte. Und nach jedem
  DD+-Sender wirkte der EQ bis zum Neustart nicht mehr. Alle drei Fehler sind behoben und auf der Box
  nachgestellt und gemessen (siehe [docs/MEASUREMENTS.md](docs/MEASUREMENTS.md)).
- **1.1.0** – echter EQ (Anheben = lauter), Kompressor.
- **1.0.0** – erste Version.

## Repository

| Pfad | Inhalt |
|---|---|
| [`kernel/`](kernel) | Kernelmodul `dm920eq.c` |
| [`plugin/HardwareEQ/`](plugin/HardwareEQ) | Enigma2-Plugin (Python 2.7), Filterberechnung `eqmath.py`, Web-Seite (`webui.py`, `web/`) |
| [`build/`](build) | Docker-Build-Umgebung, Kernel-Vorbereitung mit Prüfsummen |
| [`tools/`](tools) | Koeffizienten-Rechner und Messauswertung |
| [`docs/`](docs) | Architektur, Build, Messungen |

## Haftungsausschluss

Dies ist ein inoffizielles Hobbyprojekt, nicht verbunden mit Dream Property GmbH oder Broadcom.
Es greift in einen geschlossenen Kernel-Treiber ein. Nutzung auf eigenes Risiko – im schlimmsten
Fall startet die Box neu; dauerhaft verändert wird nichts außer dem Plugin-Ordner.
Die Treiber-Interna wurden zur Herstellung von Interoperabilität analysiert; Teile des
Original-Treibers sind nicht enthalten.

## Lizenz

[GPL-2.0](LICENSE)
