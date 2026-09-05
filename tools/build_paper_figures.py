#!/usr/bin/env python3
"""Build the exact paper-facing figure set from released analysis outputs."""

from __future__ import annotations

import shutil
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / "paper_figures"
PRIMARY = DESTINATION / "primary"
SECONDARY = DESTINATION / "secondary"

BLUE = "#2a7f9e"
ORANGE = "#d97732"
RED = "#b23a48"
GREEN = "#477a63"
GRAY = "#666666"
LIGHT_GRAY = "#d7d7d7"


DIRECT_FIGURES = {
    "primary/erp_crossfit_stability.png": "outputs/erp/figures/01_erp_crossfit_stability.png",
    "primary/erp_pooling.png": "supporting_same_profile/outputs/erp/figures/08_pooling.png",
    "primary/erp_desynchronization.png": "supporting_same_profile/outputs/erp/figures/09_desync_curve.png",
    "primary/spr_clipped_family.png": "outputs/spr/figures/01_spr_family_crossfit_distribution.png",
    "primary/erp_identifiability.png": "outputs/phase3/figures/03_reliability_identifiability.png",
    "primary/erp_rectified_resolution_ladder.png": "outputs/phase3/figures/01_resolution_ladder_crossfit.png",
    "secondary/erp_unrectified_resolution_ladder.png": "secondary_sensitivities/outputs/erp/figures/01_resolution_ladder_crossfit.png",
    "figure_5_spr_geometry_null.png": "outputs/spr/figures/02_spr_location_concentration_null.png",
}


def style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10.5,
            "axes.titlesize": 12.5,
            "axes.labelsize": 11,
            "xtick.labelsize": 9.5,
            "ytick.labelsize": 9.5,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.facecolor": "white",
        }
    )


def errorbar_x(ax, y, estimate, low, high, *, color, marker="o") -> None:
    ax.errorbar(
        estimate,
        y,
        xerr=np.array([[estimate - low], [high - estimate]]),
        fmt=marker,
        color=color,
        ecolor=color,
        markersize=7,
        elinewidth=2,
        capsize=4,
        markeredgecolor="white",
        markeredgewidth=0.8,
        zorder=3,
    )


def copy_direct_figures() -> None:
    for destination_name, source_name in DIRECT_FIGURES.items():
        source = ROOT / source_name
        destination = DESTINATION / destination_name
        if not source.is_file():
            raise FileNotFoundError(f"Required figure source is absent: {source}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)


def build_spr_signed_figure() -> None:
    details = pd.read_csv(
        ROOT
        / "secondary_sensitivities"
        / "outputs"
        / "spr"
        / "spr_signed_safe_crossfit_results.csv"
    )
    specs = (
        details.groupby(
            ["rt_transform", "timing_operator", "localization_operator"],
            as_index=False,
        )["symmetric_signed_r"]
        .median()
        .rename(
            columns={
                "localization_operator": "allocation_operator",
                "symmetric_signed_r": "median_r",
            }
        )
        .sort_values(
            ["rt_transform", "timing_operator", "allocation_operator"],
            ascending=[True, True, True],
        )
        .reset_index(drop=True)
    )
    summary = pd.read_csv(
        ROOT
        / "secondary_sensitivities"
        / "outputs"
        / "spr"
        / "spr_secondary_sensitivity_summary.csv"
    )
    locked = pd.read_csv(ROOT / "outputs" / "spr" / "spr_crossfit_family_summary.csv")
    signed = summary.loc[summary["analysis"] == "signed_safe"].iloc[0]
    inactive = summary.loc[summary["analysis"] == "no_clipping_subset"].iloc[0]
    locked_row = locked.iloc[0]

    display_operator = {
        "signed_lag_trend": "signed lag trend",
        "signed_peak_lag": "signed peak lag",
        "signed_late_minus_early_allocation": "signed late-minus-early allocation",
        "signed_endpoint_contrast": "signed endpoint contrast",
    }
    multiply = "\N{MULTIPLICATION SIGN}"
    specs["label"] = specs.apply(
        lambda row: (
            f"{row.rt_transform.title()}: {display_operator[row.timing_operator]} {multiply}\n"
            f"{display_operator[row.allocation_operator]}"
        ),
        axis=1,
    )

    fig, (ax_a, ax_b) = plt.subplots(
        1,
        2,
        figsize=(14.2, 7.1),
        gridspec_kw={"width_ratios": [1.05, 1.0], "wspace": 0.46},
    )
    y = np.arange(len(specs))[::-1]
    colors = [BLUE if value == "log" else ORANGE for value in specs["rt_transform"]]
    ax_a.scatter(specs["median_r"], y, s=70, c=colors, edgecolor="white", linewidth=0.8, zorder=3)
    for x, yy in zip(specs["median_r"], y):
        ax_a.text(x + 0.018, yy, f"{x:.3f}", va="center", fontsize=9.2)
    family_median = float(signed["median_signed_r"])
    ax_a.axvline(family_median, color=RED, linestyle="--", linewidth=1.7, zorder=1)
    ax_a.text(
        family_median + 0.012,
        len(specs) - 0.3,
        f"Signed-family median  r = {family_median:.3f}",
        color=RED,
        fontsize=9.5,
        va="top",
    )
    ax_a.axvline(0, color=GRAY, linewidth=0.8)
    ax_a.set_yticks(y, specs["label"])
    ax_a.set_xlim(-0.02, 0.80)
    ax_a.set_xlabel("Median predicted-direction-aligned correlation")
    ax_a.set_title("A   Signed-safe specification results", loc="left", fontweight="bold")
    ax_a.grid(axis="x", color=LIGHT_GRAY, linewidth=0.7, alpha=0.75)
    ax_a.scatter([], [], s=60, color=BLUE, label="Log reading time")
    ax_a.scatter([], [], s=60, color=ORANGE, label="Raw reading time")
    ax_a.legend(frameon=False, loc="lower right", fontsize=9)

    surfaces = [
        (
            "Clipped concentration",
            float(locked_row["median_symmetric_signed_r"]),
            float(locked_row["bootstrap_ci_low_signed_r"]),
            float(locked_row["bootstrap_ci_high_signed_r"]),
            BLUE,
            "o",
            "n = 96; p = .0162; direction = 88.88%",
        ),
        (
            "Signed temporal allocation",
            float(signed["median_signed_r"]),
            float(signed["bootstrap_ci_low_signed_r"]),
            float(signed["bootstrap_ci_high_signed_r"]),
            RED,
            "D",
            "n = 96; p = .0002; direction = 100%",
        ),
        (
            "Clipping-inactive concentration",
            float(inactive["median_signed_r"]),
            float(inactive["bootstrap_ci_low_signed_r"]),
            float(inactive["bootstrap_ci_high_signed_r"]),
            GREEN,
            "s",
            "n = 31\N{EN DASH}33; p = .0002; direction = 94.24%",
        ),
    ]
    yb = np.arange(len(surfaces))[::-1]
    for yy, row in zip(yb, surfaces):
        label, estimate, low, high, color, marker, annotation = row
        errorbar_x(ax_b, yy, estimate, low, high, color=color, marker=marker)
        ax_b.text(estimate, yy + 0.18, f"r = {estimate:.3f}", ha="center", fontsize=9.2)
        ax_b.text(-0.085, yy - 0.24, annotation, ha="left", va="top", fontsize=8.8, color=GRAY)
    ax_b.axvline(0, color=GRAY, linewidth=0.9)
    ax_b.set_yticks(yb, [row[0] for row in surfaces])
    ax_b.set_xlim(-0.10, 0.68)
    ax_b.set_ylim(-0.55, 2.55)
    ax_b.set_xlabel("Family median correlation with 95% interval")
    ax_b.set_title("B   Distinct behavioral measurement surfaces", loc="left", fontweight="bold")
    ax_b.grid(axis="x", color=LIGHT_GRAY, linewidth=0.7, alpha=0.75)
    ax_b.text(
        0.0,
        -0.18,
        "Different operator families; points are not interchangeable estimates of one effect.",
        transform=ax_b.transAxes,
        fontsize=8.7,
        color=GRAY,
        va="top",
    )
    fig.savefig(SECONDARY / "spr_signed_allocation_and_surface_comparison.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def build_erp_focal_figure() -> None:
    rectified = pd.read_csv(
        ROOT / "outputs" / "phase3" / "erp_phase3_resolution_summary.csv",
        dtype={"resolution": str},
    ).set_index("resolution")
    unrectified = pd.read_csv(
        ROOT
        / "secondary_sensitivities"
        / "outputs"
        / "erp"
        / "erp_unrectified_resolution_summary.csv",
        dtype={"resolution": str},
    ).set_index("resolution")
    rectified_contrast = pd.read_csv(
        ROOT / "outputs" / "phase3" / "erp_phase3_frozen_contrast_summary.csv"
    ).iloc[0]
    unrectified_contrast = pd.read_csv(
        ROOT
        / "secondary_sensitivities"
        / "outputs"
        / "erp"
        / "erp_unrectified_frozen_contrast_summary.csv"
    ).iloc[0]

    fig, (ax_a, ax_b) = plt.subplots(
        1,
        2,
        figsize=(13.6, 6.0),
        gridspec_kw={"width_ratios": [1.1, 0.9], "wspace": 0.42},
    )
    estimates = [
        ("Rectified native", rectified.loc["native"], BLUE, "o"),
        ("Rectified three-bin", rectified.loc["3"], BLUE, "s"),
        ("Unrectified native", unrectified.loc["native"], ORANGE, "o"),
        ("Unrectified three-bin", unrectified.loc["3"], ORANGE, "s"),
    ]
    ya = np.arange(len(estimates))[::-1]
    for yy, (label, row, color, marker) in zip(ya, estimates):
        estimate = float(row["symmetric_pearson_r"])
        errorbar_x(
            ax_a,
            yy,
            estimate,
            float(row["bootstrap_ci_low_r"]),
            float(row["bootstrap_ci_high_r"]),
            color=color,
            marker=marker,
        )
        ax_a.text(estimate + 0.015, yy + 0.16, f"r = {estimate:.3f}", fontsize=9.2)
    ax_a.axvline(0, color=GRAY, linewidth=0.9)
    ax_a.set_yticks(ya, [item[0] for item in estimates])
    ax_a.set_xlim(-0.02, 0.66)
    ax_a.set_xlabel("Symmetric cross-fit Pearson correlation with 95% interval")
    ax_a.set_title("A   Recovery at native and three-bin resolution", loc="left", fontweight="bold")
    ax_a.grid(axis="x", color=LIGHT_GRAY, linewidth=0.7, alpha=0.75)

    contrasts = [
        (
            "Rectified",
            float(rectified_contrast["estimate"]),
            float(rectified_contrast["bootstrap_ci_low"]),
            float(rectified_contrast["bootstrap_ci_high"]),
            BLUE,
            "o",
        ),
        (
            "Unrectified",
            float(unrectified_contrast["estimate"]),
            float(unrectified_contrast["bootstrap_ci_low"]),
            float(unrectified_contrast["bootstrap_ci_high"]),
            ORANGE,
            "s",
        ),
    ]
    yb = np.arange(len(contrasts))[::-1]
    for yy, (label, estimate, low, high, color, marker) in zip(yb, contrasts):
        errorbar_x(ax_b, yy, estimate, low, high, color=color, marker=marker)
        ax_b.text(estimate, yy + 0.18, f"\N{GREEK CAPITAL LETTER DELTA}z = {estimate:.4f}", ha="center", fontsize=9.2)
    ax_b.axvline(0, color=GRAY, linewidth=1.2)
    ax_b.axvspan(0, 0.25, color=GREEN, alpha=0.06, zorder=0)
    ax_b.text(0.13, 1.35, "Frozen prediction:\nnative > three-bin", ha="center", va="bottom", fontsize=9.2, color=GREEN)
    ax_b.set_yticks(yb, [item[0] for item in contrasts])
    ax_b.set_ylim(-0.55, 1.6)
    ax_b.set_xlim(-0.25, 0.25)
    ax_b.set_xlabel("Native-minus-three-bin Fisher-z contrast (95% interval)")
    ax_b.set_title("B   Paired focal contrasts", loc="left", fontweight="bold")
    ax_b.grid(axis="x", color=LIGHT_GRAY, linewidth=0.7, alpha=0.75)
    fig.savefig(SECONDARY / "erp_native_vs_three_bin_focal.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def build_operator_heatmap() -> None:
    data = pd.read_csv(ROOT / "outputs" / "phase3" / "erp_phase3_operator_family_results.csv")
    data = data.loc[data["phase3_family_role"] == "eligible_family"].copy()
    order = ["native", "20", "10", "5", "3", "2"]
    data["resolution"] = data["resolution"].astype(str)
    timing_names = {
        "peak_latency": "Peak latency",
        "peak_latency_smoothed": "Smoothed peak latency",
        "fractional_area_latency_50": "Fractional-area latency",
        "temporal_centroid": "Temporal centroid",
    }
    localization_names = {
        "late_minus_early_mean": "Late-minus-early mean",
        "late_minus_early_peak": "Late-minus-early peak",
        "early_proportion": "Early proportion",
        "localization_centroid": "Localization centroid",
    }
    multiply = "\N{MULTIPLICATION SIGN}"
    data["pair"] = data.apply(
        lambda row: f"{timing_names[row.timing_metric]} {multiply} {localization_names[row.localization_metric]}",
        axis=1,
    )
    pair_order = list(dict.fromkeys(data["pair"].tolist()))
    matrix = (
        data.pivot(index="pair", columns="resolution", values="symmetric_signed_r")
        .reindex(index=pair_order, columns=order)
        .to_numpy()
    )
    fig, ax = plt.subplots(figsize=(12.4, 8.8))
    image = ax.imshow(matrix, aspect="auto", cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(np.arange(len(order)), order)
    ax.set_yticks(np.arange(len(pair_order)), pair_order)
    ax.set_xlabel("Resolution")
    ax.set_title("Predicted-direction survival across the eligible ERP operator family", pad=12)
    colorbar = fig.colorbar(image, ax=ax, shrink=0.82, pad=0.03)
    colorbar.set_label("Symmetric aligned Pearson r")
    ax.tick_params(axis="y", labelsize=8.8)
    fig.subplots_adjust(left=0.40, right=0.91, top=0.91, bottom=0.10)
    fig.savefig(DESTINATION / "appendix_phase3_operator_heatmap.png", dpi=180)
    plt.close(fig)


def write_source_map() -> None:
    rows = [
        {"paper_figure": destination, "source": source, "assembly": "exact file copy"}
        for destination, source in DIRECT_FIGURES.items()
    ]
    rows.extend(
        [
            {
                "paper_figure": "secondary/spr_signed_allocation_and_surface_comparison.png",
                "source": "secondary_sensitivities/outputs/spr/spr_signed_safe_crossfit_results.csv | secondary_sensitivities/outputs/spr/spr_secondary_sensitivity_summary.csv | outputs/spr/spr_crossfit_family_summary.csv",
                "assembly": "CSV-driven composite",
            },
            {
                "paper_figure": "secondary/erp_native_vs_three_bin_focal.png",
                "source": "outputs/phase3/erp_phase3_resolution_summary.csv | outputs/phase3/erp_phase3_frozen_contrast_summary.csv | secondary_sensitivities/outputs/erp/erp_unrectified_resolution_summary.csv | secondary_sensitivities/outputs/erp/erp_unrectified_frozen_contrast_summary.csv",
                "assembly": "CSV-driven composite",
            },
            {
                "paper_figure": "appendix_phase3_operator_heatmap.png",
                "source": "outputs/phase3/erp_phase3_operator_family_results.csv",
                "assembly": "CSV-driven heatmap",
            },
        ]
    )
    pd.DataFrame(rows).sort_values("paper_figure").to_csv(
        DESTINATION / "figure_source_map.csv", index=False
    )


def main() -> None:
    PRIMARY.mkdir(parents=True, exist_ok=True)
    SECONDARY.mkdir(parents=True, exist_ok=True)
    style()
    copy_direct_figures()
    build_spr_signed_figure()
    build_erp_focal_figure()
    build_operator_heatmap()
    write_source_map()
    print(f"Built {len(DIRECT_FIGURES) + 3} paper figures in {DESTINATION}")


if __name__ == "__main__":
    main()
