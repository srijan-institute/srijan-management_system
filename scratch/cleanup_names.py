import os

def rename_files(root_dir):
    # Walk bottom-up to handle renaming files before directories
    for root, dirs, files in os.walk(root_dir, topdown=False):
        # Rename files
        for f in files:
            if " (1)" in f:
                old_path = os.path.join(root, f)
                new_name = f.replace(" (1)", "")
                new_path = os.path.join(root, new_name)
                if not os.path.exists(new_path):
                    try:
                        print(f"Renaming file: {old_path} -> {new_path}")
                        os.rename(old_path, new_path)
                    except Exception as e:
                        print(f"Error renaming file {old_path}: {e}")
                else:
                    try:
                        print(f"File already exists: {new_path}. Deleting the (1) version.")
                        os.remove(old_path)
                    except Exception as e:
                        print(f"Error removing file {old_path}: {e}")

        # Rename directories
        for d in dirs:
            if " (1)" in d:
                old_path = os.path.join(root, d)
                new_name = d.replace(" (1)", "")
                new_path = os.path.join(root, new_name)
                if not os.path.exists(new_path):
                    try:
                        print(f"Renaming dir: {old_path} -> {new_path}")
                        os.rename(old_path, new_path)
                    except Exception as e:
                        print(f"Error renaming dir {old_path}: {e}")
                else:
                    print(f"Skipping dir (already exists): {old_path}")

if __name__ == "__main__":
    rename_files(".")
