# Frontend architecture

## Existing website

The current frontend is the approved Hustler Loans experience. Its entry point is `index.html` and `src/main.jsx`. `src/App.jsx` chooses the landing page or application using the URL hash and controls the loading transition. The website currently runs with React and Vite from the repository root.

`src/components/landing/LandingPage.jsx` composes the public sections. The home section contains the hero, dashboard preview and moving analytics strip. Loan options follow the hero, then quick actions, calculator, application information, impact, compliance, investors, FAQs and contact. The footer and navigation share the H emblem asset in `public/assets/`.

Much of the existing content lives in `src/markup/` as HTML strings rendered by `HtmlMarkup.jsx`. Some interactions run through `src/legacy/landingInteractions.js`. The application page has its own React state and uses the wizard markup from `src/markup/application.js`. Styles live in `src/styles/`, including the mobile overrides in `responsive.css`.

## Preserve the experience

Keep the H emblem, favicon, loading motion, colors, typography, page order, loan cards, calculator layout, mobile menu and six-step application. Keep the existing responsive behavior while improving individual components. The `frontend/` directory reserves a future Next.js and TypeScript migration. Its page files are placeholders and cannot run as a separate application yet. Do not replace the working root site with those placeholders.

## Data integration

| Feature | Planned source | Display behavior |
| --- | --- | --- |
| Loan cards | Product and pricing API | Show amount, fee, rate and permitted term |
| Calculator | Quote API | Show interest, instalment, fee and total for the selected terms |
| Application wizard | Application API | Preserve entries on failure and navigate to the saved application after submission |
| Account status | Application history API | Show confirmed state, next action and processing deadline |
| Borrower portal | Account, loan and repayment APIs | Show saved records and clear empty states |
| Public dashboard preview | Local simulation | Keep the demo label and daily name rotation |

The existing wizard currently prepares a preview in browser memory. It does not save an application or request payment. When the API is connected, replace the browser calculations with the returned quote and show submission success only after the application has been saved.

The calculator currently accepts intermediate amounts. Show an unavailable quote when the requested amount lacks an approved price rule. Do not infer a fee from the next package. Debounce quote requests while a slider moves and discard responses for an older selection.

## Deferred work

Staff and administrator screens will be built later. Existing `frontend/app/admin/` and `backend/app/staff/` files reserve space only. They are outside the current delivery scope.

## User states

Each connected view should show loading, empty, pending, success and failure states where relevant. Keep the user's entered values when a request fails. A payment request stays pending until a final result is recorded. Public demo activity remains clearly labeled as simulated.
