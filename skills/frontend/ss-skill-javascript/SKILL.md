---
name: ss-skill-javascript
description: Expert web platform fundamentals - semantic HTML, modern CSS and Tailwind, JavaScript and strict TypeScript, accessibility, responsive layout, forms, browser APIs, Core Web Vitals, bundling with Vite, and testing with Vitest and Playwright. Use whenever the task creates or edits .html, .css, .js or .ts files, builds a page, component, form, modal or layout, fixes a styling, responsive or cross-browser bug, or improves page speed or accessibility, in any framework or none. For React or Next.js also use ss-skill-react-nextjs; for visual direction use ss-skill-ux-design.
---

# HTML, CSS, JavaScript and TypeScript

Use the platform first. The browser already provides dialogs, disclosure, validation, focus handling and layout that are more accessible and smaller than any replacement.

**Project rules first.** Follow the repository's `AGENTS.md` and existing conventions where they differ from this skill. If ss-global-guidelines is available and not yet loaded, read it too: it holds the shared rules on scope, errors, security, tests and what counts as done.

## 1. Order of preference

HTML before CSS, CSS before JavaScript, a browser API before a library. Check the project's browser support target before using a newer feature, and use features that are Baseline widely available without a fallback.

## 2. HTML

- **`button` acts, `a` navigates.** A clickable `div` has no focus, no keyboard support and no role.
- One `h1`, then headings in order. Use landmarks: `header`, `nav`, `main`, `footer`.
- Every input has a visible `label`. A placeholder is not a label; it disappears when needed.
- Set `type`, `autocomplete` and `inputmode`. They decide the mobile keyboard and autofill.
- Every `img` has `alt` (empty if decorative) plus `width` and `height` to prevent layout shift.
- Use `<dialog>` with `showModal()` for modals, the `popover` attribute for menus and tooltips, `<details>` for disclosure.
- Add ARIA only where no native element fits. Wrong ARIA is worse than none.

## 3. CSS

- Put design values in custom properties. Components use **semantic** tokens (`--color-text-muted`), never raw colours.
- Use Grid for two dimensions, Flexbox for one, and `gap` rather than margins between siblings.
- Use **container queries** for components and media queries for the page. A card should respond to the column it sits in, not to the screen.
- Use logical properties (`margin-inline`, `padding-block`) so right-to-left works.
- Use `rem` for type and spacing. Fluid type with `clamp()` must include a `rem` part, or zoom fails.
- Control precedence with `@layer` instead of `!important`.
- `min-width: 0` on a flex or grid child fixes most unexpected overflow.
- Use `100dvh`, not `100vh`, for full-height mobile layouts.
- Animate only `transform` and `opacity`, and respect `prefers-reduced-motion`.
- Never remove a focus outline without a visible replacement on `:focus-visible`.

With Tailwind 4, configuration lives in CSS through `@theme`. Never build class names from strings (`bg-${color}-500`), since the compiler can't see them. Extract a component when a class list repeats, rather than reaching for `@apply`.

## 4. TypeScript

- Turn on `strict` and `noUncheckedIndexedAccess`. New files are TypeScript unless the project is plain JavaScript.
- Use `unknown` rather than `any`, then narrow. An `as` cast is a claim the compiler doesn't check.
- **Types vanish at runtime.** Validate API responses, form data, URL parameters and storage with a schema such as Zod, and derive the type from the schema.
- Model state as a discriminated union so impossible states can't be written:

```ts
type Load<T> =
  | { status: "loading" }
  | { status: "error"; error: Error }
  | { status: "ready"; data: T };
```

- Use `satisfies` to check a constant without widening it, and `as const` objects in place of `enum`.
- Exhaustively check unions by assigning the remaining value to `never`.

## 5. JavaScript

- `fetch` doesn't reject on 4xx or 5xx. Check `response.ok`, set a timeout, and support cancellation:

```ts
async function getOrder(id: string, signal?: AbortSignal): Promise<Order> {
  const timeout = AbortSignal.timeout(8_000);
  const response = await fetch(`/api/orders/${encodeURIComponent(id)}`, {
    signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
  });
  if (!response.ok) {
    throw new Error(`Loading order failed with status ${response.status}`);
  }
  return OrderSchema.parse(await response.json());
}
```

- Run independent work with `Promise.all`; use `allSettled` when partial results are useful. Never leave a promise unhandled.
- Cancel the previous request when typing triggers searches, or a slow old response overwrites a newer one.
- Clean up listeners, observers and timers, conveniently with one `AbortController` signal.
- Use `Intl` for dates, numbers, currency and plurals.
- Use `??` for defaults. `||` also replaces `0` and `""`.
- Keep shareable state such as filters and tabs in the URL.

## 6. Security

- Never pass untrusted data to `innerHTML`. Use `textContent`, or sanitise with DOMPurify where rich text is required.
- Don't store session tokens in `localStorage`. Use `HttpOnly` cookies.
- Everything in the bundle is public, including "hidden" keys.
- Set a Content Security Policy, and validate `event.origin` on `postMessage`.

## 7. Build with Vite

- **Vite removes types without checking them.** Run `tsc --noEmit` in CI and before the build, or type errors reach production.
- Only variables starting with `VITE_` reach client code, and they are public and fixed at build time. Never give a secret that prefix, and don't widen `envPrefix`.
- Development serves separate modules and the build bundles them, so test the result with `vite build` and `vite preview`, not only the dev server.
- Set `build.target` from the browsers you support. It converts syntax only; missing APIs need a polyfill.
- Split code with dynamic `import()` at routes and heavy widgets. Add manual chunks only after looking at a bundle report.
- Set `base` when the app isn't served from the domain root.
- Use `server.proxy` for a local API instead of relaxing CORS on the server.
- Import assets, or use `new URL("./file.svg", import.meta.url)`, so they get hashed names. Files in `public/` don't.
- Upload source maps to the error tracker (`build.sourcemap: "hidden"`) rather than publishing them.
- Keep an existing project's bundler unless changing it is the task.

## 8. Quality

Targets, at the 75th percentile of real users: **LCP at most 2.5 s, INP at most 200 ms, CLS at most 0.1**.

Read [references/performance-and-accessibility.md](references/performance-and-accessibility.md) when auditing or fixing speed or accessibility, or building a custom interactive widget.

Test logic with Vitest, components through roles and labels with Testing Library, and critical journeys with Playwright plus an axe scan. Locate elements by role; if you can't, neither can a screen reader.

## Before finishing

- [ ] Works with keyboard alone, with visible focus.
- [ ] Checked at 320 px, 768 px and 1440 px, and at 200% zoom.
- [ ] Loading, empty, error, long-text and slow-network states exist.
- [ ] Contrast is at least 4.5:1 for text and 3:1 for large text and controls.
- [ ] Type check, lint and tests pass, and the browser console is clean.
- [ ] You looked at the rendered result, or said you couldn't.
