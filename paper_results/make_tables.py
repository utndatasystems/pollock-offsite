"""Print Tables 1 and 2 of the paper from the stored CSV Storm results.

Run from anywhere:  python paper_results/make_tables.py
"""
from pathlib import Path

import pandas as pd

RESULTS = Path(__file__).resolve().parents[1] / "results"

MODELS = [
    ("gpt_5_6_sol", "GPT-5.6 Sol"),
    ("gpt_5_6_luna", "GPT-5.6 Luna"),
    ("gpt_5_4_mini", "GPT-5.4 Mini"),
    ("qwen3_5_0_8b", "Qwen3.5 0.8B"),
]
LOCAL_MODELS = {"qwen3_5_0_8b"}

ARCHITECTURES = [
    ("Hybrid", "llm_hybrid_parser_{}_duckdb"),
    ("Full Agentic", "full_llm_loader_naive_{}"),
    ("Custom Parser Code", "code_generation_llm_{}"),
]
BASELINES = [
    ("clevercs", "CleverCSV"),
    ("duckdbparse", "DuckDB Parse*"),
    ("duckdbauto_strict", "DuckDB Auto"),
    ("pycsv", "PyCSV"),
    ("pandas", "Pandas*"),
]


def markdown_table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join(lines)


def table1(summary: pd.DataFrame) -> str:
    def row(architecture, sut, label):
        s = summary.loc[sut]
        return [
            architecture,
            label,
            f"{100 * s['success']:.1f}",
            f"{s['pollock_simple']:.2f}",
            f"{100 * s['accuracy']:.1f}",
        ]

    rows = [
        row(architecture, pattern.format(slug), label)
        for architecture, pattern in ARCHITECTURES
        for slug, label in MODELS
    ]
    rows += [row("Baselines", sut, label) for sut, label in BASELINES]
    header = ["Architecture", "System", "SuT Success [%]", "Pollock Score", "Accuracy [%]"]
    return markdown_table(header, rows)


def table2(summary: pd.DataFrame) -> str:
    rows = []
    for slug, label in MODELS:
        sut = f"llm_hybrid_parser_{slug}_duckdb"
        times = pd.read_csv(RESULTS / sut / "csv_storm" / f"{sut}_time.csv")
        if slug in LOCAL_MODELS:
            cost_median = cost_total = "Local"
        else:
            cost = times["estimated_api_cost_usd_0"]
            cost_median, cost_total = f"{cost.median():.4f}", f"{cost.sum():.4f}"
        rows.append([
            label,
            f"{100 * summary.loc[sut, 'accuracy']:.1f}",
            f"{times['time_0'].median():.2f}",
            f"{times['time_0'].sum():.2f}",
            cost_median,
            cost_total,
        ])
    header = [
        "Model", "Acc. (%)", "Time median (s/file)", "Time total (s)",
        "Cost median ($/file)", "Cost total ($)",
    ]
    return markdown_table(header, rows)


def main():
    summary = pd.read_csv(RESULTS / "evaluation_summary_csv_storm.csv").set_index("sut")
    print("### Table 1 — CSVStorm results\n")
    print(table1(summary))
    print("\n\\* oracle-assisted parsing.\n")
    print("### Table 2 — runtime and cost of the hybrid\n")
    print(table2(summary))


if __name__ == "__main__":
    main()
