---
name: ss-skill-react-nextjs
description: Expert React 19 and Next.js App Router development - Server and Client Components, hooks, state management, data fetching, caching and Cache Components, Server Actions, forms, Suspense and streaming, routing, authentication checks, performance, and testing. Use whenever the task touches .jsx or .tsx files, a next.config file, or a React or Next.js project, including hydration errors, infinite re-renders, stale data, slow pages, useEffect problems, and Next.js version upgrades, even if the user just asks for "a dashboard page" or "a component" in such a project.
---

# React and Next.js

**Project rules first.** Follow the repository's `AGENTS.md` and existing conventions where they differ from this skill. If ss-global-guidelines is available and not yet loaded, read it too: it holds the shared rules on scope, errors, security, tests and what counts as done.

## 1. Establish versions first

Read `package.json`: Next major version, React version, App or Pages Router, `cacheComponents` in the Next config, React Compiler, styling and data libraries. **Caching behaviour differs by major version and by that flag**, and most wrong Next.js code comes from mixing generations.

Current in December 2026: Next.js 16.5, React 19.3, Tailwind 4, TypeScript 7. If the project has version-matched docs in `node_modules/next/dist/docs/`, prefer them to memory.

| Next.js | What to know |
|---|---|
| 14 | `fetch` cached by default; `params` is synchronous |
| 15 | `fetch` not cached by default; `params`, `searchParams`, `cookies()` and `headers()` are promises |
| 16 | Turbopack default; `middleware.ts` renamed `proxy.ts`; `next lint` removed; `cacheComponents` replaces the segment configs `dynamic`, `revalidate` and `fetchCache` |

Read [references/nextjs-app-router.md](references/nextjs-app-router.md) for any Next.js data, caching, mutation or auth work.

## 2. Component design

- **Server Component by default.** Add `"use client"` only for state, effects, event handlers or browser APIs, and place it as low in the tree as possible: everything imported below it ships to the browser.
- Pass Server Components into Client Components as `children` to keep them on the server.
- Compose rather than add flags. Three or more booleans usually mean several components.
- Keep components close to where they are used, in feature folders. Promote to shared on the second real use.
- Use native elements or a headless library (Radix, React Aria, Base UI) for complex widgets, since accessibility there is difficult.

## 3. State

Put each kind of state in its right place:

| Kind | Where |
|---|---|
| Can be calculated from props or state | Nowhere. Calculate it while rendering |
| Filters, tabs, page, selection to share | The URL |
| Server data | Server Components, or TanStack Query on the client |
| Local interaction | `useState`, or `useReducer` for linked transitions |
| Theme, session, locale | Context, with values that change rarely |
| Complex client-wide state | A small store such as Zustand, once the above aren't enough |

Copying server data into a client store creates two sources of truth.

## 4. Effects

An effect synchronises with something **outside** React: a subscription, a DOM API, a timer. It isn't for:

- Derived data: calculate it during render.
- Responding to a click: put it in the handler.
- Resetting state when a prop changes: give the component a `key`.
- Fetching: use a Server Component or a query library. Hand-written fetch effects race and lack caching.

When you do need one, clean up fully, and list honest dependencies. Silencing the lint rule hides a stale value bug.

## 5. Forms and mutations

```tsx
"use client";

import { useActionState } from "react";
import { createProject, type CreateProjectState } from "./actions";

const initialState: CreateProjectState = { status: "idle" };

export function CreateProjectForm() {
  const [state, action, pending] = useActionState(createProject, initialState);
  const error = state.status === "invalid" ? state.fieldErrors.name : undefined;

  return (
    <form action={action}>
      <label htmlFor="name">Project name</label>
      <input
        id="name"
        name="name"
        required
        defaultValue={state.status === "invalid" ? state.values.name : ""}
        aria-invalid={error ? true : undefined}
        aria-describedby={error ? "name-error" : undefined}
      />
      {error ? <p id="name-error">{error}</p> : null}
      <button type="submit" disabled={pending}>
        {pending ? "Creating…" : "Create project"}
      </button>
    </form>
  );
}
```

Use `useOptimistic` where failure is rare and easy to undo, never for payments. For long client-side forms use React Hook Form with a shared Zod schema.

## 6. Performance

- Look for the cause with the React Profiler before optimising.
- If the React Compiler is on, don't add `useMemo`, `useCallback` or `memo` by hand. If it is off, add them only where profiling shows a benefit.
- Move state down to the component that uses it. That fixes more re-rendering than memoisation does.
- Use stable IDs as keys. An index key corrupts state when the list changes order.
- Virtualise lists beyond a few hundred rows. Use `useDeferredValue` or `useTransition` for heavy updates.
- Start independent requests together. Sequential `await`s create a waterfall.

## 7. Common failures

| Symptom | Cause |
|---|---|
| Hydration mismatch | `Date.now()`, random values, locale formatting or `window` during render; invalid HTML nesting |
| Infinite loop | An effect sets state it depends on, or depends on an object created each render |
| Stale value in callback | Missing dependency |
| Page unexpectedly fully dynamic | Request data read high in the tree, outside a Suspense boundary |
| "Functions cannot be passed to Client Components" | Pass a Server Action, or move the handler to the client |
| Secret in the bundle | Server module imported by a client file. Add `import "server-only"` |

## 8. Testing

Vitest and Testing Library for client components, querying by role. Playwright for journeys, and for async Server Components, which unit test tools support poorly. Mock the network with MSW, not your own modules.

## Before finishing

- [ ] `"use client"` only where needed; no secrets reachable from client code.
- [ ] Every Server Action and route handler validates input **and** checks authorisation.
- [ ] Loading, empty, error and not-found states exist.
- [ ] After a mutation, the affected data is refreshed.
- [ ] Keyboard and screen reader basics work; metadata is set.
- [ ] Type check, lint, tests and `next build` pass.
