# DAKSORA — full updated project, 10 November 2026

This is the Django travel/resort booking website and its Flutter client.
Everything is included in **DAKSORA_Full_Updated_Project_2026-11-10.zip**.
Extract this one archive and open its **Daksora** folder in VS Code.
The earlier six downloads are already combined; no additional project ZIPs are needed.

| Component | Contents |
| --- | --- |
| Backend | Django source, migrations, tests, launchers and documentation |
| Templates | Website and account templates |
| Web assets | Stylesheets, JavaScript and Leaflet |
| Images | Logos, regional photographs and photo credits |
| Fonts | Website and receipt fonts with their licences |
| Flutter | Mobile/web app source and platform projects |

To extract using Windows PowerShell, open the download folder and run:

```powershell
Expand-Archive -LiteralPath .\DAKSORA_Full_Updated_Project_2026-11-10.zip -DestinationPath .\DAKSORA_Full_Updated
Set-Location .\DAKSORA_Full_Updated\Daksora
```

## Start the website

Install Python 3.12 or newer. In the extracted `Daksora` folder, run:

```powershell
powershell -ExecutionPolicy Bypass -File .\Start-Daksora.ps1 -Setup -CreateSuperuser
```

Open http://127.0.0.1:8000/ and http://127.0.0.1:8000/admin/.
Create your own administrator when prompted. The launcher creates a local environment,
installs dependencies, applies migrations and seeds the regional/package catalog.
For sample stays, use `-DemoData`; sample stays cannot accept bookings.

Later starts only need:

```powershell
powershell -ExecutionPolicy Bypass -File .\Start-Daksora.ps1
```

## Update an existing installation

Back up your current database, `.env` and media before copying the source. Keep those
local files. This delivery deliberately contains no database, uploaded media, secrets,
virtual environment, generated Flutter metadata or old screenshots. Run `migrate`;
new migration `0026_contact_verification_recipient` adds recipient binding for contact
verification. Pending codes from an older version must be requested again.
Do not rename or delete the `resorts` app or its migrations.

`Daksora_resort` is the canonical Django configuration. The `daksora_resorts`
folder is now a compatibility alias using the same settings and entry points.

## Packaging verification

All 344 files listed in the earlier corrected source manifest were present and
matched their SHA-256 checksums before combining. All 74 Python source files parsed
successfully. Only setup/packaging documentation and the checksum manifest changed
for this combined delivery; application code, migrations, assets and Flutter source
retain the corrected version. The final ZIP passes CRC and per-file checksum checks.

## Checks recorded in the earlier source review

- All 92 Django tests pass, including 21 review regression tests.
- Both configuration paths pass Django system checks; all four WSGI/ASGI imports work.
- All 66 templates compile and their literal static-file references resolve.
- The migration was applied to a private copy of the uploaded database. Original
  columns and rows in all 36 existing data tables were unchanged.
- Flutter source import/asset paths and XML/Apple configuration parse checks passed.

During that review the browser could not launch because the execution environment denied Chromium's
socket creation. Flutter SDK analysis/builds, Windows launchers and live Razorpay,
email/SMS and settlement integrations were not executed. The Django runtime suite was
not rerun for this packaging-only delivery. See `REVIEW_2026-11-10.md`.

## Flutter and GitHub

Keep Django running, install the Flutter version required in `daksora_app/pubspec.yaml`,
and follow `daksora_app/RUN_IN_CMD.txt`. This source package is not an APK or IPA.
For a private repository, follow `GITHUB_PRIVATE_SETUP.md`. No remote repository was
created or changed during this review.

Copyright © 2026 Muhammed Faris C K. Third-party assets keep their own licences.
