# Next.js App Router

Verified against Next.js 16 documentation in December 2026.

## Contents
- Reading data
- Caching with Cache Components
- Caching without Cache Components
- Mutations
- Refreshing data
- Authentication and authorisation
- Route files
- Images, fonts, metadata
- Deployment
- Upgrading to 16

## Reading data

Fetch in the Server Component that needs the data. Don't call your own route handler from the server; call the function directly.

```tsx
import { Suspense } from "react";
import { notFound } from "next/navigation";

export default function ProjectPage({ params }: { params: Promise<{ id: string }> }) {
  return (
    <Suspense fallback={<ProjectSkeleton />}>
      <Project params={params} />
    </Suspense>
  );
}

async function Project({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const [project, members] = await Promise.all([getProject(id), getMembers(id)]);
  if (!project) notFound();
  return <ProjectView project={project} members={members} />;
}
```

`params` is awaited inside the boundary, so the page shell can be sent at once. Use `cache()` from React to share one request-scoped load between components and `generateMetadata`.

## Caching with Cache Components

With `cacheComponents: true`, everything is dynamic unless marked, and Next.js reports code that would block rendering.

```ts
import { cacheLife, cacheTag } from "next/cache";

export async function getCatalogue(locale: string) {
  "use cache";
  cacheLife("hours");
  cacheTag("catalogue");
  return db.product.findMany({ where: { locale } });
}
```

- Arguments and captured values form the cache key.
- **Don't read `cookies()` or `headers()` inside `"use cache"`.** Read them outside and pass the value in.
- Never cache per-user data in a shared cache without the user in the key. Usually, don't cache it.
- Wrap request-time parts in `<Suspense>`, so the static shell is immediate.
- Segment exports `dynamic`, `revalidate` and `fetchCache` cause errors with this flag on.
- During an incremental migration, `export const instant = false` marks a segment as allowed to block. The official codemod is `cache-components-instant-false`.

## Caching without Cache Components

In 15 and 16, `fetch` is uncached unless you pass `{ cache: "force-cache" }` or `{ next: { revalidate, tags } }`. In 14 it is cached unless you pass `no-store`. State your intent explicitly so that an upgrade can't change it.

## Mutations

A Server Action is a **public HTTP endpoint**. Anyone can call it with any arguments, whatever the page displays.

```ts
"use server";

import { updateTag } from "next/cache";
import { redirect } from "next/navigation";
import { z } from "zod";
import { requireUser } from "@/lib/auth";
import { insertProject } from "@/lib/projects";

const schema = z.object({ name: z.string().trim().min(1, "Enter a name").max(80) });

export type CreateProjectState =
  | { status: "idle" }
  | { status: "invalid"; fieldErrors: { name?: string }; values: { name: string } };

export async function createProject(
  _previous: CreateProjectState,
  formData: FormData,
): Promise<CreateProjectState> {
  const user = await requireUser();
  const parsed = schema.safeParse({ name: formData.get("name") });
  if (!parsed.success) {
    const { name } = z.flattenError(parsed.error).fieldErrors;
    return {
      status: "invalid",
      fieldErrors: { name: name?.[0] },
      values: { name: String(formData.get("name") ?? "") },
    };
  }
  const project = await insertProject({ ...parsed.data, ownerId: user.id });
  updateTag("projects");
  redirect(`/projects/${project.id}`);
}
```

`redirect` works by throwing, so don't call it inside a `try` that catches everything. Take identity from the session, never from form fields. Use route handlers for webhooks, public APIs and non-React clients, and verify webhook signatures.

## Refreshing data

| Call | Effect |
|---|---|
| `updateTag(tag)` | Server Actions only; the user sees their own write immediately |
| `revalidateTag(tag, "max")` | Serves stale content while refreshing. The second argument is required in current 16.x |
| `revalidatePath(path)` | By path, when tags don't fit |
| `refresh()` | Server Actions only; refreshes uncached data on the page |

## Authentication and authorisation

- Check permission **next to the data**, in a server-only data access module used by every page, action and handler.
- `proxy.ts` (formerly `middleware.ts`) is suitable for optimistic redirects, not as the only check. It has been bypassed before, and doesn't see object ownership.
- A layout check isn't enough either, since layouts don't re-render on every navigation.
- Return only the fields the client needs. Props passed to Client Components are visible to the user.

```ts
import "server-only";

export async function getProject(id: string) {
  const user = await requireUser();
  return db.project.findFirst({
    where: { id, members: { some: { userId: user.id } } },
    select: { id: true, name: true, updatedAt: true },
  });
}
```

## Route files

`loading.tsx` for a route-level fallback; `error.tsx`, which must be a Client Component; `not-found.tsx`; `global-error.tsx` for root layout failures. Parallel route slots require a `default.tsx` in 16.

## Images, fonts, metadata

- `next/image` with accurate `sizes`. Give remote hosts explicitly in `images.remotePatterns`, never a wildcard host.
- `next/font` self-hosts fonts and prevents layout shift.
- Use the metadata API, including a canonical URL and Open Graph image.

## Deployment

- Only `NEXT_PUBLIC_` variables reach the browser, and they are fixed at **build** time.
- Validate environment variables with a schema at startup.
- When self-hosting several instances, configure a shared cache handler and the same Server Action encryption key on each, or users see inconsistent data and failed actions.

## Upgrading to 16

Run `npx @next/codemod@canary upgrade latest`, then check: Node 20.9 or later; async request APIs; `proxy.ts`; custom webpack configuration against Turbopack; ESLint run directly; `default.tsx` in parallel routes; changed `next/image` defaults. Upgrade first and adopt Cache Components as a separate change. Stay on the latest patch, since security fixes are frequent.
