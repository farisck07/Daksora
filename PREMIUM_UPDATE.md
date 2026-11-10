# Daksora premium account update — 4 October 2026

This release updates the Django website and Flutter source together. Keep the
Django configuration folder named `Daksora_resort` and the Flutter folder/package
named `daksora_app`. Keep the Django application named `resorts`.

## What changed

- A personal dashboard with actual booking, upcoming-stay, package-request and
  unread-notification counts; a next-trip card and profile-completion progress.
- A responsive account workspace with consistent emerald, ivory and gold styling.
- Profile editing for names, username, email, dial code, phone, city and travel bio.
  The website supports profile-photo upload/removal with image validation, size
  limits, resizing and metadata removal. The app shows the saved photo and links
  to website photo settings; native photo picking is not included.
- A private notification inbox with unread counts, filtering, pagination,
  mark-as-read, mark-unread and mark-all-as-read actions. Updates are generated
  from sign-ins, bookings, payment-status changes, cancellations and package
  operator replies. These are account-inbox notifications, not OS push messages.
- Working notification, booking-alert and privacy/display preferences. Disabled
  categories are hidden from the inbox and its unread count.
- Light, Dark and System appearance saved to the account; guest website appearance
  is saved in the browser. The app also saves appearance on the device and loads
  the account choice after sign-in. Open Appearance to change it.
- Redesigned booking history, account settings, appearance, email/phone code forms
  and password change. Password confirmation codes expire in 10 minutes and allow
  five attempts; raw passwords are no longer stored in the session.
- Django administration has matching styling, native light/dark controls and
  profile field groups. Existing permissions are preserved.
- The existing seven state packages, eight-stop itineraries, guide language/day
  selection and start-to-finish estimates remain available.

The user dashboard is `/dashboard/`. Content administration remains `/admin/`.
Admin appearance uses Django's own theme control. Account appearance controls the
traveller website and Flutter app.

## Update an existing installation

1. Back up your current project, database, `.env` and uploaded `media` folder.
2. Copy the updated source into your project. Keep YOUR current database, `.env`
   and uploaded media; do not replace them with the archive's bundled data.
3. Install requirements, run `python manage.py migrate`, then restart Django.
   This applies migrations `0023_premium_account` and
   `0024_travel_offer_notifications` without deleting existing records.
4. For a hosted Django site, deploy the source, apply the migrations against the
   hosted database, run `python manage.py collectstatic --noinput`, and restart
   the application using your hosting provider's controls.
5. Replace the Flutter source with this `daksora_app` folder and resolve its
   dependencies locally. The app now requires this version of the backend for
   its account dashboard, profile, preferences and notification endpoints.

See `RUN_PREMIUM_IN_CMD.txt` for Windows CMD commands. Use a hard refresh
(Ctrl+F5) if an already-open browser still displays the old CSS.

## Verification and limits

37 backend tests pass. Existing user, profile, booking, stay, room, package, guide
and enquiry fields were compared with the prior delivered database and preserved.
Django system checks and the missing-migration check pass.

Web form interaction checks covered appearance persistence, toolbar switching,
System appearance, profile saves, notification preferences and read/unread actions.
74 website PNGs show desktop/mobile pages in both themes with fictional preview
data. The final CSS correction was reviewed in 28 read-only server-rendered
snapshots: no horizontal overflow and every visible form input exceeded 4.5:1
text contrast. These final snapshots disable scripts and external resources;
the earlier interaction checks exercised the running Django site.

Flutter source and import checks pass, but Flutter dependency resolution, type
analysis, widget tests and Android/iOS builds have not run here. Automatic
approval review previously blocked SDK setup after a cloud-metadata request;
that setup was not retried or bypassed. No APK/IPA is included. Run the supplied
local validation commands before using the app as a release build.

Email/SMS services, real payment transactions, native devices and store release
signing require your own configured environment. The existing sample stays and
package rates remain clearly marked examples, not confirmed partner offers.
