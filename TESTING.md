# Full-project packaging verification — 10 November 2026

- Combined all six corrected source archives into one `Daksora/` project.
- Verified all 344 entries in the original `SOURCE_MANIFEST.sha256` before editing documentation.
- Parsed all 74 Python files successfully; application source is unchanged from the corrected package.
- Updated the single-download setup instructions and regenerated the complete checksum manifest.
- Verified final ZIP CRC integrity and every archived file against the final source tree.
- Django runtime tests, browser checks, Flutter builds and external integrations were not rerun for this packaging-only delivery.

# Earlier source-review verification — 10 November 2026

**The earlier review recorded 92 passing Django tests.** See `REVIEW_2026-11-10.md` for those checks, exact limits and migration verification. Browser startup failed on a runtime socket restriction. Flutter builds and live integrations remain unverified.

The following is historical release documentation, not additional checks performed in this review.

---

# Browser and package checkout fixes — 7 October 2026

- 71 Django tests pass. Added regressions cover public map referrers, billing
  CSRF checks for resort/package and signed checkout, approved package links,
  manager acceptance, role isolation, idempotency and atomic provider assignment.
- Chromium reproduced the old billing Origin:null / 403 and verified the new
  same-origin POST / 302. External resources receive no private checkout Referer.
- Map requests carry only the site origin. Local mocked tile responses cover
  successful loading, 403 error images and offline failures. No OSM tile request
  was sent during automated checks.
- Package pages and the request manager/acceptance pages render without horizontal
  overflow at desktop/light and phone/dark sizes. Chromium exercised both admin
  assignment/acceptance and manager acceptance, then client billing and both
  payment options. No real gateway payment or settlement was made.
- Django check passes; no missing migrations. See MAP_BILLING_PACKAGE_FIX.md.

The previous release verification below remains applicable to unchanged features.

---

# Latest payment release validation — 5 October 2026

- 63 Django tests pass: the original 37 regressions plus 26 financial tests.
- Django system checks pass; no missing migrations. Migration 0025 was applied to
  the delivery database, and original fields were compared before/after in eight
  user/profile/booking/property/room/package/guide/enquiry tables. They match.
- 64 templates compile. Literal template URL names resolve; 199 named routes were
  indexed. WSGI and ASGI entry points import successfully.
- Actual Razorpay SDK HMAC signature validation was exercised with test-only keys.
  Gateway network responses were mocked, using the installed SDK resource specs.
- Tests cover INR 7,000 advance/full splits for stays and packages, paise rounding,
  ignored client amounts, billing locks, owner/role access, CSRF, signed mobile
  links, failed attempts, repeated verification/webhooks, interrupted checkout
  reconciliation, package quote/guide approval, captured inventory conflicts,
  settlement recording, refund reconciliation and the existing 24-hour policy.
- 40 payment-page renders cover ten screens in light/dark themes at desktop and
  phone sizes. No page overflow; visible form field text contrast exceeds 4.5:1.
  They use Django-rendered snapshots with JavaScript and external networking off.
- Payment JavaScript passes syntax checking. A local isolated execution harness
  verifies duplicate form submission/Checkout-open prevention, close/retry handling
  and single callback submission. This is not a real Razorpay browser checkout.
- Three fictional sample receipts (stay advance/full and package full) were
  generated, text-checked and visually reviewed. Each fits one page with embedded
  fonts. No real payment/customer data appears in the preview files.
- 13 Dart files pass offline syntax parsing; 25 local imports/exports resolve.
  Three Android manifests and four iOS plists parse. Flutter type analysis,
  dependency resolution, widget tests and platform builds remain unverified.

No real Razorpay transaction, bank settlement, email or SMS was sent during these
checks. Real Razorpay Test Mode checkout still requires the user's own credentials.
Automatic approval review previously blocked Flutter SDK setup after a cloud
metadata request; that blocked route was not retried or bypassed. The package is
source code, not a compiled APK/IPA or hosted deployment. Windows commands were
source-reviewed in Linux, not executed on a Windows computer.

Run the commands in RUN_DAKSORA_POWERSHELL.txt, including local Razorpay test and
Flutter validation, before going live. SQLite is kept for the existing local
project; a production database with row locking and normal hosting/release setup
are required for production payment traffic.

The historical verification records below refer to previous releases.

---

# Latest verification — 4 October 2026

- All 37 Django tests pass, including 13 account tests added for this update.
- Django system checks pass and no migrations are missing.
- Existing fields in the prior database's user, profile, booking, stay, room,
  package, guide and enquiry tables were preserved.
- Web interaction checks passed for saved themes (including system mode), toolbar
  switching, profile updates, preference saving and notification actions.
- 74 desktop/mobile website PNGs use fictional data in an isolated database.
- The final form-contrast fix passed 28 read-only rendered-page checks: no page
  overflow and all visible text inputs/selects/textareas above 4.5:1 contrast.
- The final snapshots disabled application scripts and browser networking; full
  form interactions were validated on the running application before that CSS fix.
- Flutter Dart syntax and import paths were checked. Native type analysis,
  dependency resolution, widget execution and platform builds remain unverified.

See `PREMIUM_UPDATE.md` and `daksora_app/VALIDATION.txt` for scope and limitations.
The historical records below describe earlier releases, not the current counts.

---

# Validation record — 30 September 2026

## Flutter folder/platform repair — 30 September 2026

The current app repair aligns the native development identifier with
`com.example.daksora`, renames the Android Kotlin package directory and all
platform product names, restores the Kotlin plugin for AGP 9 legacy compatibility,
and declares Flutter 3.44 as the minimum. Mac networking/keychain entitlements
and Windows CMD launch instructions were added. The separate `resorts` Django
app, the `Daksora_resort` configuration and the database are unchanged.

The prior statements below about retaining native application identifiers refer
to the earlier folder-only update. This newer repair replaces those identifiers.
Available verification is recorded in `daksora_app/VALIDATION.txt`; Flutter
compilation and native runtime validation remain blocked as described below.

## Folder rename repair — 30 September 2026

- Reproduced the missing-module error after renaming the original Django
  configuration directory without updating its imports.
- Applied the requested exact Django module name **`Daksora_resort`**, including
  the capital D, to the directory, settings, URL configuration, WSGI/ASGI entry
  points and PowerShell startup script. No references to the old Django module
  name remain in the delivered source.
- The Flutter folder and Dart package name are **`daksora_app`**. Package imports,
  ignore paths and local run instructions match. Native application identifiers
  remain unchanged.
- `manage.py check`: no issues.
- `manage.py makemigrations --check --dry-run`: no changes detected.
- `manage.py migrate --noinput`: successful against a copy of the included database.
- All 24 backend regression tests pass again after the exact final rename.
- WSGI and ASGI entry points import successfully under the new module name.
- Home, login, registration, admin login, packages, guides and both public
  package/guide APIs return HTTP 200 using Django's test client.
- The database and every existing migration file are byte-for-byte unchanged.
- All 11 Dart files, including the widget test, pass offline tree-sitter syntax
  parsing; renamed package imports and six declared asset/font paths resolve.
- Android manifests and iOS plist files parse successfully. This does not establish
  a native build; the earlier Flutter SDK safety block remains in effect.
- PowerShell startup changes were source-reviewed. Windows execution was not
  available in this Linux environment.

## Previous feature validation — 29 September 2026

## Completed

- Python 3.12.14; Django 5.2.17; Django REST Framework 3.16.1.
- `manage.py check`: no issues.
- `manage.py makemigrations --check --dry-run`: no missing migrations.
- All Django templates compile.
- 24 Django regression tests pass using an isolated test database.
- All seven regional home, stay, place and map routes render successfully.
- Browser checks at 1440 × 1000 and 390 × 844 passed without horizontal overflow.
- Clicking Goa in the state picker changes the homepage and subsequent stay results.
- Leaflet initializes, creates the Goa attraction marker and provides its detail link.
- Tested browser pages report no JavaScript errors.
- Local-language font display and desktop/mobile layouts were visually reviewed.
- All 10 Dart source files passed tree-sitter syntax parsing. This is not Flutter type analysis or compilation.
- 142 actual web PNGs were captured using fictional test data. The new package, guide and admin screens were visually reviewed.
- The browser verified traveller-count changes, selected guide days/language, and self-guided setup.
- Two legacy screenshot issues were fixed: the finance chart dependency is local, and long manager names wrap on mobile.
- Wide package/day admin tables scroll within their panels.
- Original data comparison: all original fields for 5 users, 3 bookings, 8 stays
  and 21 room types match the uploaded database.

The regression suite checks state selection/filtering, blocked external login
redirects, invalid input handling, API schema compatibility, password/email
validation, authorization and CSRF, cross-property room selection, overlapping
date capacity, sample-listing booking denial, forged payment flags, stored-order
matching, discounted advance calculations, repeat payment verification,
uncaptured/wrong-amount payment rejection and paid cancellation requests.

Package tests also cover seven complete eight-stop routes, independent arithmetic expectations,
room/vehicle rounding, partial/no guide pricing, invalid and cross-state guides, unsupported
languages, date validation, owner-only request access, immutable estimates, ignored client
price/status flags, private guide contacts and repeatable seeding.

Payment-provider responses were mocked. No money was charged, refunded or moved.

## Not completed in this environment

Full Flutter dependency resolution, static type analysis, widget execution and
APK/IPA/web compilation were not completed. Automatic approval review stopped
the SDK setup after it attempted to contact a link-local cloud metadata service,
which could expose credentials or environment metadata. The blocked setup was
not retried. For the package update, a separate tree-sitter parser checked Dart syntax without
executing Flutter or retrying its SDK setup.

Therefore the Flutter code is **not certified as a successful build**. Run the
included `flutter pub get`, `flutter analyze`, `flutter test` and build commands
on your own Flutter installation before release. No installable mobile binary is
included. PowerShell commands were inspected but could not be executed on Windows
in this Linux environment.

Real Razorpay transactions, email/SMS delivery, native-device navigation, iOS
Keychain provisioning, release signing and public hosting were not tested.
Third-party map tiles and original external property photos require connectivity;
the website provides map links and a visible missing-photo fallback when needed.

## Re-run locally

```powershell
.\.venv\Scripts\python.exe manage.py test resorts
.\.venv\Scripts\python.exe manage.py check
cd daksora_app
flutter pub get
flutter analyze
flutter test
```
