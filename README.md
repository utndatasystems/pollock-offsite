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
