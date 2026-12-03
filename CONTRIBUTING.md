# Contributing to RelayDrop

Thank you for considering contributing to **RelayDrop**!

## Core Design Principles

Before submitting changes, please keep these project principles in mind:

1. **Zero external dependencies**: The backend must rely strictly on the **Python 3 Standard Library** (no `pip` packages, no external database engines).
2. **100% offline frontend**: All HTML, CSS, JavaScript, icons, and QR generation must be bundled locally with zero external CDN links.
3. **Human-readable persistence**: Keep per-upload metadata (`meta.json`) and logs (`activity_log.csv`) clean and inspectable on disk.

## How to Contribute

1. Fork the repository and create a descriptive branch (e.g., `feature/zip-download` or `fix/windows-ipconfig`).
2. Make your changes and add or update unit tests in `tests/test_server.py`.
3. Run the full test suite and confirm every test passes:
   ```bash
   python -m unittest discover -s tests -v
   ```
4. Open a Pull Request describing the problem you solved and how you tested it.
