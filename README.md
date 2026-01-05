# 🧬 BenchToByte

> **The Invisible Lab Notebook for Bioinformaticians.**

[![Python](https://img.shields.io/badge/Python-3.9%2B-blue)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green)]()

**BenchToByte (`btb`)** eliminates the friction of reproducible research. It silently records your terminal sessions—understanding the difference between commands, outputs, and errors—and allows you to curate them into pristine Markdown notebooks.

---

## ✨ Features

- **🔎 Semantic Capture**: Uses shell hooks (Zsh) to intelligently log commands. It knows _exactly_ what you typed and what the computer outputted.
- **📝 Live Annotation**: Add notes (`btb note`) in real-time, interleaved perfectly with your command history.
- **📦 Portable**: Built as a standard Python Wheel. Install it on your laptop, your HPC cluster, or your cloud instance.
- **🐍 Conda Ready**: Works flawlessly inside and across Conda environments.
- **🛡️ Project Isolation**: Keep your "Genomics" project separate from your "Proteomics" project with local databases.

---

## 🚀 Getting Started

### Installation

**Option 1: Developer Install**

```bash
git clone https://github.com/your/repo.git
cd BenchToByte
pip install -e .
```

**Option 2: Portable Install (Any Machine)**
Copy the `.whl` file from `dist/` and run:

```bash
pip install bench_to_byte-0.1.0-py3-none-any.whl
```

### Usage Workflow

#### 1. Initialise

Set up your notebook database.

```bash
btb init
# OR for project-specific isolation:
btb init --local
```

#### 2. Record

Start working. `btb` spawns a new shell and stays out of your way.

```bash
# Start a session
btb session --name "RNA-Seq Alignments"

# Use the full alias if you prefer
benchtobyte session --name "RNA-Seq Alignments"
```

#### 3. Annotate

Did something interesting happen? Note it down.

```bash
btb note "Alignment rate is lower than expected (65%). Checking references."
```

#### 4. Export

Turn your work into a shareable document.

```bash
# Full Notebook (Commands + Output + Notes)
btb export 1 --output log.md

# Clean Pipeline (Commands + Notes ONLY)
btb export 1 --commands-only --output pipeline.md
```

#### 5. Daily Journal (Cumulative Progress Log)

Keep a running journal of today's work without overwriting previous entries.

```bash
btb daily
# Appends all today's sessions to daily_log.md with timestamps
# Each run adds a new dated entry - nothing gets overwritten!
```

#### 6. Snapshot (Git)

Capture the state of your project files alongside your data.

```bash
btb snapshot --message "Post-alignment cleanup"
# Automatically: git init (if needed) -> git add . -> git commit
```

---

## 🔧 Advanced

### Parallel Projects

To keep projects separate, navigate to your project folder and run `btb init --local`.
This creates a `.btb.db` file in that folder. whenever you run `btb session` from that folder (or subfolders), it will automatically use that local database.

### Conda Integration

BenchToByte automatically handles environment variables, so successful `conda activate` commands are recorded and the environment context is preserved in the subshell.

---

_Generated with ❤️ by BenchToByte._
