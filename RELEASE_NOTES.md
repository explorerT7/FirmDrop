# FIRMDROP
## Release Notes

**Version:** 1.0.1  
**Release Channel:** Stable  
**Release Type:** Maintenance Update  
**Release Date:** December 31, 2026

**Developer:** explorerT7

---

## Overview

FirmDrop 1.0.1 is a maintenance update to FirmDrop, focused on fixing issues with the application interface and version detection.

FirmDrop is an independently developed firmware management application designed for compatible CircuitMess Artemis smartwatches.

The application provides users with the ability to install custom firmware and restore the original default firmware.

## What's Changed

### Menu Color Fixes

- Fixed incorrect colors displayed in the application menu.
- Improved the consistency of the menu's appearance.

### Version Detection Fix

- Fixed a bug that caused FirmDrop to incorrectly identify its installed version as `0.0.0`.
- This issue could cause the application to repeatedly attempt to update.
- FirmDrop now correctly identifies its version, preventing the indefinite update attempts caused by this bug.

## Features

### Custom Firmware Installation

- Provides functionality for installing custom firmware.
- Allows users to install independently developed firmware on compatible devices.

### Default Firmware Restoration

- Allows users to reinstall the original CircuitMess Artemis firmware.
- Retrieves the required original firmware source code directly from CircuitMess's public source code repository.
- Uses the retrieved source code as part of the default firmware restoration process.

### Application Interface

- Provides a dedicated interface for firmware management.
- Organizes available firmware operations into an accessible application.

## External Dependencies

Default firmware restoration depends on access to CircuitMess's public source code repository.

FirmDrop does not claim ownership of the original CircuitMess firmware source code.

If CircuitMess changes its repository structure, source code, or availability, default firmware restoration may be affected.

## Known Issues

**No known issues.**

No known issues have been identified at the time of this release.

## Compatibility

| Component | Details |
|---|---|
| Target Device | CircuitMess Artemis |
| Application | FirmDrop |
| Version | 1.0.1 |
| Release Channel | Stable |
| Default Firmware Source | CircuitMess |
| Developer | explorerT7 |

## Important Notices

- FirmDrop is independently developed and is not an official CircuitMess product.
- Use the application entirely at your own risk.
- No warranty is provided.
- Using the application may affect or void your manufacturer warranty.
- CircuitMess retains ownership of its original firmware, hardware, logos, and branding.
- Ensure that the device remains connected during firmware installation.
- Review the Terms of Service before using the application.

## Source Code Maintenance

Only the latest version of FirmDrop's source code is retained by the developer.

Previous source code versions are not guaranteed to be available.

## Future Development

Future releases may include:

- Additional firmware management functionality.
- Improved installation and restoration procedures.
- Better error handling.
- Interface improvements.
- Additional device compatibility.
- Performance and reliability improvements.

Future features are not guaranteed.

---

**Thank you for using FirmDrop!**

Developed independently by explorerT7.

Contact: csaul102736@proton.me

Copyright © 2026 explorerT7.
