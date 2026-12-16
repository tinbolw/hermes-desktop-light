# Hermes Desktop Light

Unofficial GitHub Actions builds of the **remote-only** Hermes Desktop client for **Windows x64** and **Linux x64**. Connect to an existing [Hermes Agent](https://github.com/NousResearch/hermes-agent) gateway without installing the local agent on your computer.

Light keeps the Electron desktop UI, but leaves out the bundled agent, Python dependencies, standalone Node.js tooling, and other tools used by the local backend. It cannot start its own Hermes backend. These workflows build directly from a selected upstream release tag; this repo doesn't fork or patch Hermes source.

## Build and download

1. In **Actions**, open the [Windows x64 workflow](https://github.com/tinbolw/hermes-desktop-light/actions/workflows/build-windows-light.yml) or the [Linux x64 workflow](https://github.com/tinbolw/hermes-desktop-light/actions/workflows/build-linux-light.yml).
2. Choose **Run workflow** on `main` and enter an upstream stable tag, such as `v0.23.5`. For Windows, check **Sign** if signing is configured and you want an installable package.
3. Open the completed run and download the ZIP under **Artifacts**. Extract it before using the package. Artifacts are retained for 14 days; they aren't permanent downloads.

| Platform | Artifact contents |
| --- | --- |
| Windows x64 | `.msix` and build info. Unsigned by default; a signed artifact is uploaded separately when signing succeeds. |
| Linux x64 | `.AppImage`, `SHA256SUMS`, and `build-info.txt`. |

## Install

### Windows x64

Use the **signed** `.msix`. For a self-signed package, import **only the matching public `.cer`** that you generated or already trust into `LocalMachine\TrustedPeople` from an elevated Windows PowerShell. This is a one-time step per certificate. Then install the extracted package:

```powershell
Add-AppxPackage -Path 'C:\path\to\HermesLight-win-x64.msix'
```

Replace the example path with the actual file. To upgrade, install a newer MSIX with the same package identity and signing certificate. The workflow doesn't publish a Windows `.appinstaller` feed, so updates are manual.

### Linux x64

From the extracted artifact directory, verify the checksum, make the AppImage executable, and launch it:

```bash
sha256sum -c SHA256SUMS
chmod +x HermesLight-*.AppImage
./HermesLight-*.AppImage
```

- **Arch Linux:** If the launcher reports a missing `libfuse.so.2`, install `fuse2` with `sudo pacman -S fuse2`.
- **NixOS:** Enable `programs.appimage.enable` and launch it via `appimage-run ./HermesLight-*.AppImage`. To run AppImages directly, also enable `programs.appimage.binfmt`.
- **App menu:** Keep the AppImage at a fixed path, such as `~/Applications/HermesLight.AppImage`, and point a `.desktop` entry in `~/.local/share/applications/` at its absolute path. Replace the file at that same path when upgrading.

Open Hermes Light and connect it to your existing gateway. The gateway runs the agent and tools; Light is the desktop client.

## Configure Windows signing

The optional signing job runs separately from the build and only on `main`. Create a GitHub Actions environment called `windows-signing`, restrict deployments to `main`, and optionally require approval. Create a dedicated, exportable code-signing certificate whose subject exactly matches the unsigned MSIX's `AppxManifest.xml` publisher. See Microsoft's [MSIX certificate guide](https://learn.microsoft.com/en-us/windows/msix/package/create-certificate-package-signing).

| Kind | Name | Value |
| --- | --- | --- |
| Secret | `SIGNING_PFX_BASE64` | Base64-encoded password-protected `.pfx` |
| Secret | `SIGNING_PFX_PASSWORD` | Password for the `.pfx` |
| Variable | `SIGNING_CERT_THUMBPRINT` | Expected certificate thumbprint |

Never commit the `.pfx`, its Base64 representation, or its password. Keep the same certificate for future builds, and trust its public `.cer` only on machines where you want to install your builds.

## Upstream release checks

The [release workflow](https://github.com/tinbolw/hermes-desktop-light/actions/workflows/check-upstream-desktop.yml) runs daily at **16:23 UTC**. It checks the latest stable Hermes Agent GitHub release and, if it is newer than the baseline and not already published here, builds both platforms and publishes the signed Windows MSIX and Linux AppImage.

A manual run defaults to **Dry run**. Set the repository Actions variable `HERMES_LIGHT_BASELINE` to the stable tag you're already using if you want to override the `v0.23.5` baseline.

## Install with Nix and Home Manager

The `x86_64-linux` flake package wraps the published AppImage and includes its icon and app-menu entry. It does not need `binfmt` or a separate handwritten launcher. Once this flake is on `main`, add it to your configuration's inputs:

```nix
inputs.hermes-light.url = "github:tinbolw/hermes-desktop-light/main";
# Optional: share your existing nixpkgs input.
# inputs.hermes-light.inputs.nixpkgs.follows = "nixpkgs";
```

Use `inputs.hermes-light.packages.x86_64-linux.default` in `home.packages` (with `inputs` in scope). Remove any old manual or Home Manager Hermes Light launcher to avoid duplicate menu entries.

The release workflow calls [Nix sync](.github/workflows/sync-nix-release.yml) after publishing, using the exact release tag. There is no separate sync timer. To catch up an existing release or retry a failed sync without rebuilding, run **Sync Nix package to a Light release** manually on `main`; manual runs use this repository's latest published stable release. Sync verifies the AppImage against its GitHub asset digest and commits only `release.json`. It won't move the pin backward or accept changed bytes under an already-pinned tag. Repository rules must allow the Actions token to push that manifest commit to `main`.

On your NixOS configuration, run `nix flake update hermes-light` and apply your usual Home Manager or NixOS switch. The machine won't install an update until you update your lock file and apply the configuration.

When adding the flake to this repo for the first time, stage the new files, run `nix flake lock` and `nix build .#default`, then commit the generated `flake.lock` along with the setup.

## AI disclosure

This README and the GitHub Actions workflows were drafted with AI assistance. Review the workflows and verify the artifacts before using them, especially before trusting a signing certificate or giving CI access to a private key.

## Upstream

Hermes Agent and Hermes Desktop are developed by **Nous Research** and distributed under the [MIT license](https://github.com/NousResearch/hermes-agent/blob/main/LICENSE). This repository is unofficial. See the upstream [Desktop build guide](https://github.com/NousResearch/hermes-agent/blob/main/apps/desktop/BUILDING.md) for packaging details.
