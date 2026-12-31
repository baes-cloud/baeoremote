# BæoSound

A B&O Essence–inspired Sonos controller for a 480×480 round ESP32-S3 knob display
(ST7701S RGB panel, CST816 touch, rotary encoder), running ESPHome 2026.9 + LVGL 9.

![BæoRemote screens](docs/screens/overview.png)

<sub>Rendered from the firmware's own layout values, fonts and colours (`docs/render_screens.py`), not screen captures; the album art is a stand-in.</sub>

## Two remotes, one source
| Device | Drives | Volume |
|---|---|---|
| `rotary-display-1` (10.0.1.122) | Bedroom, as a plain bedside clock (`rotary-display-1-media.yaml`) | Bedroom only |
| `rotary-display-2` (10.0.1.50) | Bedroom | Bedroom only (mounted upside down: `flip`, LVGL rotation 180) |

`rotary-display-1` was the Club knob until December 2026. Its Club build (`rotary-display-1.new.yaml`, volume moves every room grouped with Club) can still be generated.

`rotary-display-1-media.yaml` is the build it runs now (`tt/assemble.py 1m`): a plain bedside clock with Bedroom now-playing, no home or pick pages, plus a listen-only Bluetooth proxy for Bermuda. It needs the 16 MB flash layout, so the first flash is over USB. **Never send the 4 MB `rotary-display-1.new.yaml` over Wi-Fi to a knob on this layout.**

`tt/assemble.py` builds both from the same files; only the identity and the `player`, `room_name`, `group_vol` and `has_tv` substitutions differ.

## Screens
- **Now playing (Nocturne)**: smoked glass over a soft blur of the current album art. Clock, then the room (and who it is grouped with), title and artist in the middle, a thin volume ring round the edge and a fainter track-progress hairline just inside it. When Club is on the TV input it shows the Plex / Google TV title and poster, or "ABC" for iview.
- **Pick to play**: with nothing playing, any touch, turn or press (and waking the night clock by hand) shows three little LPs with cover art: PDM London 2026, PDM Welcome to Paradise, Dimitri In The House Of Love, Dimitri Boiler Room, Gay FM. Turn or swipe to browse, tap a side LP to bring it in, press or tap the middle one to play, hold to go back. It closes itself after 20 s or when music starts. The picks live in `script.rotary_play` and `tt/covers/`.
- **Volume**: turning the knob swaps the title for a large volume numeral and lights the ring.
- **Idle**: after 3 minutes the face dims if music is playing, otherwise a dim amber Manrope clock on near-black at *Night Brightness* ([spec](docs/BaeoRemote%20Face%20A%20Spec.pdf)).

## Controls
| Input | Action |
|---|---|
| Turn | Volume (hold + turn = scrub) |
| Press | Play / pause (nothing to resume: open Pick to play) |
| Double press | Next track |
| Triple press | Previous track |
| Hold (0.8 s, then let go) | Stop music on every speaker (a Sonos on its TV input is left alone) |

### Home pages (`has_home`)
Each build has its own page list (substitution `pg`): Club = Media · Climate · Blinds · Lights, Bedroom = Media · Lights · Elsewhere · Climate. They sit side by side, the ring is a speedometer (-140° to 140°, from by the B of BÆOSOUND to by the D) and four page dots sit in an arc in its gap. The dots are status lights too: white while music plays, sea or blush while the aircon runs, mist while a blind is open, yellow while the Club lights are on.

| Input | Media | Climate · Blinds · Lights |
|---|---|---|
| Turn | Volume (silent: browse Pick to play) | Setpoint · the picked blind to its next stop (Closed, 25, 50, 75, Open) · brightness of lights already on |
| Press | Play / pause (silent: play the LP) | Aircon on/off · open or close (stop if moving) · Club lights all on/off |
| Hold | Menu | Menu (hold again: back to Media) |
| Swipe | Next / previous page | Next / previous page |
| Tap | Side LP / middle LP | Chips (mode, fan, Scenes); on Blinds, a pane picks Sofa or Sheer and the stops down the middle send it there |

Blinds is a split screen with no arc: Sofa (blackout) on the left and Sheer on the right, each a tall window pane with the blind drawn down to its real height. The picked one has a thick sea-glass frame and a filled name pill, the other dims. A sea-glass line marks where a turned or tapped target is heading. The home pages sit on a graphite ground over the album art, with 64 px chips.

Bedroom knob: **Lights** drives `light.rotary_bedroom` (turn = brightness of the dimmable lamps already on, press = all on / off) with four tiles to toggle Lamps (`light.rotary_bed_lamps`), Lights, LED and Candles. **Elsewhere** has Bathroom, Office, Club and Kitchen tiles, lit while `binary_sensor.rotary_zone_*` is on: tap toggles a room (`script.rotary_zone`), press turns all four off (`script.rotary_zones_off`). **Climate** is `climate.bedroom_heater_thermostat` (10 to 25 °C, press = heat on / off, no mode or fan chips). Tiles are yellow when on.

Pages go back to Media after `number.club_rotary_display_1_return_to_media_after` (20 s), never while a blind is moving. Setpoint and blind moves are sent when the turning stops. `cover.blinds` (Sofa) reports inverted, so the firmware flips its position. Brightness goes through `script.rotary_light_step`. Mockups: https://claude.ai/artifact/7BQFyc2A6B4sLvNy4aWzm9

Actions show a short line in place of the artist ("NEXT", "LET GO TO STOP ALL", "ALL MUSIC STOPPED"). Screen taps only wake the display. The work-alarm popup comes from the base config and is unchanged.

## Touch
The CST816 touch chip's reset is P0 on the PCF8574 (Elecrow's pin map), pulsed at boot so an OTA restart can't leave it deaf. `components/cst816` is the ESPHome 2026.9 driver with the 2026.11 guard against the chip's idle all-0xFF frames, which the stock 2026.9 driver read as a finger held down at (479,479) that swallowed real taps. Drop the local copy once ESPHome is on 2026.11 or later. Touch down / up are logged at DEBUG under `tap`.

## Layout
- `rotary-display-1.yaml`: the original device config. It provides the display/SPI setup, alarm popup, numbers and base settings.
- `tt/body.yaml`, `tt/tail.yaml`: the BæoRemote scripts, fonts, sensors and LVGL page.
- `tt/assemble.py`: splices them into `rotary-display-1.new.yaml` and `rotary-display-2.new.yaml` (generated, git-ignored).
- `ha/rotary_remote.yaml`: the Home Assistant package with `script.rotary_volume` (group volume) and `script.rotary_stop_all`. Lives in `/config/packages/`.
- `components/cst816`: the patched touch driver (see Touch).
- `docs/`: night-face spec, screen renders and the script that makes them.

## Build
```bash
cp secrets.example.yaml secrets.yaml   # fill in
python tt/assemble.py 1m         # bedside knob, rotary-display-1-media.yaml
python tt/assemble.py 2          # Bedroom knob, rotary-display-2.new.yaml
esphome run rotary-display-1-media.yaml --device 10.0.1.122 --no-logs
esphome run rotary-display-2.new.yaml --device 10.0.1.50 --no-logs
```
Deploying to Home Assistant's ESPHome add-on means copying `rotary-display-1-media.yaml` and `rotary-display-2.new.yaml` over `/config/esphome/rotary-display-N.yaml`. The add-on's `secrets.yaml` needs the `rotary_*` and `rotary2_*` keys.
