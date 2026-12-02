# CSV Storm

A benchmark for agentic CSV loading and reconstruction.

CSV Storm generates datasets containing deliberately corrupted CSV files alongside corresponding ground-truth data.
It evaluates systems under test by comparing their reconstructed outputs against the automatically generated ground truth files.

The repository includes conventional CSV parsers as well as three LLM-based parsing architectures.

## Setup

Python 3.12 (the paper's results were produced with Python 3.12.3).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Commands below assume you are in the repository root with the virtual
environment activated.


## Reproducing the paper

All outputs behind the paper are stored in `results/`, so the tables and the
heatmap can be rebuilt without any LLM calls:

```bash
python evaluate.py --dataset csv_storm --cached-only   # re-aggregate stored per-file results
python paper_results/make_tables.py                    # print Tables 1 and 2
python eval/make_heatmap.py                            # write eval/CIDR_plots/error_heatmap.png
```

The classical baselines can be rerun from scratch for free with
`bash scripts/run_classical_baselines_on_csvstorm.sh --regenerate`; rerunning the
LLM systems (below) costs money and will not reproduce their numbers exactly.
See [paper_results/](paper_results/) for the final tables.


## Run the whole Benchmark start to finish


Required environment variables and hosting
  - `OPENAI_ENDPOINT`: OpenAI-compatible chat-completions endpoint 
  - `OPENAI_API_KEY`: Key for OpenAI endpoint
  - `OLLAMA_API_BASE`: local Ollama API base. Needs Qwen3.5 0.8B hosted. (see further instructions below, default: http://localhost:11434/v1)

**!WILL INCUR MONETARY COST FROM API CALLS!**

```
bash scripts/run_full_benchmark_on_csvstorm.sh --regenerate --confirm-cost
```

or to just run the classical baselines without LLM-Calls:

```
bash scripts/run_classical_baselines_on_csvstorm.sh --regenerate
```


## Access or generate the CSV Storm dataset

(automatically done by --regenerate flag in the above benchmark bash scripts)

Download the prepared CSV Storm dataset:

> <img src="https://huggingface.co/front/assets/huggingface_logo-noborder.svg" alt="Hugging Face" width="20" height="20"> **Dataset download:** [CSV Storm on Hugging Face — link to be added](https://huggingface.co/datasets/REPLACE_WITH_ORGANIZATION/REPLACE_WITH_DATASET)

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
`manifest.json` plus `primary.csv` and, where a corruption is ambiguous,
alternative valid interpretations.



## Run the LLM Parsers Locally

Install [Ollama](https://ollama.com/), start `ollama serve` in another terminal,
and download the model:

```bash
ollama pull qwen3.5:0.8b
```

Run both parser architectures on CSV Storm:

```bash
DATASET=csv_storm .venv/bin/python sut/full_llm_loader/custom-bench.py \
  --backend ollama --model qwen3.5:0.8b --overwrite

DATASET=csv_storm .venv/bin/python \
  sut/llm_hybrid_parser/llm-hybrid-bench.py \
  --backend ollama --model qwen3.5:0.8b --overwrite
```

Append `--file file_field_delimiter_0x3B.csv` for a quick smoke test or
`--verbose` to inspect prompts and responses. Use `--api-base` if Ollama is not
available at `http://localhost:11434/v1`.

Evaluate the results:

```bash
.venv/bin/python evaluate.py \
  --sut full_llm_loader_naive_qwen3_5_0_8b --dataset csv_storm
.venv/bin/python evaluate.py \
  --sut llm_hybrid_parser_qwen3_5_0_8b --dataset csv_storm
```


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
Weighted scores use pollution frequencies from a government CSV survey and are
only applicable for set of files used by the original Pollock paper.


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
