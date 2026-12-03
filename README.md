# ability-of-LLMs-to-suggest-identifier-names-VS-human-suggestions
A study comparing human-authored identifier names against AI-suggested identifier names (`claude-sonnet-5`)across three difficulty levels (**Beginner**, **Intermediate**, and **Advanced**) using both static rule-based analysis and an **LLM-as-a-Judge** (`gpt-6.1-sol`) evaluation pipeline.

---

## Overview

Identifier naming plays a direct role in code . This project evaluates identifier naming quality across six JavaScript and Java dataset variants:

- `Beginner_human` & `Beginner_ai`
- `Intermediate_human` & `Intermediate_ai`
- `Advanced_human` & `Advanced_ai`

Each dataset is evaluated along two complementary dimensions:
1. **Rule-Based Static Analysis (`checkRules.py`):** Checks structural and convention-based violations (`Generic`, `Numbered Suffix`, `Bad Convention`, and `Any Violation`).
2. **LLM-as-a-Judge Evaluation (`llmJudge.py`):** Scores identifier appropriateness in context using `gpt-6.1-sol` and outputs per-dataset evaluation CSVs under `result/`.

---

## Usage

### 1. Generate AI-Suggested Identifier Names (`aiRename.py`)

Before running the evaluations, `aiRename.py` generates the AI-renamed versions of the human datasets (`Beginner_ai`, `Intermediate_ai`, and `Advanced_ai`).

**How it works :**
1. **Extract & Mask Identifiers:** Parses the original JavaScript files using `tree-sitter` to locate variable/identifier declarations and replaces their original names with masked placeholders (`var_1`, `var_2`, etc.) while keeping the surrounding code structure and comments intact.
2. **Prompt the LLM for Suggestions:** Sends the masked code context to the LLM so it can infer the purpose of each variable and suggest meaningful identifier names.
3. **Reconstruct AI Datasets:** Replaces the masked placeholders with the LLM's suggested names and saves the updated files into the corresponding `*_ai` dataset folders.

Run the renaming script:

```bash
python aiRename.py
```


### 2. Run Rule-Based Evaluation

Run static rule checks across all dataset folders to generate `result/rules_result.csv`:

```bash
python runRules.py
```

### 3. Run LLM-as-a-Judge Evaluation

Run across all dataset folders:

```bash
python llmJudge.py
```

---

### 4. Generate Summary Tables

Generate the rule-based and LLM-as-a-Judge summary tables into `result/final result.csv` and `result/final result.txt`:

```bash
python summarize_results.py
```

---

## Key Findings
![Results Tables](media/results.png)
- **Rule-based evaluation (`runRules.py`):** Contrary to expectations, **Advanced – Human** recorded the highest violation rate among all datasets, whereas **Beginner – AI** and **Beginner – Human** had the lowest violation rates with only a very slight difference between them.
- **LLM-as-a-Judge evaluation (`llmJudge.py`):** Across the datasets, identifier ratings are largely concentrated around score **5**. Notably, **Advanced – AI** is the only group where some identifiers received a score of **1**, while **Beginner – AI** achieved the highest share of score **5**, followed by **Beginner – Human**, aligning with the low violation rates observed in the first evaluation contrary to expectation.

---

## Limitations

- **Masked variables and context/comment leakage:** Masking variable names initially before prompting the LLM to suggest names allows the model to infer or guess the original identifiers from surrounding code context and comments, leading to naming patterns that resemble the original names from the start.
- **Small dataset size from a single source per level:** Because each difficulty level relies on a relatively small dataset drawn from a single source, certain violation types can appear disproportionately higher than others by a wide margin.
- **Potential LLM-as-a-Judge bias:** Even when using different models across steps, LLM-based judging may still carry some degree of bias.
- **Variable count shifts between AI and Human versions:** Differences in the number of variables between the AI and Human versions occur because the AI attempts to modify, restructure, and improve parts of the code during processing.
  
---

## Authors

– Shahad Alzubide 
– Bayan Alsulami 
– Ruba Almabadi 
– Almaha Alsolami 
– Wateen Alharthy





