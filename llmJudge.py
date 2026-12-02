## this script uses an LLM to judge variable names in source code files and saves the results to CSV files
import json
import os
import re
import time
import pandas as pd
import requests
from dotenv import load_dotenv
from extract import extract_variable_names

load_dotenv()

DATASETS_DIR = "Datasets"
RESULT_DIR = "result"
FOLDERS = [
    "Advanced_human",
    "Advanced_ai",
    "Beginner_human",
    "Beginner_ai",
    "Intermediate_human",
    "Intermediate_ai",
]
EXTENSIONS = (".java", ".js")

API_KEY = os.getenv("AI_AS_A_JUDGE_KEY") 
API_URL = os.getenv("AI_AS_A_JUDGE_API_URL") 
MODEL = os.getenv("AI_AS_A_JUDGE_MODEL")or "gpt-6.1-sol"


def _parse_scores(raw_text: str, names: list[str]) -> dict[str, dict]:
    if not raw_text:
        return {}
    cleaned = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        raw_text.strip(),
        flags=re.IGNORECASE | re.DOTALL,
    ).strip()
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if not match:
            return {}
        try:
            parsed = json.loads(match.group(0))
        except json.JSONDecodeError:
            return {}

    if not isinstance(parsed, dict):
        return {}
    raw_map = parsed.get("scores") if isinstance(parsed.get("scores"), dict) else parsed

    out = {}
    for name in names:
        item = raw_map.get(name)
        if isinstance(item, dict):
            score = item.get("score")
            reason = item.get("reason", "")
        else:
            score = item
            reason = ""
        if isinstance(score, (int, float)):
            r_score = int(round(score))
            if 1 <= r_score <= 5:
                out[name] = {"score": r_score, "reason": str(reason).strip()}
    return out


def judge_file_variables(code: str, filename: str, unique_vars: list[dict]) -> dict[str, dict]:
    if not API_KEY:
        raise RuntimeError("Missing API key in .env")
    if not unique_vars:
        return {}

    ext = os.path.splitext(filename)[1].lower()
    lang = "Java" if ext == ".java" else "JavaScript"
    names = [v["name"] for v in unique_vars]

    system_prompt = (
        "You are an LLM judge evaluating variable names in the context of the full source file.\n"
        "Rate each variable on a 1 to 5 scale based on clarity and fit with its role in the surrounding code:\n"
        "- 5 (Excellent): descriptive, clear, and fully consistent with the identifier's role.\n"
        "- 4 (Good): clear, with only minor room for improvement.\n"
        "- 3 (Acceptable): generic or imprecise, but not confusing.\n"
        "- 2 (Weak): does not reflect the identifier's role; the reader must inspect the code to understand it.\n"
        "- 1 (Poor): misleading or meaningless.\n"
        "Return ONLY valid JSON: {\"scores\": {\"<var_name>\": {\"score\": <1-5>, \"reason\": \"<short reason>\"}}}"
    )

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }

    current_code = code
    attempt = 0
    max_retries = 6

    while attempt < max_retries:
        user_prompt = (
            f"Language: {lang}\n"
            f"Variables: {json.dumps(unique_vars)}\n\n"
            f"Full source file:\n```{lang.lower()}\n{current_code}\n```"
        )
        payload = {
            "model": MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        
        }
        resp = requests.post(API_URL, headers=headers, json=payload, timeout=120)

        if resp.status_code == 413:
            current_code = current_code[: max(2000, int(len(current_code) * 0.6))]
            continue

        if resp.status_code == 429:
            retry_after = resp.headers.get("Retry-After")
            wait_s = int(float(retry_after)) + 2 if retry_after else 15 * (attempt + 1)
            if wait_s > 120:
                print(f"Rate limit wait too long ({wait_s}s). Stopping cleanly.")
                raise SystemExit(0)
            print(f"Rate limited (429). Waiting {wait_s}s...")
            time.sleep(wait_s)
            attempt += 1
            continue

        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
        return _parse_scores(content, names)

    raise RuntimeError("Exceeded max retries")


def process_folder(folder: str):
    folder_path = os.path.join(DATASETS_DIR, folder)
    if not os.path.isdir(folder_path):
        print(f"Skipping missing folder: {folder_path}")
        return [], 0, []

    rows = []
    failed = []
    files_count = 0

    for root, _, files in os.walk(folder_path):
        for file in sorted(files):
            if not file.lower().endswith(EXTENSIONS):
                continue
            path = os.path.join(root, file)
            try:
                with open(path, encoding="utf-8") as f:
                    code = f.read()

                seen = set()
                file_vars = []
                for kind, name, line in extract_variable_names(code, file):
                    if name in seen:
                        continue
                    seen.add(name)
                    file_vars.append({
                        "kind": kind,
                        "name": name,
                        "line": line,
                    })

                judged = judge_file_variables(code, file, file_vars)

                for v in file_vars:
                    info = judged.get(v["name"], {})
                    rows.append({
                        "dataset": folder,
                        "kind": v["kind"],
                        "name": v["name"],
                        "line": v["line"],
                        "score": info.get("score", ""),
                        "reason": info.get("reason", ""),
                    })

                files_count += 1
                time.sleep(2)
            except SystemExit:
                raise
            except Exception as e:
                failed.append((folder, path, str(e)))

    os.makedirs(RESULT_DIR, exist_ok=True)
    out_csv = os.path.join(RESULT_DIR, f"LLM_as_a_judge_{folder}.csv")
    pd.DataFrame(rows).to_csv(out_csv, index=False)

    return rows, files_count, failed


def main():
    total_rows = []
    all_failed = []
    files_per_folder = {}

    for folder in FOLDERS:
        rows, f_count, failed = process_folder(folder)
        files_per_folder[folder] = f_count
        total_rows.extend(rows)
        all_failed.extend(failed)

    print("Files processed per folder:", files_per_folder)
    print("Total names:", len(total_rows))
    print("Failed files:", all_failed)


if __name__ == "__main__":
    main()