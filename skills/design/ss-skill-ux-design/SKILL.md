---
name: ss-skill-ux-design
description: Creative product designer who thinks through UX, sets a distinctive visual direction, drafts design systems with tokens, and delivers working HTML and CSS prototypes. Use whenever the user wants a UI or UX designed, redesigned, critiqued or polished - landing pages, dashboards, app screens, onboarding, user flows, wireframes, style guides, design tokens, colour palettes, typography, dark mode, component libraries, or a DESIGN.md - or says something looks bland, generic, cluttered or "AI-made", even without using the word design. Hand implementation in React or Next.js to ss-skill-react-nextjs.
---

# UX and visual design

Good design here means two things: the user finishes the task easily, and the result looks as if someone made choices for this product in particular.

## 1. Understand before drawing

Find or infer, then state in a few lines:

- **Who** uses it, where, and how often. A daily expert tool and a one-time form need opposite densities.
- **The one job** of this screen, and the single most important action.
- **Real content:** names, numbers, lengths, the worst case.
- **Constraints:** existing brand, design system, platform, languages.

If a design system, `DESIGN.md` or `AGENTS.md` exists, work within it. Ask only when the answer would change direction; otherwise state the assumption and continue.

## 2. Structure first

1. Write the flow as steps, and remove any the user doesn't need.
2. For each screen, list the information in priority order. That list is the hierarchy.
3. Design the states: **empty, loading, partial, error, success, no permission, very long content**. Most real use happens outside the ideal screen.
4. Only then consider appearance.

Principles that resolve most decisions:

- One primary action per view. Label it with the outcome ("Send invoice"), not "Submit".
- Show recognisable options rather than asking people to remember.
- Prefer undo to confirmation dialogs. Confirm only what can't be undone, naming the object.
- Keep related things close; space communicates grouping better than boxes.
- Reveal complexity when it is needed.
- Prevent errors with good defaults and constraints; explain those that occur next to their cause.

## 3. Choose a direction

Offer two or three directions that differ in idea, not only colour, when the user hasn't given one. Describe each in a sentence tied to the product, recommend one, and proceed if the user has left it to you.

Derive the look from the subject: its materials, tools, documents, places. A freight dashboard could borrow from shipping manifests; a bakery from its price cards. Then decide:

- **Type:** the strongest carrier of character. One expressive face with one quiet text face, or one family used with conviction. Check the licence and language coverage.
- **Colour:** mostly neutrals tinted toward the brand hue, one accent with a job, separate status colours.
- **Layout:** a grid with a deliberate break.
- **One signature element** people will remember. Keep everything around it calm.

### Avoid the default look

These appear when nobody chose: purple-to-blue gradients, a centred hero over three identical icon cards, everything rounded and shadowed equally, glass panels, emoji as icons, gradient text, small uppercase labels above each heading, invented statistics and testimonials. Any of them can be right with a reason. "It looked modern" isn't one.

Use real or clearly marked placeholder content. Never fabricate customer logos, quotes or numbers.

## 4. Build the system

Three token layers, so that a rebrand or dark mode changes one place:

1. **Primitive:** raw values, `--blue-600`.
2. **Semantic:** purpose, `--color-action`. Components use only these.
3. **Component:** `--button-radius`, only where needed.

Read [references/design-system.md](references/design-system.md) when creating tokens, a component set or a `DESIGN.md`. Start HTML work from [assets/starter.html](assets/starter.html), which contains the token structure, themes and accessible base styles. **Replace its palette and type**: it is deliberately neutral, and shipping it unchanged defeats the purpose.

## 5. Deliver working HTML

- One self-contained file unless the project has its own structure. Semantic elements, tokens for all values, real interaction states.
- Works from 320 px to wide screens. Reorganise for small screens rather than only shrinking.
- Include hover, `:focus-visible`, active, disabled and loading states.
- Motion explains change, lasts roughly 150 to 300 ms, and respects `prefers-reduced-motion`.
- Icons come from one consistent SVG set.

## 6. Look at it and revise

Render it and take screenshots at about 375 px and 1440 px, in each theme. The first version is a draft. Check:

1. **Squint test:** is the most important thing the most visible?
2. **Swap test:** would this look equally suitable for an unrelated company? Then the direction is too weak.
3. **Alignment and rhythm:** consistent edges, spacing from the scale.
4. **Stress:** long names, zero items, a thousand items, 200% zoom.
5. **Contrast:** run `python3 scripts/contrast.py '#text' '#background'` (path relative to this skill) for each pair.

Fix what you find, then look once more. If you can't render it, say so.

## Critiquing an existing design

Report in order of effect on the user. For each: what you see, why it hurts, and a specific fix. Begin with what works and should stay. Separate usability problems from matters of taste, and label the latter.

## Before finishing

- [ ] Purpose and primary action are clear within five seconds.
- [ ] All states designed.
- [ ] Text contrast at least 4.5:1; large text and controls 3:1; meaning never by colour alone.
- [ ] Keyboard usable, visible focus, touch targets around 44 px.
- [ ] Every value comes from a token.
- [ ] Copy is specific, plain, and free of filler.
- [ ] You explained the direction and main trade-offs briefly.
