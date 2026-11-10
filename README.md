# Full updated project — 10 November 2026

Start with **START_HERE.md**. This single ZIP combines the complete corrected Django website, assets and Flutter source. It contains source only: no database, credentials, local environment or uploaded media. **REVIEW_2026-11-10.md** records the repairs and earlier runtime validation. **TESTING.md** distinguishes those checks from the current packaging verification. Copyright © 2026 Muhammed Faris C K.

The feature notes below describe the existing product; the instructions above supersede historical packaging and validation claims.

# Latest Daksora payment upgrade — 5 October 2026

## Manage package requests inside the web app

Admins and assigned package managers can open `/manager/package-requests/` or
**Manage package requests** in the dashboard, account menu or sidebar. Review
and accept a request to enable the client's 10% advance/full payment checkout.
An admin can assign a missing manager while accepting the request. See
`MAP_BILLING_PACKAGE_FIX.md` for the update and exact steps.


Start with **RUN_DAKSORA_POWERSHELL.txt** for exact Windows setup and Razorpay test
instructions. **PAYMENT_UPDATE.md** describes the new resort/package payment
flow, provider quote approval, receipt/history screens and settlement handling.
Both advance and platform share are fixed at **10%**. The premium account UI,
dark/light themes and existing features are preserved.

The following catalog and development notes remain useful; the payment update
above is the current financial specification.

# Daksora

Stay. Explore. South India.

An update of your Feel Kerala Django website and Flutter app. Coverage: Kerala,
Tamil Nadu, Karnataka, Andhra Pradesh, Telangana, Goa and Puducherry (a union territory).

## Premium account update

This version adds the personal dashboard, editable profile, notification inbox,
booking/privacy preferences and saved Light/Dark/System appearance on the website
and Flutter source. It also restyles Django administration.

Read `PREMIUM_UPDATE.md` before replacing an older installation. Preserve your
current database, `.env` and media, then apply the included migrations. Windows
CMD instructions are in `RUN_PREMIUM_IN_CMD.txt`.

Flutter compilation remains unverified; see `daksora_app/VALIDATION.txt`.

## Start in VS Code / PowerShell

Extract the ZIP and open the **Daksora** folder in VS Code. Open a PowerShell terminal.
Install Python 3.12+ first if necessary, then run:

```powershell
powershell -ExecutionPolicy Bypass -File .\Start-Daksora.ps1 -Setup -CreateSuperuser
```

This applies the execution-policy exception only to that process. It creates a local
Python environment, installs requirements, backs up an existing local database, applies
migrations, loads the regional catalog and asks you to create your own administrator.
There is no new hardcoded administrator password.

Open **http://127.0.0.1:8000/**. Administration is at **http://127.0.0.1:8000/admin/**.

Subsequent starts:

```powershell
powershell -ExecutionPolicy Bypass -File .\Start-Daksora.ps1
```

See `RUN_IN_VSCODE.txt` for every manual command and Flutter device options.
For the Flutter app on Windows CMD, keep Django running and use
`Start-Daksora-App.cmd`. See `daksora_app/RUN_IN_CMD.txt` for device setup.
The Android configuration requires Flutter 3.44 or newer; its minimum is declared
in `daksora_app/pubspec.yaml`.

## What is included

- Seven state-based travel packages, each with eight stops and a day-by-day route.
- Package guide setup: assigned guide options, language, chosen guiding days and shared cost calculation.
- Private quote requests with immutable estimates and operator responses.
- New Daksora logo and responsive web design.
- Destination selection after login and registration, plus an always-visible switcher.
- Saved account destination and matching API preference.
- Regional colours, photographs, local names, cultural descriptions and design motifs.
- Resorts, hotels, homestays and apartments/flats; search, type and price filtering.
- Tourist-place descriptions, photos/galleries, entry-price metadata, official links,
  map pins and directions. Ticket information is separate from accommodation payment.
- Leaflet website maps and Flutter maps with OpenStreetMap attribution.
- Content administration for regions, destinations, properties, room types,
  attractions, gallery photos, coordinates and ticket sources.
- Updated Flutter login, state picker, discovery, stays, details, map, booking requests,
  booking history, account/logout and light/dark appearance.
- Server-priced bookings, capacity/date checks, short-lived signed mobile checkout,
  and server verification of captured Razorpay payments.

## Your existing data

This delivery contains no database or personal records. For an existing installation,
keep your current database, `.env` and media, back them up, copy the updated code,
and run `migrate`. For a fresh installation, the setup commands create a database.
Use `seed_daksora --demo` only when you want explicitly marked sample stays.

The Django project folder is **`Daksora_resort`**, and the Flutter folder and Dart
package are **`daksora_app`**. Python settings, URL configuration, WSGI/ASGI entry
points, Dart package imports and startup instructions use these names consistently.
The separate **`resorts`** Django app keeps its original name so existing database
tables, migration history and model references remain compatible. Do not rename it
or replace `resorts` inside migrations. The Flutter platform identifiers now use
`com.example.daksora` as a development placeholder; publishing still requires your
own release identity and signing configuration.

See **`FOLDER_RENAME_FIX.txt`** for the error explanation and safe update steps.

For a clean database, run the setup commands. Back up an existing installation first. Use `python manage.py seed_daksora --demo` only if you want
the sample properties. The ordinary seed command is repeatable and preserves edits.

## Add real stays and attractions

1. Sign in to `/admin/` with your superuser.
2. In **Districts**, choose a state. This legacy model now serves as a destination
   grouping and retains the original Kerala place names.
3. In **Resorts**, add the property, choose its stay type and destination, upload or
   link its content, enter coordinates and add room types. Leave `is_demo` unchecked
   only for a genuine property whose information you manage.
4. In **Tourist places**, enter the description, coordinates, photo and official URL.
   A numeric ticket price requires a source URL and checked date. Leave the price
   empty when it has not been verified. Add extra photographs through the inline gallery.
5. Use state administration to edit colours, culture, local names and hero imagery.

The starter catalog has **7 attractions**, one per region. This is an expandable
catalog, not a complete South India attractions database. Only Salar Jung Museum's
Indian adult entry fee was source-checked; the other entries link to official visitor
information and explicitly leave the fee unverified. Recheck all prices before travel.
Pins identify places approximately, not guaranteed entrances or accessible routes.

## Payment and messaging setup

Copy `.env.example` to `.env` if setup has not already done so. Enter newly issued
Razorpay keys when you are ready to test. No email or Razorpay credentials are included in this source package.

With blank keys, requests stay **pending and unpaid**. Neither an app button nor a
client-provided `payment_status` can confirm a booking. Online confirmation requires
a valid signature tied to the stored order and a server-fetched payment with the
expected captured amount and INR currency. Advance payments use the discounted
final amount. Repeated verification does not reduce physical room counts.

Pending requests hold availability for 15 minutes. The mobile checkout link also
expires after 15 minutes. A successful payment can be verified again by the signed-in
owner if the mobile link expires. Refresh Bookings after returning from checkout.

Email defaults to the console backend, which prints messages in your terminal.
Actual email and SMS need your configured providers. Existing account settings are
retained; prior two-step-login and inactivity preferences were not a complete
authentication implementation and should not be represented as enabled security controls.

## Verification and production limits

See `TESTING.md` for the exact checks performed and blocked checks.

This is a development source package, not a hosted deployment or an APK/IPA.
Before accepting real bookings, verify imported listings/rates and inventory, test
Razorpay in test mode, configure the included payment webhook/reconciliation flow, HTTPS, hosting, backups, payment keys and release signing.
Use a production database with row locking for multi-worker booking traffic; SQLite
is retained here to preserve your local project. Existing historical payment records
were preserved, not retroactively verified. Check original physical room counts,
since the old payment flow decremented them permanently.

## Assets and sources

- `photo_credits.json` contains the exact image sources, creators and licences.
- Local regional photos are from Wikimedia Commons; credits appear on attraction pages.
- `static/fonts/` contains local-language fonts and their SIL Open Font Licences.
- `static/vendor/leaflet/` contains Leaflet assets and its licence.
- Original property photos/URLs and original listing content remain user-supplied.
- `resorts/catalog.py` lists the official tourism and museum sources.
- Integration references: https://razorpay.com/docs/server-integration/python/test-app/
  and https://docs.fleaflet.dev/ and https://leafletjs.com/reference.html

The working name Daksora has not undergone a trademark or domain-availability check.

## Travel packages and guide setup

Run `python manage.py migrate` then `python manage.py seed_packages` after
`seed_daksora`. The PowerShell launcher does this automatically. The seed is
repeatable and preserves existing package edits.

Open `/packages/` and choose a state. Every starter route includes **8 stops**,
pickup and drop-off, day-by-day travel, overnight locations, source links and maps.
Choose 1–12 travellers. Rooms round up to one twin-sharing room per two people;
vehicles round up by configured passenger capacity. Choose a guide, language and
specific itinerary days, then update the estimate. Guide rates are **per group
per selected day**, not per person. Self-guided trips have zero guide cost.

The default examples are **illustrative planning budgets, not live offers**.
The total includes transport/driver/fuel, rooms, meal allowances, entry/activity
allowances, tolls/parking/permits, chosen guide days, service fees and a configurable
tax/contingency planning allowance. That allowance is not a statutory tax rate.
Flights, trains, travel outside the stated pickup/drop-off cities and personal or
optional expenses are excluded. Child pricing, accessibility, seasonal rates,
actual tickets and guide availability require an operator quote.

Guide setup in administration:

1. In **Tour guides**, create a real guide with state, name, description, languages,
   daily group rate, group capacity and an optional internal phone number. Sample
   guide services are explicitly unassigned; do not present them as real people.
2. In **Travel packages**, assign guides from the same state, enter pickup/drop-off
   and rates, and add the itinerary days. Only active guides belonging to that
   state are accepted by the calculator.
3. Open each **Package day** to add or edit its ordered destination stops and
   official source links. Keep starter routes at seven or eight distinct stops.
4. In **Package enquiries**, review requested dates, selected guide days/language,
   notes and the saved estimate. Set the review status and write the operator
   response, including final guide identity, meeting time and actual rates.

Initial requests do not take payment or guarantee reservations. A provider-approved
quote now enables 10% advance or full-payment checkout (see PAYMENT_UPDATE.md). Only the signed-in owner
can read their request. Both clients use the same server calculation; client
prices and confirmation status are ignored. Internal guide phone numbers are
not exposed by public APIs. Changes to package rates do not rewrite saved quotes.

Flutter includes Packages in the main navigation, guide options, itinerary and
cost/guide tabs, quote requests and request history. The map is available from
Discover. The Flutter SDK is not installed in the current review environment, so a Flutter
build was not performed. Run `flutter pub get`, `flutter analyze` and a local build
on your machine before release. App PNG previews, when supplied, are labelled
source-based previews rather than running-build screenshots.
