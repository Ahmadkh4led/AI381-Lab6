# AI381 Lab 6 — Start Here

This is a fresh Lab 6 workspace created from the supplied `AI381_Lab6_Starter.zip`. It is separate from the Lab 5 repository.

## Open in VS Code (WSL)

1. Extract this folder inside your WSL home directory, for example `~/AI381-Lab6`.
2. Open Ubuntu/WSL terminal and run:

```bash
cd ~/AI381-Lab6
code .
```

## First setup

```bash
git init -b main
git add .
git commit -m "Initial AI381 Lab 6 starter"
git switch -c lab6

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt -r requirements-llm.txt
python -m pytest llm/tests -q
```

The starter's expected baseline is 17 passing tests (as described in the supplied Lab 6 instructions).

## Important: verify the official Lab 6 version before implementation

The supplied starter and the two uploaded instruction files are not fully aligned:

- The starter README and TXT instructions describe Ollama as the default serving path and include a vLLM Dockerfile as optional.
- The newer PDF describes vLLM CPU with an approximately 0.6B model, Azure Container Apps deployment as required, and no GPU.

Do not assume the Ollama workflow satisfies the newer PDF. Before Part 1/2, confirm which version Dr. Al-Omari expects on the current e-learning page. The starter has been preserved as supplied; no model-serving files or cloud workflow have been silently rewritten.

## Before pushing to GitHub

Create a new repository named `AI381-Lab6` under your GitHub account (empty repository; do not add a README, license, or .gitignore on GitHub). Then connect this local folder:

```bash
git remote add origin https://github.com/<YOUR-GITHUB-USERNAME>/AI381-Lab6.git
git push -u origin main
git push -u origin lab6
```

Replace `<YOUR-GITHUB-USERNAME>` with your actual GitHub username.

## Safety

- Do not commit `.env`, Azure credentials, tokens, Terraform state, or other secrets.
- `.gitignore` already excludes `llm/.env`, virtual environments, MLflow artifacts, and Terraform state.
- Keep working on `lab6`; merge finished work into `main` only when ready.
