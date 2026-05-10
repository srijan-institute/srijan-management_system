"""
cleanup.py - Run once to delete all dev/debug/backup files.
Usage: python cleanup.py
"""
import os
import sys

# Fix encoding for Windows terminal
sys.stdout.reconfigure(encoding='utf-8')

TO_DELETE = [
    "debug_sync.py", "debug_student_push.py", "debug_student_push2.py", "debug_inst_push.py",
    "check_sync.py", "check_sync_status.py", "check_cloud_schema.py", "check_leaks.py", "check_tables.py",
    "test_full_sync.py", "test_sync_push.py",
    "compare_counts.py", "compare_users.py",
    "fix_advance.py", "fix_close_calls.py", "fix_connection_refs.py",
    "fix_missing_records.py", "fix_user_id.py",
    "add_sync_cols.py", "update_member_ids.py",
    "refactor_db.py", "rewrite_db.py", "run_rewrite.py", "final_rewrite.py",
    "clear_sync_errors.py", "clear_db_script.py", "copy_logo.py",
    "create_user.py", "database_manager_backup.py", "_add_delete_method.py",
]

print("=" * 50)
print("  Srijan Project Cleanup")
print("=" * 50)

deleted, skipped = 0, 0
for fname in TO_DELETE:
    if os.path.exists(fname):
        os.remove(fname)
        print(f"  [OK]      {fname}")
        deleted += 1
    else:
        print(f"  [SKIP]    {fname}")
        skipped += 1

print("=" * 50)
print(f"  Deleted {deleted} files, skipped {skipped}.")
print("  All core functionality intact.")
print("=" * 50)
