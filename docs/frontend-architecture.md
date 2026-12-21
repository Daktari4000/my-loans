# Frontend architecture

## Existing website

The current frontend is the approved Hustler Loans experience. Its entry point is `index.html` and `frontend/src/main.jsx`. `frontend/src/App.jsx` chooses the landing page or application using the URL hash and controls the loading transition. The website currently runs with React and Vite from `frontend/`.

`frontend/src/components/landing/LandingPage.jsx` composes the public sections. The home section contains the hero, dashboard preview and moving analytics strip. Loan options follow the hero, then quick actions, calculator, application information, impact, compliance, investors, FAQs and contact. The footer and navigation share the H emblem asset in `frontend/public/assets/`.

Much of the existing content lives in `frontend/src/markup/` as HTML strings rendered by `HtmlMarkup.jsx`. Some interactions run through `frontend/src/legacy/landingInteractions.js`. The application page has its own React state and uses the wizard markup from `frontend/src/markup/application.js`. Styles live in `frontend/src/styles/`, including the mobile overrides in `responsive.css`.

## Preserve the experience

Keep the H emblem, favicon, loading motion, colors, typography, page order, loan cards, calculator layout, mobile menu and six-step application. Keep the existing responsive behavior while improving individual components. The previous Next.js tree is preserved in `archive/next-frontend/` and is inactive.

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

The calculator and application review accept whole-KSh amounts from KSh 1,000 to KSh 2,000,000. Exact package fees remain fixed; intermediate amounts use the next published package tier and amounts above KSh 100,000 use the highest published package rate. Debounce quote requests while a slider moves and discard responses for an older selection. A quote is not an approval.

## Deferred work

Staff and administrator screens will be built later. Existing `frontend/app/admin/` and `backend/app/staff/` files reserve space only. They are outside the current delivery scope.

## User states

Each connected view should show loading, empty, pending, success and failure states where relevant. Keep the user's entered values when a request fails. A payment request stays pending until a final result is recorded. Public demo activity remains clearly labeled as simulated.
