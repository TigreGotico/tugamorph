"""Draw benchmarks.png from benchmarks/results/*.json. Run from the repository root."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from benchmarks.report import FIGURE, figure_data, read_results  # noqa: E402
from plot_style import save  # noqa: E402


def draw(fig, theme, data):
    ax = fig.subplots()
    systems, datasets = data["systems"], data["datasets"]
    height = 0.8 / len(systems)
    for i, system in enumerate(systems):
        ys = [j + (i - (len(systems) - 1) / 2) * height for j in range(len(datasets))]
        ax.barh(ys, [data["accuracy"][d][i] for d in datasets], height=height,
                color=theme["series"][i], label=system)
    ax.set_yticks(range(len(datasets)), datasets)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("Lemma accuracy on content words (%)")
    ax.legend(ncols=3, loc="lower left", bbox_to_anchor=(0, 1.0))


if __name__ == "__main__":
    save(FIGURE, draw, figure_data(read_results()), height=7.0)
