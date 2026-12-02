import argparse
import json
import os
import re
import time
from pathlib import Path
from dotenv import load_dotenv
import requests

from extract import extract_variable_names

load_dotenv()

API_KEY = os.getenv("RENAME_API_KEY")
API_URL = os.getenv("RENAME_API_URL")
MODEL = os.getenv("RENAME_MODEL")

LEVELS = ["Advanced", "Beginner", "Intermediate"]
VALID_EXTS = {".java", ".js"}
SKIP_DIRS = {"node_modules", ".git"}


def mask_variables_in_code(code: str, filename: str) -> tuple[str, dict[str, str]]:
    items = extract_variable_names(code, filename)
    if not code or not items:
        return code, {}

    name_to_placeholder: dict[str, str] = {}
    placeholder_to_original: dict[str, str] = {}

    for entry in items:
        if not isinstance(entry, (list, tuple)) or len(entry) < 2:
            continue
        var_name = entry[1]
        if not var_name or not isinstance(var_name, str):
            continue
        if var_name not in name_to_placeholder:
            idx = len(name_to_placeholder) + 1
            ph = f"var{idx}"
            name_to_placeholder[var_name] = ph
            placeholder_to_original[ph] = var_name

    if not placeholder_to_original:
        return code, {}

    # إخفاء كل ظهور للمتغيرات في كامل الملف لمنع تسريب الأسماء الأصلية للسياق
    # نرتب من الأطول للأقصر لتفادي التداخل الجزئي
    masked_code = code
    for orig_name, ph in sorted(name_to_placeholder.items(), key=lambda x: len(x[0]), reverse=True):
        masked_code = re.sub(rf"\b{re.escape(orig_name)}\b", ph, masked_code)

    return masked_code, placeholder_to_original


def build_prompt(masked_code: str, language: str, placeholders: list[str]) -> str:
    return (
        f"You are an experienced {language} software engineer refactoring code to improve readability.\n"
        f"Your task is to rename every masked variable placeholder ({', '.join(placeholders)}) "
        f"with a clear, descriptive, idiomatic {language} camelCase variable name that accurately reflects "
        "its purpose, data type, and behavior in the surrounding code.\n"
        "Rules:\n"
        "- Provide a meaningful renamed identifier for EVERY placeholder listed.\n"
        "- Do NOT keep placeholder names like var1, var2.\n"
        "- Use valid camelCase identifiers without spaces or special characters.\n"
        "- Return ONLY a valid JSON object where keys are the placeholders and values are the new variable names.\n\n"
        f"Code:\n```{language.lower()}\n{masked_code}\n```"
    )


def _shrink_masked_code_for_retry(masked_code: str, ratio: float = 0.6) -> str:
    lines = masked_code.splitlines()
    if len(lines) <= 20:
        return masked_code[: max(500, int(len(masked_code) * ratio))]

    important_indices = {
        idx for idx, line in enumerate(lines) if re.search(r"\bvar\d+\b", line)
    }
    target_count = max(20, int(len(lines) * ratio))
    kept_indices = set(important_indices)

    for idx in range(len(lines)):
        if len(kept_indices) >= target_count:
            break
        kept_indices.add(idx)

    return "\n".join(lines[i] for i in sorted(kept_indices))


def _parse_suggestions_json(raw_text: str, mapping: dict[str, str]) -> dict[str, str]:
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

    suggestions: dict[str, str] = {}
    for ph in mapping:
        val = parsed.get(ph)
        if isinstance(val, str):
            candidate = val.strip().split()[0] if val.strip() else ""
            candidate = re.sub(r"[^A-Za-z0-9_$]", "", candidate)
            if candidate and re.match(r"^[A-Za-z_$][A-Za-z0-9_$]*$", candidate):
                suggestions[ph] = candidate
    return suggestions


def _is_anthropic(url: str) -> bool:
    return "api.anthropic.com" in (url or "")


def _build_request(url: str, key: str, model: str, system_msg: str, user_msg: str) -> tuple[dict, dict]:
    if _is_anthropic(url):
        headers = {
            "x-api-key": key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model,
            "max_tokens": 1024,
            "system": system_msg,
            "messages": [{"role": "user", "content": user_msg}],
        }
        return headers, payload

    headers = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_msg},
            {"role": "user", "content": user_msg},
        ],
    }
    return headers, payload


def _extract_response_text(url: str, data: dict) -> str:
    if _is_anthropic(url):
        blocks = data.get("content") or []
        return "".join(
            b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text"
        )
    return data["choices"][0]["message"]["content"]


def suggest_names(masked_code: str, ext: str, mapping: dict[str, str]) -> dict[str, str]:
    if not API_KEY or not API_URL or not MODEL:
        raise RuntimeError("RENAME_API_KEY, RENAME_API_URL, and RENAME_MODEL must be set in .env.")
    if not mapping:
        return {}

    language = "Java" if ext.lower() == ".java" else "JavaScript"
    system_msg = (
        "You are an expert programmer specializing in clean code and variable renaming. "
        "Given code with masked variables (var1, var2, ...), analyze the context and rename each variable "
        "to a clear, descriptive, idiomatic identifier. "
        "Output ONLY a valid JSON object mapping each placeholder (e.g., \"var1\") to its new variable name. "
        "Do not include markdown, explanations, or extra text."
    )

    placeholders = list(mapping.keys())
    current_masked_code = masked_code
    max_retries = 6
    payload_retries = 0
    attempt = 0

    while attempt < max_retries:
        prompt = build_prompt(current_masked_code, language, placeholders)
        headers, payload = _build_request(API_URL, API_KEY, MODEL, system_msg, prompt)
        resp = requests.post(API_URL, headers=headers, json=payload, timeout=120)

        if resp.status_code == 413:
            payload_retries += 1
            if payload_retries <= 3:
                current_masked_code = _shrink_masked_code_for_retry(current_masked_code, ratio=0.6)
                print(f"Payload too large (413). Shrinking context and retrying ({payload_retries}/3)...")
                continue
            print("Warning: Payload still too large (413) after shrinking. Skipping AI suggestions for this file.")
            return {}

        if resp.status_code == 429:
            retry_after = resp.headers.get("Retry-After")
            if retry_after:
                wait_seconds = int(float(retry_after)) + 2
                if wait_seconds > 120:
                    print(f"Rate limit hit (Retry-After: {wait_seconds}s). Stopping so you can resume later.")
                    raise SystemExit(0)
            else:
                wait_seconds = 15 * (attempt + 1)
            print(f"Rate limited (429). Waiting {wait_seconds}s before retry {attempt + 1}/{max_retries}...")
            time.sleep(wait_seconds)
            attempt += 1
            continue

        if resp.status_code >= 400:
            raise requests.HTTPError(f"{resp.status_code} Error: {resp.text}", response=resp)
        break
    else:
        raise RuntimeError("Exceeded max retries due to rate limits.")

    content = _extract_response_text(API_URL, resp.json())
    suggestions = _parse_suggestions_json(content, mapping)
    if not suggestions:
        print(f"Warning: Empty/unparsed response for placeholders {placeholders}: {content[:200]}")
    return suggestions


def apply_suggestions(code: str, mapping: dict[str, str], suggestions: dict[str, str]) -> str:
    ordered = sorted(mapping.items(), key=lambda item: len(item[1]), reverse=True)
    result = code
    for ph, orig_name in ordered:
        new_name = suggestions.get(ph, orig_name)
        if new_name and new_name != orig_name:
            result = re.sub(rf"\b{re.escape(orig_name)}\b", new_name, result)
    return result


def process_file(src_file: Path, dst_file: Path, force: bool = False) -> None:
    if dst_file.exists() and not force:
        return

    code = src_file.read_text(encoding="utf-8", errors="ignore")
    masked_code, mapping = mask_variables_in_code(code, src_file.name)
    suggestions = suggest_names(masked_code, src_file.suffix, mapping)
    renamed_code = apply_suggestions(code, mapping, suggestions)

    dst_file.parent.mkdir(parents=True, exist_ok=True)
    dst_file.write_text(renamed_code, encoding="utf-8")
    renamed_pairs = {mapping[ph]: new for ph, new in suggestions.items() if mapping.get(ph) != new}
    print(f"Saved: {dst_file} | renamed: {renamed_pairs}")
    time.sleep(2)


def main():
    parser = argparse.ArgumentParser(description="Generate AI-renamed counterparts for human code datasets.")
    parser.add_argument("--datasets-dir", default="Datasets", help="Base datasets directory")
    parser.add_argument("--force", action="store_true", help="Overwrite existing AI files")
    args = parser.parse_args()

    base_dir = Path(args.datasets_dir)
    for level in LEVELS:
        human_dir = base_dir / f"{level}_human"
        ai_dir = base_dir / f"{level}_ai"
        if not human_dir.exists():
            continue

        for root, dirs, files in os.walk(human_dir):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for fname in sorted(files):
                src_file = Path(root) / fname
                if not src_file.is_file() or src_file.suffix.lower() not in VALID_EXTS:
                    continue
                rel_path = src_file.relative_to(human_dir)
                dst_file = ai_dir / rel_path
                process_file(src_file, dst_file, force=args.force)


if __name__ == "__main__":
    main()