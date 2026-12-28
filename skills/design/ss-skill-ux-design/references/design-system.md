# Building a design system

## Contents
- Scope
- Colour
- Typography
- Space, shape and elevation
- Motion
- Components
- DESIGN.md template
- Governance

## Scope

Audit first: collect the colours, sizes and components already in use, and merge near duplicates. Build only what current screens need. A system of eight well-made components gets used; one of sixty half-finished ones does not.

## Colour

- Build scales in OKLCH. Equal lightness steps look equal, which HSL doesn't provide. Reduce chroma at both ends of the scale.
- Tint neutrals slightly toward the brand hue.
- Name by purpose, in pairs that are known to pass contrast: `surface` and `on-surface`, `action` and `on-action`.
- Minimum roles: background, surface, raised surface, text, muted text, border, strong border (inputs need 3:1), action, action hover, on-action, focus ring, and success, warning, danger and info, each with a subtle background.
- **Dark mode isn't inversion.** Use a dark grey rather than pure black, show elevation through lighter surfaces, and reduce the chroma of accents.
- Chart colours form a separate palette, distinguishable with colour vision deficiency.

## Typography

- Choose a ratio to suit density: about 1.2 for applications, 1.25 to 1.333 for marketing pages.
- Body text at least 16 px, line height 1.5 to 1.65, line length 45 to 75 characters.
- Large headings need tighter line height (1.0 to 1.2) and slightly negative tracking.
- Use tabular numerals in tables: `font-variant-numeric: tabular-nums`.
- Limit weights to two or three. Create hierarchy with size, weight and colour, not all three at once.
- Use `text-wrap: balance` for headings and `pretty` for paragraphs.

## Space, shape and elevation

- Use a 4 px base: 4, 8, 12, 16, 24, 32, 48, 64, 96. Space inside a group is smaller than space between groups.
- Radius expresses character, so pick a small set. Nested corners: inner radius equals outer radius minus padding.
- Use at most three elevations, each with a meaning: raised, overlay, modal. Prefer a border or surface change to a shadow.

## Motion

| Token | Value | Use |
|---|---|---|
| Fast | 120 ms | Hover, press |
| Base | 200 ms | Menus, toggles |
| Slow | 320 ms | Panels, page elements |

Ease out on entry, ease in on exit, and make exits faster. Never delay the user's task for an animation.

## Components

Specify each one like this:

```markdown
### Button
**Use** to perform an action. For navigation use Link.
**Variants** primary (one per view), secondary, quiet, danger
**Sizes** small 32 px, medium 40 px, large 48 px
**States** default, hover, focus-visible, active, disabled, loading (keeps its width)
**Content** verb plus object; no full stop; sentence case
**Accessibility** native button; loading sets aria-busy; icon-only requires a name
**Tokens** --color-action, --color-on-action, --radius-control
**Avoid** two primary buttons side by side
```

A sound first set: button, link, text field, select, checkbox and radio, dialog, notification, table, tabs, empty state, skeleton.

## DESIGN.md template

Place this at the repository root, so people and agents share the same rules.

```markdown
# Design system: <product>

## Idea
<One paragraph: who it is for, how it should feel, and what it takes that from>

## Principles
1. <A principle that settles real arguments, e.g. "Density over decoration: operators scan, they don't browse">

## Tokens
Source of truth: <path>
| Role | Light | Dark | Use |

## Typography
| Role | Font | Size and line height | Weight |

## Layout
Grid, breakpoints, spacing rules

## Components
<Specifications, or a link>

## Voice
<Tone, with a before and after example>

## Do and don't
- Do <specific>
- Don't <specific, with the reason>
```

## Governance

Keep one source of truth, and generate the others from it. The W3C Design Tokens JSON format is suitable for exchange between design tools and code. Version changes, deprecate before removing, and lint for raw hex values in components.
