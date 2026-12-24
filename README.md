# E-paper Image

A Home Assistant helper that turns any camera or image entity into a picture an
e-paper panel can show: fitted to the panel's size and dithered to the colours
it has. Battery-powered frames, for example with ESPHome, can then download a
finished PNG instead of decoding and dithering a photo themselves.

It works with anything that shows a picture in Home Assistant: a photo
slideshow such as [Album Slideshow](https://github.com/eyalgal/album_slideshow),
a weather radar camera, a doorbell snapshot or an image entity.

## Installation

HACS: add this repository as a custom repository (category *Integration*) and
install **E-paper Image**. Or copy `custom_components/epaper_image` into your
`config/custom_components` folder. Restart Home Assistant.

## Setup

**Settings → Devices & services → Helpers → Create helper → E-paper Image**,
then pick the camera or image entity to show. Add one helper per panel; several
helpers can use the same picture with different sizes or colours.

The helper's entities sit on the source's device, or on a device of their own
when the source has none.

| Entity | Default | Description |
|---|---|---|
| Image **E-paper** | | The picture for the panel, as a PNG |
| Number **E-paper width** | 800 | The panel's width in its own pixels (16–4096) |
| Number **E-paper height** | 480 | The panel's height in its own pixels (16–4096) |
| Select **E-paper colors** | Black and white | The colours the panel can show |
| Number **E-paper brightness** | 100 % | Brightness before dithering (0–200 %) |
| Number **E-paper contrast** | 100 % | Contrast before dithering (0–200 %) |

Colours: black and white, 4 greys, black/white/red, black/white/yellow,
black/white/red/yellow, 6 colours (Spectra 6) and 7 colours (ACeP).

For a portrait panel, set the size the way the picture should be shown, for
example 480 × 800, and let the device rotate its display.

Dithered photos often look darker on paper than on a screen. If they do, try a
brightness of about 120 % and a contrast of about 110 %.

## How it works

- The picture is scaled to fill the panel and cropped in the middle where the
  aspect ratios differ. Transparent parts become white.
- Brightness and contrast are changed with Pillow's `ImageEnhance`, when they
  are not 100 %.
- It is dithered with Pillow's Floyd–Steinberg to exactly the panel's colours
  and saved as a palette PNG with the smallest bit depth: 1 bit for black and
  white, 2 bits for up to four colours, 4 bits for more.
- When the source's state changes and its picture is really different, the
  image's state (its last update) changes too. Each picture is rendered once per
  setting, when something fetches it.

## Showing it on a device

The image's `entity_picture` attribute is its address, with a short-lived token
that Home Assistant renews every few minutes. A device reads the attribute and
downloads the picture straight away; it needs no login. With ESPHome:

```yaml
text_sensor:
  - platform: homeassistant
    id: photo_path
    entity_id: image.living_room_slideshow_e_paper
    attribute: entity_picture
    on_value:
      - online_image.set_url:
          id: photo
          url: !lambda 'return "http://homeassistant.local:8123" + x;'

image:
  - platform: online_image
    id: photo
    url: http://homeassistant.local:8123/
    format: PNG
    type: BINARY
```

Use the address and port your Home Assistant answers on in your network.

## Development

```sh
pip install -r requirements_test.txt
pytest
```
