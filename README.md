# Agentic Parsing

Companion repository to the CIDR 2027 Paper by Neubauer et al.. 

This repository includes conventional CSV parsers as well as three LLM-based parsing architectures: hybrid parsing, full agentic parsing, and custom parser-code generation.

The architectures are evaluated on CSV Storm, a dataset containing deliberately corrupted CSV files alongside corresponding ground-truth data.
The benchmark evaluates systems under test by comparing their reconstructed outputs against the automatically generated ground truth files.

## Setup

The paper runs used Python 3.12.3.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Commands below assume you are in the repository root with the virtual
environment activated.


## Run the whole Benchmark


Required environment variables and hosting
  - `OPENAI_ENDPOINT`: OpenAI-compatible chat-completions endpoint 
  - `OPENAI_API_KEY`: Key for OpenAI endpoint
  - `OLLAMA_API_BASE`: local Ollama API base. Needs Qwen3.5 0.8B hosted. (see further instructions below, default: http://localhost:11434/v1)

Running the following scripts overwrites the stored paper outputs in ```results/```.

**!WILL INCUR MONETARY COST FROM API CALLS!**

```
bash scripts/run_full_benchmark_on_csvstorm.sh --regenerate --confirm-cost
```

### Just run the classical baselines without LLM-Calls

```
bash scripts/run_classical_baselines_on_csvstorm.sh --regenerate
```

### Run the LLM-SuTs with local models only
Install [Ollama](https://ollama.com/), start `ollama serve` in another terminal,
and download the model:

```bash
ollama pull qwen3.5:0.8b
```

Then

```bash
bash scripts/run_full_benchmark_on_csvstorm.sh --local-only
```

## Access or generate the CSV Storm dataset

(automatically done by --regenerate flag in the above benchmark bash scripts)

Download the prepared CSV Storm dataset:

> <img src="https://huggingface.co/front/assets/huggingface_logo-noborder.svg" alt="Hugging Face" width="20" height="20"> **Dataset download:** [CSV Storm on Hugging Face](https://huggingface.co/datasets/csvstorm/csvstorm)

Alternatively, generate CSV Storm locally:

```bash
.venv/bin/python pollute_main.py \
  --output ./data/csv_storm \
  --polluters csv_storm \
  --combinations \
  --overwrite
```

Each dataset contains polluted input in `csv/`, dialect metadata in
`parameters/`, and the expected output in `ground_truth/<file>/`: a
`manifest.json` plus `primary.csv` and alternative ground truths if the reconstruction is up for interpretation.




## Evaluation

```bash
.venv/bin/python evaluate.py --sut <sut> --dataset csv_storm
```

Omit `--sut` to evaluate every SUT with output for csv_storm. One invocation
calculates strict whole-file accuracy and Pollock's loading success, precision,
recall, F1, and combined scores. It writes:

- per-file results to `results/<sut>/csv_storm/<sut>_results.csv`;
- a dataset summary to `results/evaluation_summary_csv_storm.csv`; and
- cross-SUT results to `results/evaluation_by_file_csv_storm.csv`.

Pollock's combined score is the sum of mean success and the mean precision,
recall, and F1 values for headers, records, and cells. Its maximum is 10.


## Paper results: CSV Storm (CIDR 2027 camera-ready)

### Table 1 — CSVStorm results

| Architecture | System | SuT Success [%] | Pollock Score | Accuracy [%] |
|---|---|---|---|---|
| Hybrid | GPT-5.6 Sol | 100.0 | 9.94 | 84.1 |
| Hybrid | GPT-5.6 Luna | 100.0 | 9.93 | 79.7 |
| Hybrid | GPT-5.4 Mini | 100.0 | 9.82 | 68.1 |
| Hybrid | Qwen3.5 0.8B | 97.1 | 8.15 | 30.4 |
| Full Agentic | GPT-5.6 Sol | 98.6 | 9.57 | 73.9 |
| Full Agentic | GPT-5.6 Luna | 89.9 | 8.67 | 59.4 |
| Full Agentic | GPT-5.4 Mini | 53.6 | 5.21 | 37.7 |
| Full Agentic | Qwen3.5 0.8B | 26.1 | 1.79 | 4.3 |
| Custom Parser Code | GPT-5.6 Sol | 100.0 | 9.82 | 75.4 |
| Custom Parser Code | GPT-5.6 Luna | 98.6 | 9.70 | 59.4 |
| Custom Parser Code | GPT-5.4 Mini | 97.1 | 8.44 | 34.8 |
| Custom Parser Code | Qwen3.5 0.8B | 8.7 | 0.42 | 1.4 |
| Baselines | CleverCSV | 100.0 | 8.67 | 55.1 |
| Baselines | DuckDB Parse* | 100.0 | 9.31 | 43.5 |
| Baselines | DuckDB Auto | 98.6 | 8.21 | 34.8 |
| Baselines | PyCSV | 98.6 | 8.76 | 10.1 |
| Baselines | Pandas* | 98.6 | 8.08 | 34.8 |

\* oracle-assisted parsing. Hybrid = `llm_hybrid_parser_<model>_duckdb`; DuckDB Auto = `duckdbauto_strict`.

### Table 2 — runtime and cost of the hybrid

| Model | Acc. (%) | Time median (s/file) | Time total (s) | Cost median ($/file) | Cost total ($) |
|---|---|---|---|---|---|
| GPT-5.6 Sol | 84.1 | 3.43 | 644.76 | 0.0173 | 3.5763 |
| GPT-5.6 Luna | 79.7 | 6.10 | 964.33 | 0.0050 | 0.8392 |
| GPT-5.4 Mini | 68.1 | 1.85 | 387.23 | 0.0024 | 0.5621 |
| Qwen3.5 0.8B | 30.4 | 0.65 | 454.82 | Local | Local |

Costs are computed from the recorded token counts at the list prices in effect just before July 30, 2026 (USD per 1M input / cached input / output tokens): GPT-5.6 Sol 5.00 / 0.50 / 30.00, GPT-5.6 Luna 1.00 / 0.10 / 6.00, GPT-5.4 Mini 0.75 / 0.075 / 4.50. Model names and prices reflect the time of the paper and may have changed since.

Qwen3.5 0.8B was run on an RTX PRO 6000 Blackwell.


### Reproducing the full evaluation
The outputs behind these numbers are in `results/<sut>/csv_storm/`. From the repository root, the
first command prints every metric per SUT (SuT success, Pollock score, cell/record/header F1,
accuracy, correct/wrong) and rewrites the summary CSVs in `results/`:

```bash
python3 evaluate.py --dataset csv_storm --cached-only   # re-aggregate the stored per-file results
python3 evaluate.py --dataset csv_storm --sut <sut>     # re-evaluate one SUT from its outputs
python3 scripts/make_tables.py                          # print Tables 1 and 2 of the paper
```


## Citation

```bibtex
@inproceedings{neubauer2027agentic,
  author    = {Luisa Neubauer and
               Robin Sternberg and
               Jan Kossmann and
               Mihail Stoian and
               Andreas Zimmerer and
               Dominik Horn and
               Pascal Pfeil and
               Varun Pandey and
               Johannes Th{\"u}rauf and
               Alexander van Renen and
               Andreas Kipf},
  title     = {Agentic Parsing: Reading {CSV} Files the Way Humans Do},
  booktitle = {Proceedings of the 17th Conference on Innovative
               Data Systems Research (CIDR)},
  year      = {2027},
  address   = {Amsterdam, The Netherlands},
  publisher = {www.cidrdb.org}
}
```


## License

MIT, see [LICENSE](LICENSE).
