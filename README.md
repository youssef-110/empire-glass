# Empire Glass

A look for the Claude desktop app: dark, smoky glass panels over a classical oil painting, Carle Vernet's
*The Triumph of Aemilius Paulus* (1789). Small flocks of birds glide through the open sky in the top-right corner.

![The painting as the theme draws it](docs/preview.jpg)

## Install

In Claude Code:

```
/plugin install empire-glass --marketplace youssef-110/empire-glass
```

Or from a shell:

```
claude plugin marketplace add youssef-110/empire-glass
claude plugin install empire-glass@empire-glass
```

The look applies when a session starts. It shows in the desktop app's Code tab and on mobile. The terminal keeps its
own colours. It is a dark look, and it sets the app to dark mode while it is on.

## How it works

A look can't use pictures, so the painting is redrawn as vector art: a pixel mosaic where each colour is one dashed
line snaking through the cells.

- `hooks/painting.ts` is the base layer: the sky and the incense smoke at full detail, and a soft under-painting
  everywhere else. That soft part is what you see for a moment while the detail loads.
- `hooks/detail-top.ts` and `hooks/detail-bottom.ts` hold the painting again at three times the detail, in 13 strips
  (each Svg is capped at 131,072 characters). They leave the sky and the smoke see-through.
- `hooks/life.ts` is the motion: a small CSS-animated SVG in an interactive frame in the top-right corner, the one
  kind of backdrop layer the desktop app animates. The app decides when it plays: it held frames as wide as the window
  still in testing, and it can hold even this one still when the computer is short of memory. With Reduce Motion on,
  the birds rest out of sight. Either way the painting shows as it is.
- `hooks/register.tsx` sets the colours (warm umber greys, cream text, a gilt accent), the glass, and the message
  bubbles, and stacks the layers.

`tools/` holds the Python scripts that built the layers from a crop of the painting (OpenCV and NumPy; run them with
`uv run --with opencv-python-headless --with numpy python tools/<script>.py`). The header of each generated file names
the commands that made it.

## Credits

The painting is in the public domain: The Metropolitan Museum of Art, Open Access (CC0). The idea comes from the
BennettOS desktop look. The code is MIT licensed.
