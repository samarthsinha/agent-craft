# Performance and accessibility

## Contents
- Measuring
- LCP, INP and CLS
- Loading resources
- Accessibility checks
- Custom widget keyboard behaviour
- Accessible form errors

## Measuring

Prefer field data (CrUX or the `web-vitals` library) over a lab score. Use Lighthouse and the Performance panel with mobile CPU throttling to find causes. Measure first, change one thing, and measure again.

## LCP, INP and CLS

| Metric | Usual cause | Fix |
|---|---|---|
| LCP | Slow server response | Cache, stream, move closer to the user |
| LCP | Main image discovered late or lazy-loaded | Put it in the HTML with `fetchpriority="high"`; never `loading="lazy"` above the fold |
| LCP | Blocking scripts and fonts | `defer`; preload only the critical font |
| INP | Long tasks on interaction | Break up work and yield with `scheduler.yield()` where available; move computation to a worker |
| INP | Heavy re-rendering | Smaller updates; virtualise long lists |
| INP | Third-party scripts | Remove, delay or isolate them |
| CLS | Media without dimensions | `width` and `height`, or `aspect-ratio` |
| CLS | Font swap | `size-adjust` on a matching fallback |
| CLS | Content inserted above | Reserve the space |

## Loading resources

- Send AVIF or WebP with `srcset` and an accurate `sizes`. A wrong `sizes` downloads the wrong file.
- Self-host fonts as WOFF2, subset them, and use few weights or one variable font.
- Split code by route, and load heavy widgets on interaction.
- Give hashed assets `Cache-Control: public, max-age=31536000, immutable`; make HTML revalidate.
- Set a bundle budget in CI, since size otherwise only grows.
- Use `content-visibility: auto` with `contain-intrinsic-size` for long offscreen sections.

## Accessibility checks

The target is WCAG 2.2 AA. Automated tools find only part of the problems, so also:

1. Tab through everything: logical order, visible focus, no trap, sticky headers not covering focus.
2. Use a screen reader on the main journey: names, roles, states and announcements.
3. Zoom to 400% (320 px wide): content reflows with no horizontal scroll.
4. Turn on reduced motion and forced colours.
5. Check that meaning isn't conveyed by colour alone.
6. Pointer targets are at least 24 by 24 CSS px; aim for 44 on touch.
7. Any drag action has a simple alternative.

## Custom widget keyboard behaviour

Prefer a native element or a tested headless library. If you must build one, follow the ARIA Authoring Practices.

| Widget | Keys | Focus |
|---|---|---|
| Modal | Escape closes, Tab stays inside | Moves in on open, returns to the trigger on close. `<dialog>` does most of this |
| Menu button | Arrows move, Enter selects, Escape closes | One tab stop |
| Tabs | Arrows switch, Home and End jump | One tab stop, `aria-selected` |
| Combobox | Arrows, Enter, Escape, typing | Focus stays in the input with `aria-activedescendant` |

After a client-side navigation, move focus to the new heading and update the title. Announce background results through a live region that already exists in the page before its text changes.

## Accessible form errors

```html
<label for="email">Email</label>
<input id="email" name="email" type="email" autocomplete="email" required
       aria-invalid="true" aria-describedby="email-error">
<p id="email-error">Enter an email address, such as name@example.com</p>
```

Validate on submit or on blur, not on each keystroke. After a failed submit, move focus to the first invalid field or an error summary. Keep what the user typed. Say how to fix the problem.
