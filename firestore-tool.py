#!/usr/bin/env python3
# ----------------------------------------------------------------------
# Copyright (c) 2026 LanDen Labs - Dennis Lang
# https://landenlabs.com
# ----------------------------------------------------------------------
"""firestore-tool - List, summarize, and delete Firestore collections, with an estimated cost report"""

import argparse
import sys
import traceback

VERSION = "v1.0.0"

DEFAULT_SERVICE_ACCOUNT_PATH = "serviceAccountKey.json"
MAX_BATCH_SIZE = 500  # Firestore write-batch limit

# Standard Firestore pricing, us-central1 / default tier (USD), as of 2026.
COST_PER_READ = 0.06 / 100_000
COST_PER_WRITE = 0.18 / 100_000
COST_PER_DELETE = 0.02 / 100_000
COST_PER_GB_MONTH = 0.18

# Daily free-tier quotas.
FREE_READS_PER_DAY = 50_000
FREE_WRITES_PER_DAY = 20_000
FREE_DELETES_PER_DAY = 20_000
FREE_STORAGE_GB = 1.0


def init_firestore(service_account_path):
    """Initialize the Firebase Admin SDK and return a Firestore client."""
    try:
        import firebase_admin
        from firebase_admin import credentials, firestore
    except ImportError:
        print("Error: firebase-admin is required.  Install: pip install -r requirements.txt",
              file=sys.stderr)
        sys.exit(1)

    if not firebase_admin._apps:
        try:
            cred = credentials.Certificate(service_account_path)
        except FileNotFoundError:
            print(f"Error: service account key not found at '{service_account_path}'. "
                  "Pass --service-account PATH or place the key at the default location.",
                  file=sys.stderr)
            sys.exit(1)
        except ValueError:
            print(f"Error: '{service_account_path}' is not a service account key "
                  "(e.g. it's an Android app's google-services.json, not a server "
                  "credential). Download one from Firebase Console -> Project "
                  "Settings -> Service Accounts -> Generate new private key.",
                  file=sys.stderr)
            sys.exit(1)
        firebase_admin.initialize_app(cred)
    return firestore.client()


def list_collections(db):
    """List all root collections in Firestore."""
    names = sorted(col.id for col in db.collections())
    print(f"\n--- Root Collections ({len(names)}) ---")
    if not names:
        print("No collections found.")
    for name in names:
        print(f" - {name}")
    return names


def _document_size(doc):
    """Approximate on-the-wire size of a document: its ID plus its stringified fields."""
    doc_data = str(doc.to_dict())
    return len(doc.id.encode("utf-8")) + len(doc_data.encode("utf-8"))


def summarize_collection(db, collection_name):
    """Print and return the document count and approximate total size of a collection."""
    print(f"\n--- Summary for Collection: '{collection_name}' ---")
    docs = list(db.collection(collection_name).stream())
    doc_count = len(docs)
    total_bytes = sum(_document_size(doc) for doc in docs)
    total_mb = total_bytes / (1024 ** 2)

    print(f"Total Documents: {doc_count}")
    print(f"Approximate Data Size: {total_bytes} bytes ({total_mb:.4f} MB)")
    return doc_count, total_bytes


def delete_collection(db, collection_name, batch_size=MAX_BATCH_SIZE, dry_run=False):
    """Delete every document in a collection, in batches. Returns the number deleted."""
    verb = "Would delete" if dry_run else "Deleting"
    print(f"\n--- {verb} Documents in Collection: '{collection_name}' ---")

    coll_ref = db.collection(collection_name)
    deleted_count = 0
    while True:
        docs = list(coll_ref.limit(batch_size).stream())
        if not docs:
            break

        if dry_run:
            deleted_count += len(docs)
            break  # Dry-run can't page past documents it never deletes.

        batch = db.batch()
        for doc in docs:
            batch.delete(doc.reference)
        batch.commit()
        deleted_count += len(docs)
        print(f"Deleted batch... total so far: {deleted_count}")

    print(f"{'Would delete' if dry_run else 'Deleted'} {deleted_count} document(s) "
          f"{'in' if dry_run else 'from'} '{collection_name}'.")
    return deleted_count


def print_cost_report(reads=0, writes=0, deletes=0, stored_bytes=0):
    """Print an estimated cost report for the given operation counts and storage footprint."""
    billable_reads = max(0, reads - FREE_READS_PER_DAY)
    billable_writes = max(0, writes - FREE_WRITES_PER_DAY)
    billable_deletes = max(0, deletes - FREE_DELETES_PER_DAY)

    stored_gb = stored_bytes / (1024 ** 3)
    billable_gb = max(0, stored_gb - FREE_STORAGE_GB)

    read_cost = billable_reads * COST_PER_READ
    write_cost = billable_writes * COST_PER_WRITE
    delete_cost = billable_deletes * COST_PER_DELETE
    storage_cost = billable_gb * COST_PER_GB_MONTH
    total_cost = read_cost + write_cost + delete_cost + storage_cost

    print("\n--- Estimated Cost Report ---")
    print(f"Reads: {reads}  Writes: {writes}  Deletes: {deletes}")
    print(f"Stored Data: {stored_gb:.6f} GB (billable: {billable_gb:.6f} GB)")
    print(f"Estimated Storage Cost: ${storage_cost:.4f}")
    print(f"Estimated Operation Cost: ${(read_cost + write_cost + delete_cost):.4f}")
    print(f"Total Estimated Cost: ${total_cost:.4f} USD")
    print("(Free daily/monthly tier quotas applied before billing.)")


def confirm(prompt):
    """Ask the user to type 'yes' on an interactive terminal; refuse on a non-interactive one."""
    if not sys.stdin.isatty():
        print("Refusing to proceed without --yes on a non-interactive terminal.", file=sys.stderr)
        return False
    return input(f"{prompt} [yes/N] ").strip().lower() == "yes"


def main():
    parser = argparse.ArgumentParser(
        description=f"firestore-tool {VERSION}\n"
                     "List, summarize, and delete Firestore collections, with an estimated cost report.",
        epilog="""Examples:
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
""",
        formatter_class=argparse.RawTextHelpFormatter,
    )

    parser.add_argument(
        '--list', action='store_true',
        help='List all root collections',
    )
    parser.add_argument(
        '--summarize', metavar='COLLECTION',
        help='Report document count and approximate size for a collection',
    )
    parser.add_argument(
        '--delete', metavar='COLLECTION',
        help='Delete every document in a collection, in batches',
    )
    parser.add_argument(
        '--batch-size', type=int, default=MAX_BATCH_SIZE, metavar='N',
        help=f'Batch size for --delete (default {MAX_BATCH_SIZE}, the Firestore limit)',
    )
    parser.add_argument(
        '--dry-run', action='store_true',
        help='With --delete, preview the document count without deleting anything',
    )
    parser.add_argument(
        '--yes', '-y', action='store_true',
        help='With --delete, skip the interactive confirmation prompt',
    )
    parser.add_argument(
        '--cost', action='store_true',
        help='Print an estimated cost report for the reads/writes/deletes just performed',
    )
    parser.add_argument(
        '--service-account', default=DEFAULT_SERVICE_ACCOUNT_PATH, metavar='PATH',
        help=f'Path to the Firebase service account key (default {DEFAULT_SERVICE_ACCOUNT_PATH})',
    )
    parser.add_argument('--version', action='version', version=f'%(prog)s {VERSION}')

    args = parser.parse_args()

    if not (args.list or args.summarize or args.delete):
        parser.error("specify at least one of --list, --summarize, or --delete")

    if args.batch_size < 1 or args.batch_size > MAX_BATCH_SIZE:
        parser.error(f"--batch-size must be between 1 and {MAX_BATCH_SIZE}")

    if args.delete and not args.dry_run and not args.yes:
        if not confirm(f"Delete ALL documents in '{args.delete}'?"):
            print("Aborted.", file=sys.stderr)
            sys.exit(1)

    db = init_firestore(args.service_account)

    reads = writes = deletes = stored_bytes = 0

    if args.list:
        list_collections(db)

    if args.summarize:
        reads, stored_bytes = summarize_collection(db, args.summarize)

    if args.delete:
        deletes = delete_collection(db, args.delete, args.batch_size, args.dry_run)

    if args.cost:
        print_cost_report(reads=reads, writes=writes, deletes=deletes, stored_bytes=stored_bytes)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        traceback.print_exc()
        sys.exit(1)
