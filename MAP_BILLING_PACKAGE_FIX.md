# Daksora map, billing and package payment update — 7 October 2026

Apply this update to the final Daksora payment project supplied previously.
The small Daksora_Web_Fixes.zip contains only changed/new source files and this
note. It does not contain db.sqlite3, .env, media uploads or Flutter changes.
Keep a backup of your project, then copy the contents of the patch's Daksora
folder into your existing Daksora folder (the one containing manage.py). Merge
folders and replace the matching files. Keep your existing database and .env.

## Restart in VS Code / PowerShell

Stop the running Django server with Ctrl+C, then run these commands from the
folder containing manage.py:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python manage.py check
python manage.py runserver
```

No new dependencies or migrations are required for this patch. If you have not
installed the previous payment release, follow RUN_DAKSORA_POWERSHELL.txt first.
For hosting with collected static files, also run `python manage.py collectstatic
--noinput` and restart your deployed Django service.

Open http://127.0.0.1:8000/ and use Ctrl+Shift+R once to load the new JavaScript.
Close the old 403/billing tab. Reopen the booking from your dashboard so the page
has fresh response headers and a valid CSRF token. Use one hostname consistently;
localhost and 127.0.0.1 have separate browser cookies.

## What was fixed

- The public map used `Referrer-Policy: same-origin`, which removed the Referer
  header required for OpenStreetMap tile requests. It now uses
  `strict-origin-when-cross-origin`, exposing only the site origin externally.
- The tile loader checks the HTTP status before displaying an image, including
  a valid image returned with a 403 status. Blocked/offline tiles show a clean
  location-link fallback. Requests retain normal browser caching, have no
  automatic retries, and are cancelled when no longer needed. No tile proxy or
  alternate hostname is used.
- Private payment pages used `no-referrer`. Chromium on local HTTP submitted
  their forms with `Origin: null`, causing Django's CSRF 403. They now use
  `same-origin`: internal forms keep Origin/Referer, while external resources
  receive no checkout URL. Cache-Control remains no-store.
- CSRF protection remains active. `null` and unrelated origins are rejected,
  and valid forms still require their CSRF cookie/token.
- Package pages explain both payment plans, awaiting approval and the next
  step. Approved packages show Review booking & pay in My package requests and
  on the request detail page. Paid bookings show their receipt instead.
- A dedicated Manage package requests page is available inside the web app,
  with direct dashboard/menu/sidebar links. Admins can assign a missing manager
  and accept the quote from the same page. Assigned managers can accept their
  own packages. Admin enquiry links remain available too.

## Accept package requests directly in the web app

Open http://127.0.0.1:8000/manager/package-requests/ after signing in as a Daksora
admin or an assigned package manager. The same page is linked as **Manage package
requests** in the dashboard, account menu and sidebar.

1. Customer selects dates and guide preferences, then saves a package request.
2. Admin/package manager opens **Manage package requests** → **Awaiting acceptance**.
3. Click **Review & accept request**. Review the customer, dates, itinerary and
   guide requirements. Enter the confirmed price, any discount, payment deadline
   and final pickup/service terms.
4. If the package has no manager yet, the admin chooses its actual provider account
   in **Assign package manager** on this same page. The account must already be
   registered and active. This assigns the account to the package; no separate
   Django administration visit is needed to accept the request.
5. Click **Accept request & enable payment**. The request moves to **Accepted**;
   the customer receives an in-app notification. Acceptance does not charge money
   or mark the booking paid.
6. Customer opens **My package requests** → **Review booking & pay** → summary →
   billing → **Pay 10% Advance** or **Pay Full Amount** → Razorpay Checkout.
7. Only successful server-verified payment confirms the booking.

Admins can see all requests. Package managers see requests only for packages
assigned to their account. Ordinary customers cannot access the manager page.
The supplied seven sample packages start with no assigned managers; the admin
can make that assignment while accepting the first request for each package.

If guiding is requested, select an active, real guide assigned to that package
and state. Seeded demo guides cannot be approved as a confirmed service. Populate
real guide details in the existing guide catalog first, or use a self-guided
request where no guide is needed.

Example: for an approved INR 7,000 package, the client pays INR 700 online plus
INR 6,300 directly to the provider, OR pays INR 7,000 online with nothing due to
the provider from the client. Daksora keeps INR 700 in either case.

Razorpay Test Mode keys must be set in your existing .env:

```dotenv
RAZORPAY_KEY_ID=your_test_key_id
RAZORPAY_KEY_SECRET=your_test_key_secret
```

Keep the secret on the server. Restart Django after changing .env. The payment
choices stay disabled when Razorpay keys are missing. The same fixed 10% rule
continues to apply to stays and packages: advance leaves 90% Due to Provider;
full payment leaves customer balance zero and a 90% provider settlement.

## Validation

- 71 Django tests pass, including the original payment/cancellation tests plus
  map-header, billing-origin, package checkout, manager acceptance, role access,
  inactive manager rejection, duplicate acceptance and atomic assignment tests.
- Django check passes; no model changes or missing migrations.
- Chromium reproduced the original missing map Referer and Origin:null billing
  POST/403, then verified the corrected origin and successful billing POST/302.
- Real same-site form submissions were exercised against an isolated Django QA
  database. External checkout resources received no Referer containing the URL.
- Tile responses were intercepted locally: normal images, 403 responses with
  valid image bodies, and offline failures. No real OSM tile requests were made;
  live tile service availability must be checked from your own browser.
- Package UI and request manager/acceptance pages were checked at desktop/light
  and phone/dark sizes, with no horizontal overflow. Actual browser form POSTs
  cover admin assignment/acceptance and manager acceptance, followed by client
  billing and both payment choices. No real payment, refund or payout was made.
- Existing Flutter source is unchanged; its build limitations remain documented
  in TESTING.md and daksora_app/VALIDATION.txt.

Reference documentation:
https://operations.osmfoundation.org/policies/tiles/
https://docs.djangoproject.com/en/5.2/ref/csrf/
