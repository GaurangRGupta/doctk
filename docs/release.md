# Releasing doctk (GitHub + winget)

Package id: `GaurangRGupta.doctk`  
Repo: https://github.com/GaurangRGupta/doctk

## Version

The only version string is in `src/doctk/__init__.py`:

```python
__version__ = "0.1.0"
```

`doctk --version` / `doctk -V` print that value. Bump it **before** tagging.

## Every release

1. Bump `__version__`.
2. Commit: `Bump version to x.y.z`
3. Tag and push:

   ```powershell
   git tag v0.1.0
   git push origin main --tags
   ```

4. GitHub Actions (`Release`) builds `doctk-x.y.z-windows-x64.exe` and attaches it to a GitHub Release.

Local build (optional check):

```powershell
.\scripts\build-windows.ps1
.\dist\doctk-0.1.0-windows-x64.exe --version
```

## First time on winget (manual)

`winget-releaser` can only **update** a package that already exists in [microsoft/winget-pkgs](https://github.com/microsoft/winget-pkgs). The first listing is a PR you open.

1. Create the public GitHub repo and push this project (repo root = this folder).
2. Publish the `v0.1.0` Release (tag push above).
3. Fork `microsoft/winget-pkgs` under **GaurangRGupta**.
4. Install [wingetcreate](https://github.com/microsoft/winget-create):

   ```powershell
   winget install Microsoft.WingetCreate
   ```

5. After the Release asset is public:

   ```powershell
   wingetcreate new https://github.com/GaurangRGupta/doctk/releases/download/v0.1.0/doctk-0.1.0-windows-x64.exe
   ```

   Fill in:

   - Package identifier: `GaurangRGupta.doctk`
   - Publisher: `GaurangRGupta`
   - Package name: `doctk`
   - License: `MIT`
   - Short description: extract a slice of a Word document into a new Word document
   - Installer type: `portable`
   - Command: `doctk`

6. Submit the PR. Microsoft review can take a few days. Until it merges, `winget install GaurangRGupta.doctk` will not find the package. People can still download the Release exe.

## Later releases (automatic)

1. Create a **classic** GitHub PAT with the `public_repo` scope (fine-grained tokens do not work).
2. Add it as a repository secret named `WINGET_TOKEN`.
3. Tag the next version. After the Release is published, `.github/workflows/winget.yml` opens the winget-pkgs PR.

## What users run

```powershell
winget install GaurangRGupta.doctk
doctk --version
```

`--pages` still needs [LibreOffice](https://www.libreoffice.org/) on the machine. Heading extract does not.
