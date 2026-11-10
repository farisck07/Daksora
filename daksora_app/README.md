# Daksora payment update — 5 October 2026

The app now reads the shared stay/package payment ledger, shows **Due at Resort**
or **Due to Provider**, refreshes signed checkout/receipt links before opening the
browser, and provides a paginated Payments & receipts screen. Both 10% advance and
full-payment selection happen in the secure Django/Razorpay checkout. Provider
approval enables package checkout from the existing request details.

Use the updated Django backend and its included migration. No API secrets are
embedded in the app. See VALIDATION.txt for build limitations.

# Account upgrade — version 2.1.0+4

The app source now includes the premium account dashboard, profile editor,
notification inbox, booking/privacy preferences, and persisted Light/Dark/System
appearance. Deploy the matching Django backend and run its migrations first.
See `VALIDATION.txt` for the build limitation and `RUN_IN_CMD.txt` for commands.

# Daksora Flutter app

The folder and Dart package are **`daksora_app`**. Keep this folder name when
following the supplied commands. Open this directory, containing `pubspec.yaml`,
in VS Code to work on the Flutter client.

## Run in Windows CMD

Install Flutter stable **3.44 or newer**, start the Django backend in another
terminal, and run this from the app folder:

```bat
Start-Daksora-App.cmd
```

It resolves dependencies and launches Chrome on port 5000, using the Django API
at `http://127.0.0.1:8000`. See **`RUN_IN_CMD.txt`** for complete commands, Android
emulator/phone addresses, dependency checks and release setup. An app-only ZIP
still needs the Django server from the full project.

## Repairs in this version

- Dart package imports, Android package/namespace and Kotlin source directories,
  iOS/macOS bundle identifiers, desktop binaries and product names are consistent.
- Android applies the Kotlin Gradle plugin while built-in Kotlin remains disabled.
  This matches the existing AGP 9 configuration's compatibility mode; Flutter 3.44
  or newer is required and is enforced by `pubspec.yaml`.
- Removed an obsolete lockfile and plugin metadata from inside `lib`, plus stale
  machine-specific generated iOS configuration. `flutter pub get` and a local
  platform build regenerate files for your SDK. Keep the newly generated root
  `pubspec.lock` after successful dependency resolution.
- macOS debug/profile and release configurations allow outbound API requests and
  have the keychain capability specified by the storage plugin documentation.
- Added a CMD launcher that detects missing Flutter, stops on dependency errors,
  and accepts device IDs and API addresses.

The development native identifier is **`com.example.daksora`**; this is not a store
registration. Changing from an older test identifier installs a separate app and
requires signing in again. Server accounts and bookings stay in Django. Choose
unique release IDs and configure signing before publishing.

## App features and source

The main navigation contains Discover, Stays, Packages, Bookings and Account.
The map opens from Discover. Packages include guide options, language and guiding
days, a server-calculated estimate, quote requests and request history.

- `lib/screens/daksora_screens.dart`: authentication, region selection, discovery,
  stays, map, bookings and account.
- `lib/screens/package_screens.dart`: packages, guide setup, calculator and requests.
- `lib/services/api_service.dart`: shared Django API and authenticated requests.

## Validation limits

Offline checks cover Dart syntax, import/asset paths and platform configuration.
Flutter dependency resolution, type analysis, widget execution and native builds
remain unverified. Flutter/Dart SDKs were not installed in the current review environment.
Run `flutter pub get`, `flutter analyze`, `flutter test` and your platform build
on your own installation. No APK/IPA is included. App PNGs from earlier deliveries
are labelled source-based previews, not emulator or native-build screenshots.
Windows CMD scripts were source-reviewed; this environment cannot execute CMD.

## Configuration references

- [Flutter AGP/Kotlin compatibility](https://docs.flutter.dev/release/breaking-changes/migrate-to-built-in-kotlin/for-app-developers)
- [Flutter macOS entitlements](https://docs.flutter.dev/platform-integration/macos/building)
- [Storage plugin 9.2.4 setup](https://pub.dev/packages/flutter_secure_storage/versions/9.2.4)
