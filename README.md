# Sigil

Sigil is a Python/Tkinter desktop application for creating, inspecting, testing, and safely extracting ZIP archives. It is designed as a simple archive workspace rather than a one-button compressor: users can collect files or folders, review archive contents before extraction, test archive integrity, and use AES password protection when the optional dependency is installed.

## Table of Contents

- [Features](#features)
- [Project Structure](#project-structure)
- [Architecture](#architecture)
- [Requirements](#requirements)
- [Installation](#installation)
- [Running the Project](#running-the-project)
- [How to Use](#how-to-use)
- [Security Notes](#security-notes)
- [Troubleshooting](#troubleshooting)
- [Future Enhancements](#future-enhancements)
- [License](#license)

## Features

- Compress individual files or complete folders into ZIP archives.
- Optional AES-encrypted ZIP creation with `pyzipper`.
- Adjustable compression level for regular ZIP files.
- Preview archive contents before extracting.
- Test archive integrity before trusting or sharing a ZIP file.
- Extract archives safely with path-traversal protection.
- Show file counts, original size, archive size, and space saved.
- Generate SHA-256 fingerprints for selected files.
- Open the most recent output location from inside the app.
- Clean GUI with focused actions and status feedback.

## Project Structure

```text
Sigil/
├── sigil.py          # Main Tkinter application and archive logic
├── requirements.txt  # Python package dependencies
├── README.md         # Project documentation
├── LICENSE           # MIT license
└── .gitignore        # Files and folders excluded from Git
```

## Architecture

Sigil is intentionally compact and currently uses a single-file application structure.

```text
User Interface
    |
    |-- Tkinter root window, sidebar buttons, options, status bar, output panel
    |
Application Controller
    |
    |-- CompressionApp class coordinates user actions and UI updates
    |
Archive Services
    |
    |-- zipfile for standard ZIP compression, preview, testing, and extraction
    |-- pyzipper for AES password-protected ZIP support
    |
Utility Layer
    |
    |-- File discovery for selected files/folders
    |-- Human-readable size formatting
    |-- SHA-256 hashing
    |-- Safe extraction path validation
```

### Main Components

- `CompressionApp`: Builds the GUI, handles button actions, and updates the output panel.
- `iter_files()`: Walks selected files and folders and produces archive-safe relative paths.
- `selected_total_size()`: Calculates selected file count and total size.
- `calculate_hash()`: Generates file hashes in chunks to avoid loading large files into memory.
- `safe_members()`: Blocks unsafe archive entries that try to extract outside the selected destination.
- `compress_selection()`: Creates regular or AES-encrypted ZIP archives.
- `preview_archive()`: Lists archive entries, sizes, and encryption flags.
- `test_archive()`: Runs ZIP integrity checks.
- `extract_archive()`: Extracts archives after validating destination paths.

## Requirements

- Python 3.8 or later
- Tkinter, usually included with Python
- `pyzipper`, required for AES-encrypted ZIP archives

Install dependencies from:

```bash
pip install -r requirements.txt
```

## Installation

Clone the repository:

```bash
git clone https://github.com/Pickachu19/Sigil.git
cd Sigil
```

Create and activate a virtual environment:

```bash
python -m venv .venv
```

On Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

On Linux or macOS:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Running the Project

```bash
python sigil.py
```

If Tkinter is missing on Linux, install it with your package manager. For example, on Ubuntu:

```bash
sudo apt install python3-tk
```

## How to Use

1. Click **Add Files** to select individual files, or **Add Folder** to include a complete folder.
2. Enable **AES password protection** if you want an encrypted archive.
3. Adjust the compression level if you are creating a regular ZIP archive.
4. Click **Compress Selection** and choose where to save the ZIP file.
5. Use **Preview Archive** to inspect a ZIP before extraction.
6. Use **Test Archive** to validate archive integrity.
7. Use **Extract Archive** to unpack a ZIP into a selected folder.
8. Use **Open Last Output** to open the folder containing the last archive or extraction result.

## Security Notes

- AES password protection requires `pyzipper`.
- Passwords must contain at least 10 characters, including uppercase, lowercase, number, and symbol.
- Sigil validates archive paths before extraction to prevent ZIP-slip/path-traversal attacks.
- Do not extract archives from unknown sources unless you trust them or have inspected them first.
- Keep your password safe. Sigil does not store or recover archive passwords.

## Troubleshooting

### `ModuleNotFoundError: No module named 'pyzipper'`

Install dependencies:

```bash
pip install -r requirements.txt
```

### Tkinter window does not open

Make sure Tkinter is installed and that your environment supports GUI windows. In headless WSL or server environments, the app may compile successfully but still fail to open a GUI display.

### PowerShell blocks virtual environment activation

Run PowerShell as your user and allow local scripts for the current user:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Then activate again:

```powershell
.\.venv\Scripts\Activate.ps1
```

## Future Enhancements

- Add drag-and-drop file support.
- Add progress bars for large archive operations.
- Add support for additional archive formats.
- Add a dedicated settings panel.
- Add automated unit tests for archive safety and compression behavior.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
