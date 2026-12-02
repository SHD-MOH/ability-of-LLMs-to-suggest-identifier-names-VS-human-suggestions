## this script runs the rules on all datasets and saves the results to a CSV file
import os
import pandas as pd
from extract import extract_variable_names
from checkRules import check_name

DATASETS_DIR = "Datasets"
EXTENSIONS = (".java", ".js")
SKIP_DIRS = {"node_modules", ".git"}

rows = []
failed = []
files_count = {}

for folder in sorted(os.listdir(DATASETS_DIR)):
    folder_path = os.path.join(DATASETS_DIR, folder)
    if not os.path.isdir(folder_path):
        continue
    files_count[folder] = 0

    for root, dirs, files in os.walk(folder_path):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for file in sorted(files):
            if not file.lower().endswith(EXTENSIONS):
                continue
            path = os.path.join(root, file)
            try:
                with open(path, encoding="utf-8") as f:
                    code = f.read()
                seen = set()  # names already counted in this file
                for kind, name, line in extract_variable_names(code, file):
                    if name in seen:
                        continue  # not the first definition, skip
                    seen.add(name)
                    rows.append({
                        "dataset": folder,
                        "file": os.path.relpath(path, folder_path),
                        "kind": kind,
                        "name": name,
                        "line": line,
                        **check_name(name, file),
                    })
                files_count[folder] += 1
            except Exception as e:
                failed.append((folder, path, str(e)))

os.makedirs("result", exist_ok=True)
pd.DataFrame(rows).to_csv("result/rules_result.csv", index=False)

print("Files processed per folder:", files_count)
print("Total names:", len(rows))
print("Failed files:", failed)