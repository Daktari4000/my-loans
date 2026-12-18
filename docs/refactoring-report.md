# Refactoring record

## Active structure

The root React/Vite application was moved into `frontend/` as a unit. Its component, markup, style and runtime files retain their relative paths. The production build passed after the move.

The previous `frontend/` Next.js tree was moved to `archive/next-frontend/` for preservation. It is inactive and should not be deployed. Local environment files moved with that tree remain excluded from Git.

The supplied ZIP was inspected by listing its contents. It was not merged into the working project. It contains a separate vanilla JavaScript frontend and backend implementation.

## Movement map

| Previous location | Current location |
| --- | --- |
| `src/**` | `frontend/src/**` |
| `public/**` | `frontend/public/**` |
| `index.html` | `frontend/index.html` |
| `package.json` | `frontend/package.json` |
| `package-lock.json` | `frontend/package-lock.json` |
| `vite.config.js` | `frontend/vite.config.js` |
| Previous `frontend/**` | `archive/next-frontend/**` |

## New work

The pricing service now implements decimal-based quotes using the eight supplied fixed fees and 1.6% monthly flat interest. Only the 12-month term is supported until other terms are approved. Unit tests cover the example, schedule totals and unsupported inputs.

New records include this report, the project tree, and the testing report. The README and deployment guide were updated.

## Deprecated resources

The archived Next.js tree is retained for reference because the active customer site uses React/Vite. It contains earlier account and admin page drafts. Those pages are not active routes. No original source files were deleted.

## Remaining work

The backend API, database migrations, persistent application workflow, frontend API integration and Daraja workflow remain incomplete. The existing frontend still uses markup modules and legacy runtime scripts. Further component extraction requires a separate pass with browser verification. The archive is preserved and can be removed only with explicit approval.
