"""Unified strict and Pollock-style evaluator."""

from __future__ import annotations

import argparse
import os
import traceback
import warnings
from typing import Iterable

import pandas as pd
from dotenv import load_dotenv
from pqdm.processes import pqdm

import pollution.metrics as metrics
from sut.utils import print


POLLOCK_MEASURES = (
    "success",
    "header_precision",
    "header_recall",
    "header_f1",
    "record_precision",
    "record_recall",
    "record_f1",
    "cell_precision",
    "cell_recall",
    "cell_f1",
)
SIMILARITY_MEASURES = POLLOCK_MEASURES[1:]


def result_suffix(origin_csv: str | None, row_order_invariant: bool) -> str:
    return ("_incl_origin" if origin_csv is not None else "") + (
        "" if row_order_invariant else "_no_row_order_invariance"
    )


def _empty_result(filename: str, sut: str) -> dict:
    result = {
        "file": filename,
        f"{sut}_metric_ground_truth": None,
        f"{sut}_strict_ground_truth": None,
        f"{sut}_matched_ground_truth": None,
        f"{sut}_correct": 0,
        f"{sut}_wrong": 1,
        f"{sut}_evaluation_error": None,
    }
    result.update({f"{sut}_{measure}": 0.0 for measure in POLLOCK_MEASURES})
    return result


def evaluate_single_file(
    filename: str,
    dataset: str,
    sut: str,
    verbose: bool = False,
    n_jobs: int = 1,
    origin_csv: str | None = None,
    row_order_invariant: bool = True,
    nrows: int | None = None,
    result_root: str = "./results",
) -> dict:
    """Calculate soft Pollock metrics and strict correctness for one output."""
    manifest_path = f"data/{dataset}/ground_truth/{filename}/manifest.json"
    loaded_path = os.path.join(
        result_root, sut, dataset, "loading", f"{filename}_converted.csv"
    )
    result = _empty_result(filename, sut)

    if verbose:
        print(f"'{filename}'")
    if not os.path.exists(loaded_path):
        result[f"{sut}_evaluation_error"] = "missing_output"
        return result

    errors = []
    try:
        success = int(metrics.successful_csv(loaded_path))
        result[f"{sut}_success"] = success
        if success:
            values, metric_ground_truth = metrics.best_ground_truth_measures(
                manifest_path, loaded_path, n_jobs=n_jobs, nrows=nrows
            )
        else:
            values = (0.0,) * len(SIMILARITY_MEASURES)
            metric_ground_truth = None

        for measure, value in zip(SIMILARITY_MEASURES, values):
            result[f"{sut}_{measure}"] = value
        result[f"{sut}_metric_ground_truth"] = metric_ground_truth
    except Exception:
        errors.append("pollock_metrics: " + traceback.format_exc().strip())

    try:
        correct, strict_ground_truth = metrics.compare_ground_truths(
            manifest_path,
            loaded_path,
            n_jobs=n_jobs,
            origin_csv=origin_csv,
            row_order_invariant=row_order_invariant,
            nrows=nrows,
        )

        result[f"{sut}_correct"] = int(correct)
        result[f"{sut}_wrong"] = int(not correct)
        result[f"{sut}_strict_ground_truth"] = strict_ground_truth
        # Backwards-compatible alias used by existing strict-result consumers.
        result[f"{sut}_matched_ground_truth"] = strict_ground_truth
    except Exception:
        errors.append("strict_metrics: " + traceback.format_exc().strip())

    if errors:
        result[f"{sut}_evaluation_error"] = "\n".join(errors)
        if not verbose:
            print(f"Evaluation error on file: {filename}")
    return result


def evaluate_files(
    files: Iterable[str],
    dataset: str,
    sut: str,
    result_file: str,
    verbose: bool = False,
    n_jobs: int = 1,
    origin_csv: str | None = None,
    row_order_invariant: bool = True,
    nrows: int | None = None,
    result_root: str = "./results",
) -> pd.DataFrame:
    """Evaluate files once and write the combined per-file result table."""
    files = list(files)
    effective_jobs = max(1, min(int(n_jobs), os.cpu_count() or 1))
    common = {
        "dataset": dataset,
        "sut": sut,
        "verbose": verbose,
        "origin_csv": origin_csv,
        "row_order_invariant": row_order_invariant,
        "nrows": nrows,
        "result_root": result_root,
    }

    if effective_jobs == 1:
        rows = []
        for index, filename in enumerate(files):
            if index % max(1, len(files) // 10) == 0:
                print(f"  {index}/{len(files)} files...")
            rows.append(evaluate_single_file(filename=filename, n_jobs=1, **common))
        print(f"  {len(files)}/{len(files)} files done.")
    else:
        small = [
            filename
            for filename in files
            if os.path.getsize(f"data/{dataset}/csv/{filename}") < 500 * 1024
        ]
        small_set = set(small)
        large = [filename for filename in files if filename not in small_set]
        arguments = [
            {"filename": filename, "n_jobs": 1, **common} for filename in small
        ]
        with warnings.catch_warnings():
            warnings.filterwarnings(
                "ignore", message=r"This process .* is multi-threaded"
            )
            rows = pqdm(
                arguments,
                evaluate_single_file,
                n_jobs=effective_jobs,
                argument_type="kwargs",
            )

        for index, filename in enumerate(large, 1):
            print(f"  [{index}/{len(large)} large files] {filename}")
            rows.append(
                evaluate_single_file(
                    filename=filename, n_jobs=effective_jobs, **common
                )
            )

    frame = pd.DataFrame(rows)
    frame.to_csv(result_file, index=False)
    return frame


def aggregate_system(frame: pd.DataFrame, sut: str) -> dict:
    """Aggregate one SUT's combined per-file results."""
    aggregate = {
        measure: float(frame[f"{sut}_{measure}"].mean())
        for measure in POLLOCK_MEASURES
    }
    aggregate["pollock_simple"] = sum(aggregate[m] for m in POLLOCK_MEASURES)
    aggregate["correct"] = int(frame[f"{sut}_correct"].sum())
    aggregate["wrong"] = int(frame[f"{sut}_wrong"].sum())
    aggregate["accuracy"] = (
        aggregate["correct"] / len(frame) if len(frame) else 0.0
    )

    aggregate["score"] = aggregate["correct"]
    return aggregate

load_dotenv()

SUT_ORDER = ["clevercs", "pandas", "duckdbparse", "duckdbauto_strict", "pycsv"]


def _systems(result_root: str, dataset: str) -> list[str]:
    if not os.path.isdir(result_root):
        return []
    return [
        sut
        for sut in next(os.walk(result_root))[1]
        if sut != "archives"
        and not sut.startswith("_")
        and os.path.isdir(os.path.join(result_root, sut, dataset, "loading"))
    ]


def _compatible(frame: pd.DataFrame, sut: str) -> bool:
    required = {
        f"{sut}_correct",
        f"{sut}_wrong",
        *(f"{sut}_{measure}" for measure in POLLOCK_MEASURES),
    }
    return required.issubset(frame.columns)


def main(default_dataset: str = "csv_storm") -> None:
    parser = argparse.ArgumentParser(
        description="Calculate Pollock similarity metrics and strict accuracy together."
    )
    parser.add_argument("--sut", default=None)
    parser.add_argument("--dataset", default=default_dataset)
    parser.add_argument("--result", default="./results")
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--njobs", default=100, type=int)
    parser.add_argument("--origin-csv", default=None)
    parser.add_argument("--nrows", type=int, default=None)
    parser.add_argument("--use-origin-csv", action="store_true", default=False)
    parser.add_argument(
        "--no-row-order-invariant",
        dest="row_order_invariant",
        action="store_false",
        default=True,
    )
    parser.add_argument(
        "--cached-only",
        action="store_true",
        default=False,
        help="Aggregate existing combined result files without recomputing.",
    )
    args = parser.parse_args()

    if args.nrows is not None and args.nrows < 0:
        parser.error("--nrows must be non-negative or omitted")

    origin_csv = args.origin_csv
    if origin_csv is None and args.use_origin_csv:
        for candidate in (
            f"data/{args.dataset}/csv/source.csv",
            f"data/{args.dataset}/source.csv",
        ):
            if os.path.exists(candidate):
                origin_csv = candidate
                break

    systems = _systems(args.result, args.dataset)
    if args.sut is not None and args.sut not in systems:
        parser.error(
            f"no loading results found for SUT {args.sut!r} "
            f"and dataset {args.dataset!r}"
        )
    selected_systems = systems if args.sut is None else [args.sut]
    files = sorted(
        filename
        for filename in os.listdir(f"data/{args.dataset}/csv")
        if filename.endswith(".csv")
    )
    suffix = result_suffix(origin_csv, args.row_order_invariant)
    aggregate_rows = []
    system_frames = []

    for sut in systems:
        result_file = os.path.join(
            args.result, sut, args.dataset, f"{sut}_results{suffix}.csv"
        )
        if not args.cached_only and sut in selected_systems:
            position = selected_systems.index(sut) + 1
            print(f"\n[{position}/{len(selected_systems)}] Evaluating {sut}...")
            frame = evaluate_files(
                files,
                args.dataset,
                sut,
                result_file,
                verbose=args.verbose,
                n_jobs=args.njobs,
                origin_csv=origin_csv,
                row_order_invariant=args.row_order_invariant,
                nrows=args.nrows,
                result_root=args.result,
            )
        elif os.path.exists(result_file):
            frame = pd.read_csv(result_file)
        else:
            continue

        if not _compatible(frame, sut):
            print(
                f"Skipping {sut}: cached results do not contain unified metrics. "
                f"Rerun evaluate.py --dataset {args.dataset} --sut {sut}."
            )
            continue
        aggregate_rows.append(
            {"sut": sut, **aggregate_system(frame, sut)}
        )
        system_frames.append(frame.set_index("file"))

    if not aggregate_rows:
        print("No compatible result files found.")
        return

    aggregate = pd.DataFrame(aggregate_rows).set_index("sut")
    base = pd.DataFrame({"file": files}).set_index("file")
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=pd.errors.PerformanceWarning)
        global_frame = pd.concat([base] + system_frames, axis=1).copy()

    ordered = [sut for sut in SUT_ORDER if sut in aggregate.index]
    ordered.extend(sut for sut in aggregate.index if sut not in SUT_ORDER)
    display_columns = [
        "success", "pollock_simple", "cell_f1", "record_f1",
        "header_f1", "accuracy", "correct", "wrong",
    ]
    print(
        "\n",
        aggregate.loc[ordered, display_columns].sort_values(
            "accuracy", ascending=False
        ).to_string(),
    )

    global_frame.to_csv(
        os.path.join(args.result, f"evaluation_by_file_{args.dataset}{suffix}.csv")
    )
    aggregate.to_csv(
        os.path.join(args.result, f"evaluation_summary_{args.dataset}{suffix}.csv")
    )


if __name__ == "__main__":
    main()
