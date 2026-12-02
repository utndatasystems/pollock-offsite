"""Draw the paper's accuracy heatmap (systems x pollution categories) from results/.

Run from anywhere:  python eval/make_heatmap.py
Writes eval/CIDR_plots/error_heatmap.png.
"""
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from pollution import polluters_stdlib_v1 as v1  # noqa: E402
from pollution import polluters_stdlib_v2 as v2  # noqa: E402

OUTPUT = REPO_ROOT / "eval" / "CIDR_plots" / "error_heatmap.png"

SUTS = [
    ("llm_hybrid_parser_gpt_5_6_sol_duckdb", "Hybrid Parser (GPT-5.6 Sol)"),
    ("full_llm_loader_naive_gpt_5_6_sol", "Full LLM Parser (GPT-5.6 Sol)"),
    ("code_generation_llm_gpt_5_6_sol", "Custom Parser Code (GPT-5.6 Sol)"),
    ("clevercs", "CleverCSV"),
    ("duckdbparse", "DuckDB-Explicit"),
    ("duckdbauto_strict", "DuckDB-Auto"),
    ("pandas", "Pandas"),
    ("pycsv", "PyCSV"),
]

# Column order and labels; keys are the categories set by the polluter decorators.
CATEGORIES = {
    "File Segmentation and Table-Boundary": "File Segmentation\n& Boundaries",
    "Header and Schema-Layout": "Header & Schema\nLayout",
    "Dialect and Lexical-Syntax": "Dialect & Lexical\nSyntax",
    "Record-Shape and Alignment": "Record Shape\n& Alignment",
    "Value & Semantic Interpretation": "Value & Semantic\nInterpretation",
    "Operational Scale Stressor": "Operational Scale\nStressors",
    "Combination": "Combination",
}

# Generated filename prefix -> polluter that produced it (or the category itself).
FILENAME_ROUTES = (
    (r"^combo__", "Combination"),
    (r"^file_no_payload", v1.changeDimension),
    (r"^file_(no|double)_trailing_newline", v1.changeRowRecordDelimiter),
    (r"^file_no_header", v1.removeHeader),
    (r"^file_(header_only|one_data_row)", v1.changeNumberRows),
    (r"^file_num_rows", v1.changeNumberRows),
    (r"^file_num_columns", v1.changeNumberColumns),
    (r"^file_header_multirow", v1.expandColumnHeader),
    (r"^file_preamble", v1.addPreamble),
    (r"^file_field_delimiter", v1.changeFieldDelimiter),
    (r"^file_quotation_char", v1.changeQuotationChar),
    (r"^file_escape_char", v1.changeEscapeCharacter),
    (r"^file_record_delimiter", v1.changeRecordDelimiter),
    (r"^row_quotation_mark", v1.changeRowQuotationMark),
    (r"^file_duplicate_header_as_data", v2.duplicateHeaderIntoRows),
    (r"^file_commented_row", v2.commentRow),
    (r"^file_more_columns", v2.moreColumns),
    (r"^file_less_columns_deleted_value", v2.lessColumnsDeletedValues),
    (r"^file_mixed_delimiters", v2.mixedDelimiters),
    (r"^file_multiline_header", v2.multilineHeader),
    (r"^file_superheader", v2.superheader),
    (r"^file_move_header", v2.moveHeaderRow),
    (r"^file_footnote", v2.addFootnote),
    (r"^file_extremely_long_field", v2.extremelyLongFields),
    (r"^file_unescaped", v2.unescapedMultiLineString),
    (r"^file_double_escaping", v2.doubleEscaping),
    (r"^file_unquoted_lists", v2.unquotedList),
    (r"^file_whitespace_delimiter_cells", v2.tableToWhitespaceFormattedTable),
    (r"^file_excel_autoformat", v2.excelExportAutoformat),
    (r"^file_excel_formulas", v2.spreadsheetFormulasInCSV),
    (r"^file_type_ambiguity", v2.typeAmbiguity),
    (r"^file_embedded_json", v2.embeddedJSON),
    (r"^file_embedded_csv", v2.embeddedCSV),
    (r"^file_mixed_time_formats", v2.mixedTimeformats),
    (r"^file_different_null_values", v2.differentNullValues),
)


def category(filename: str) -> str:
    for pattern, polluter in FILENAME_ROUTES:
        if re.match(pattern, filename):
            return polluter if isinstance(polluter, str) else polluter.pollution_category
    raise ValueError(f"No pollution category for {filename}")


def accuracy_by_category() -> pd.DataFrame:
    frames = []
    for sut, label in SUTS:
        results = pd.read_csv(REPO_ROOT / "results" / sut / "csv_storm" / f"{sut}_results.csv")
        # source.csv is the unpolluted control, not a pollution.
        results = results.loc[results["file"] != "source.csv"]
        frames.append(pd.DataFrame({
            "sut": label,
            "category": results["file"].map(category),
            "correct": results[f"{sut}_correct"],
        }))
    scores = pd.concat(frames).groupby(["sut", "category"])["correct"].mean().mul(100).unstack()
    return scores.reindex(index=[label for _, label in SUTS], columns=list(CATEGORIES))


def plot(scores: pd.DataFrame) -> None:
    # Shared paper figure theme.
    plt.rcParams.update({
        "figure.dpi": 150,
        "savefig.bbox": "tight",
        "font.family": "serif",
        "font.size": 9,
        "axes.labelsize": 9,
        "axes.edgecolor": "#A7ADB4",
        "axes.linewidth": 0.7,
        "xtick.labelsize": 8,
        "ytick.labelsize": 8,
        "text.color": "#252A30",
        "axes.labelcolor": "#252A30",
        "xtick.color": "#252A30",
        "ytick.color": "#252A30",
    })
    cmap = LinearSegmentedColormap.from_list(
        "paper_reddish", ["#05051a", "#3b1f46", "#a61c5b", "#ef4444", "#f6c9ad", "#fff1e6"]
    )
    n_rows, n_cols = scores.shape
    fig, ax = plt.subplots(figsize=(max(17.5, 2.45 * n_cols), 0.4 * n_rows + 1.0))
    im = ax.imshow(scores.to_numpy(dtype=float), cmap=cmap, aspect="auto", vmin=0, vmax=100)

    ax.set_xticks(np.arange(n_cols))
    ax.set_xticklabels([CATEGORIES[c] for c in scores.columns], ha="center", fontsize=12.5)
    ax.set_yticks(np.arange(n_rows))
    ax.set_yticklabels(scores.index, fontsize=12.5)
    ax.tick_params(axis="x", pad=8)

    # White lines between cells.
    ax.set_xticks(np.arange(-0.5, n_cols, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, n_rows, 1), minor=True)
    ax.grid(which="minor", color="white", linestyle="-", linewidth=1)
    ax.tick_params(which="minor", bottom=False, left=False)
    for spine in ax.spines.values():
        spine.set_visible(False)

    for (row, col), value in np.ndenumerate(scores.to_numpy(dtype=float)):
        ax.text(col, row, f"{value:.1f}", ha="center", va="center", fontsize=13,
                color="black" if value >= 65 else "white")

    cbar = fig.colorbar(im, ax=ax, fraction=0.02, pad=0.012)
    cbar.set_label("Accuracy (%)", fontsize=12.5)

    plt.tight_layout()
    fig.subplots_adjust(bottom=0.12)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUTPUT, dpi=300)
    print(f"Wrote {OUTPUT.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    scores = accuracy_by_category()
    print(scores.round(1).to_string())
    plot(scores)
