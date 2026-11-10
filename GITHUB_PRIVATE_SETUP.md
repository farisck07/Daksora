# Put the corrected source in a private GitHub repository

Extract the full project ZIP and open its `Daksora` folder. Upload the
extracted source files; keep the downloadable ZIP and Python environment out of the repository.

On GitHub, create an empty repository, choose **Private**, and leave automatic
README/licence/gitignore creation unchecked because those files are included here.
Copy that repository's HTTPS or SSH URL. In the project terminal:

```powershell
git init
git add .
git diff --cached --name-only
git commit -m "Add reviewed DAKSORA source"
git branch -M main
git remote add origin YOUR_PRIVATE_REPOSITORY_URL
git push -u origin main
```

Replace `YOUR_PRIVATE_REPOSITORY_URL` with the URL you copied. Authenticate through
your normal GitHub sign-in or credential manager; do not paste tokens into source files.
For an existing repository, use its current checkout/remotes and review changes before
committing rather than reinitializing it or overwriting its history.

The included `.gitignore` excludes local environment files, secret keys, databases,
media, environments, builds and signing credentials. Keep those exclusions. Confirm
the staged file list contains source and intended public assets before committing.
The copyright holder is Muhammed Faris C K; see `LICENSE` and `THIRD_PARTY_NOTICES.md`.
