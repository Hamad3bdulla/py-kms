# Offline release inventory audit (2026-12-31)

This is a read-only maintenance and inventory tool. It identifies selected Windows builds from public Microsoft release information and checks catalog metadata. It does not start a KMS service, change the catalog, install keys, modify licensing, or prove that any software can be activated.

## Run without internet

From the repository root, using Python 3.8 or later (no additional packages required):

```text
python tools/audit_catalog.py
python tools/audit_catalog.py --windows-build 26200
python -m unittest discover -s tools -p test_*.py
```

The catalog audit exits with `0` when its limited checks detect no issues, `1` when review is required, and `2` if the input cannot be read or parsed. Build identification is metadata-only and uses the base build, not the full revision. Shared builds (for example 26100) cannot identify the OS edition without more information.

## Current findings

Audit of the existing master catalog: 28 Windows build records, 52 host records, 5 application records, 46 product groups and 320 SKU records. The XML parses, but the audit reports three malformed or absent identifiers, one repeated identifier group within SKU records, and missing release labels for Windows 11 25H2, 26H1 and 26H2. The repeated identifier group warrants review; this is not proof that each duplicate is incorrect.

| Product family | Existing catalog labels | Verified activation? |
| --- | --- | --- |
| Windows 11 24H2 / LTSC 2024 | 24H2 build label | No |
| Windows 11 25H2, 26H1, 26H2 | Missing explicit release labels; recognized by the separate inventory CLI | No |
| Windows Server 2022 and 2025 | Present | No |
| Windows Server 2024 | Label present; not a separate LTSC release in Microsoft's release table | No |
| Office LTSC 2024 and Project 2024 | Present | No |
| Visio LTSC 2024 | Present, malformed identifiers | No |

The existing catalog is not modified. Product names and inventory build labels alone do not establish activation compatibility or licensing eligibility. Use a properly licensed official Microsoft Volume Activation Services host for production activation on an isolated network. The Windows and Office official guidance covers locally hosted volume activation, and the Office guide describes telephone activation of the host if internet access is unavailable.

## Official references

- [Supported Windows client versions](https://learn.microsoft.com/windows/release-health/supported-versions-windows-client)
- [Windows 11 release information](https://learn.microsoft.com/en-us/windows/release-health/windows11-release-information)
- [Windows Server release information](https://learn.microsoft.com/windows-server/get-started/windows-server-release-info)
- [Office LTSC 2024 overview](https://learn.microsoft.com/en-us/office/ltsc/2024/overview)
- [Windows volume activation planning](https://learn.microsoft.com/windows/deployment/volume-activation/plan-for-volume-activation-client)
- [Configure a licensed Office KMS host](https://learn.microsoft.com/en-us/office/volume-license-activation/configure-a-kms-host-computer-for-office)
