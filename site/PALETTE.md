# Beararchy palette

Dark take on the Herdr config's sage green. Adopted as the Beararchy brand palette (2026-12-05). Source of truth is `build.mjs`; this is the readable copy.

| Role | Hex | Use |
|---|---|---|
| bg | `#121b14` | page |
| bg-deep | `#0e1610` | deep surfaces |
| field-bg | `#0b110d` | hero canvas |
| surface / surface-2 | derived from bg and text | pill, buttons, code |
| text | `#e3eee1` | body |
| headline | `#eef0c8` | h1, h2 |
| brand | `#7fcf8e` | accent, primary button, links |
| field ramp | `#2b4a32` `#4c8a58` `#7fcf8e` `#aee3b8` `#d6f3db` | dim, mid, lit, hover, crest |

Text, soft text and brand text are contrast-checked at build time (4.5:1 against bg and surface).
