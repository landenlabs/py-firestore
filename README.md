<table border="0">
  <tr>
    <td>
      <!-- VERSION -->v1.0.0<br>
      <!-- DATE -->22-Jul-2026<br>
      macOS &nbsp;|&nbsp; Windows &nbsp;|&nbsp; Linux<br>
      <a href="https://landenlabs.com">Home</a>
    </td>
    <td>
      <a href="https://landenlabs.com">
        <img src="screens/landenlabs_400.webp" width="300" alt="LanDen Labs">
      </a>
    </td>
  </tr>
</table>

<img src="icon.png" width="72" align="left" alt="firestore-tool icon">

# firestore-tool

A CLI for inspecting and cleaning up a Firebase Firestore database: list root
collections, summarize document count and approximate size, delete a
collection's documents in batches, and print an estimated cost report based
on standard Firestore pricing.

**By [LanDen Labs](https://github.com/landenlabs) (2026)**

---

## Screenshots

_(coming soon)_

---

## Features

- **`--list`** — list every root collection in the database.
- **`--summarize COLLECTION`** — document count and approximate stored size
  (bytes/MB), based on stringified field data.
- **`--delete COLLECTION`** — delete every document in a collection, in
  batches of up to 500 (the Firestore write-batch limit). Prompts for
  confirmation unless `--yes` or `--dry-run` is given.
- **`--dry-run`** — with `--delete`, preview how many documents would be
  deleted without deleting anything.
- **`--cost`** — print an estimated cost report (reads, writes, deletes,
  storage) for the operation just performed, with standard Firestore
  pricing and free-tier quotas applied.
- **`--service-account PATH`** — use a service account key at a non-default
  location (default `serviceAccountKey.json` in the current directory).

---

## Requirements

- Python 3.9 or later
- [`firebase-admin`](https://pypi.org/project/firebase-admin/) (see `requirements.txt`)
- A Firebase service account key JSON file with Firestore access

---

## Installation

### Run from source

```bash
git clone https://github.com/landenlabs/firestore-tool.git
cd firestore-tool
pip install -r requirements.txt
python firestore-tool.py --help
```

Place your service account key at `serviceAccountKey.json` in the working
directory, or point at it with `--service-account`. **Never commit this
file** — it is already covered by `.gitignore`.

### Build a standalone binary

```bash
pyinstaller --onefile --name firestore-tool firestore-tool.py
```

Uses [PyInstaller](https://pyinstaller.org) to produce a self-contained
executable. Pushing a `v*` tag (e.g. `v1.0.0`) triggers
`.github/workflows/build.yml`, which builds macOS and Windows binaries and
publishes them to a GitHub Release automatically.

---

## Usage

```bash
# List every root collection:
firestore-tool.py --list

# Summarize document count and approximate size:
firestore-tool.py --summarize noiseEvents

# Summarize, then show an estimated cost report for that scan:
firestore-tool.py --summarize noiseEvents --cost

# Preview a deletion sweep without deleting anything:
firestore-tool.py --delete noiseEvents --dry-run

# Delete all documents in a collection (prompts for confirmation):
firestore-tool.py --delete noiseEvents

# Delete without a confirmation prompt (e.g. in a script):
firestore-tool.py --delete noiseEvents --yes

# Use a service account key at a non-default path:
firestore-tool.py --list --service-account /path/to/key.json
```

### All flags

| Flag | Purpose |
| ---- | ------- |
| `--list` | List all root collections |
| `--summarize COLLECTION` | Document count and approximate size for a collection |
| `--delete COLLECTION` | Delete every document in a collection, in batches |
| `--batch-size N` | Batch size for `--delete` (default 500, the Firestore limit) |
| `--dry-run` | With `--delete`, preview without deleting anything |
| `--yes` / `-y` | With `--delete`, skip the confirmation prompt |
| `--cost` | Print an estimated cost report for the operation performed |
| `--service-account PATH` | Path to the Firebase service account key |
| `--version` | Print version and exit |
| `--help` | Show full usage and examples |

---

## Project structure

```
firestore-tool/
├── firestore-tool.py            # Main script (single-file CLI; hardcodes VERSION = "vX.Y.Z")
├── VERSION                      # Bare X.Y.Z, mirrors firestore-tool.py's VERSION literal
├── set-version.bash             # Bump version, commit, tag, push (macOS/Linux)
├── set-version.ps1              # Bump version, commit, tag, push (Windows)
├── icon.png                     # App icon: baked into the release binaries, shown in README
├── icon.icns                    # App icon baked into the macOS release build
├── icon.ico                     # App icon baked into the Windows release build
├── make-icons.py                # Regenerate icon.icns/icon.ico from icon.png
├── requirements.txt
├── README.md
├── LICENSE
├── screens/                     # Images used in this README
└── .github/workflows/build.yml  # Tag-triggered build + GitHub Release
```

---

## Releasing

Versions are bumped with `set-version.bash` (or `set-version.ps1` on
Windows), run from the repo root:

```bash
./set-version.bash -version 1.0.1 -message "Fix batch-size validation"
```

This updates `VERSION`, the `VERSION` literal hardcoded in
`firestore-tool.py`, and the version/date markers at the top of this README
that feed the release build above.

---

## License

Apache 2.0 © [LanDen Labs](https://github.com/landenlabs) 2026
