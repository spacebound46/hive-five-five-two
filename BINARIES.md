# Binaries left out of git

| Upload IDs (identical copies) | Size | sha256 |
|---|---|---|
| 01M6HJH19YHR50EEQGJYRVBQDF.exe, 01M6HK1X141E7K7W1J5ZK2V4WS.exe | 124,735,928 bytes (119.0 MiB) | `0d13f0bfd2522e9f5785dea9be54f247c303ed6a9eb1957c18950afee9a142dc` |

**What it is.** It was identified statically and was **never run**. `file` isn't available on the box, so the header was parsed with `pefile` and `puremagic`:

- **Equivalent `file` output:** PE32 executable (GUI) Intel 80386, for MS Windows, Nullsoft Installer self-extracting archive.
- **Installer:** NSIS v3.04 stub (`.ndata` section; the 2018 PE timestamp is the stock NSIS stub).
- **Version info:** ProductName "Grok Bot", FileDescription "Grok Bot desktop agent", Version 0.78.1, CompanyName "SpaceXAI".
- **Authenticode:** present (15,656 bytes). The certificate chain names "Anysphere, Inc." under "Microsoft ID Verified Code Signing PCA 2021".

This is the Grok Bot desktop-agent installer. It is not Hive trading code.

**Why it's not in git.** GitHub rejects any file over 100 MB, and an installer doesn't belong in source history anyway.

**Recommendation.** If Mae wants it preserved alongside the repo:

1. Attach it to a **GitHub Release**, for example `uploads-2026-11-03`. Release assets can be up to 2 GB each.
2. Keep this file in git as the pointer, with the sha256 above, so the asset can be verified after download.

Git LFS is the alternative, but it counts against LFS storage and bandwidth quotas. Re-downloading the official installer is simpler still.
