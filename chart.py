import time
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

chart_dir = Path(__file__).resolve().parent / "charts"


def save_line(labels: list[str], values: list[float], title: str) -> str:
    chart_dir.mkdir(exist_ok=True)
    path = chart_dir / f"chart-{time.time_ns()}.png"
    figure, axis = plt.subplots(figsize=(8, 4.5))
    axis.plot(labels, values, marker="o")
    axis.set_title(title)
    axis.tick_params(axis="x", rotation=30)
    figure.tight_layout()
    figure.savefig(path)
    plt.close(figure)
    return str(path)
