from __future__ import annotations

import json
from typing import List, Optional, Sequence, Tuple

from strands import tool


@tool(name="chart_render")
def chart_render(
    timeseries: Optional[Sequence[Tuple[int, float]]] = None,
    labels: Optional[List[str]] = None,
    values: Optional[List[float]] = None,
    chart_type: str = "line",
    title: str = "Crypto Price",
    dataset_label: str = "Price",
    color: str = "rgba(75, 192, 192, 0.7)",
    y_axis_label: Optional[str] = "Price (USD)",
    date_format: str = "medium",
    fill: bool = False,
    width_px: int = 800,
    height_px: int = 400,
    max_points: int = 500,
    include_html: bool = True,
) -> dict:
    """
    Generate a self-contained HTML snippet (using Chart.js) to render a chart from a crypto price time series.

    Args:
        timeseries: Optional list of (timestamp_ms, value) pairs. Typically from CoinGecko (e.g., `[[ts_ms, price], ...]`).
        labels: Optional preformatted x-axis labels. If provided, must be same length as `values`.
        values: Optional y-axis values. If `timeseries` is provided, `labels`/`values` are ignored.
        chart_type: Chart.js chart type, e.g. "line" or "bar".
        title: Chart title.
        dataset_label: Dataset label shown in legend/tooltip.
        color: CSS color for the dataset (e.g., rgba or hex). Used for border and background.
        y_axis_label: Optional y-axis label.
        date_format: One of "short", "medium", "long", "full" (used when building labels from timestamps).
        fill: Whether to fill under the line (for line/area charts).
        width_px: Container width in pixels.
        height_px: Canvas height in pixels.
        max_points: Downsample to at most this many points to keep output manageable.

    Returns:
        Dict with `status` and `content` containing a single text block of HTML you can paste into a page.
    """

    if chart_type not in {"line", "bar", "scatter"}:
        chart_type = "line"

    # Prepare raw data as pairs [ts_ms, value] if timeseries is provided
    raw_pairs: Optional[List[List[float]]] = None
    if timeseries:
        raw_pairs = [[int(ts), float(val)] for ts, val in timeseries]

    # Downsample if needed
    def downsample_pairs(pairs: List[List[float]],
                         limit: int) -> List[List[float]]:
        if limit <= 0 or len(pairs) <= limit:
            return pairs
        step = max(1, len(pairs) // limit)
        return pairs[::step]

    if raw_pairs is not None:
        raw_pairs = downsample_pairs(raw_pairs, max_points)
        raw_pairs_json = json.dumps(raw_pairs)
        # Build labels on the client (JS) using Intl.DateTimeFormat
        labels_js = (
            "const labels = rawData.map(d => new Intl.DateTimeFormat(undefined, { dateStyle: '"
            + date_format +
            "', timeStyle: 'short' }).format(new Date(d[0])));")
        values_js = "const series = rawData.map(d => d[1]);"
        data_injection_js = f"const rawData = {raw_pairs_json};\n{labels_js}\n{values_js}"
    else:
        # If labels/values provided, embed directly
        if not labels or not values or len(labels) != len(values):
            raise ValueError(
                "Provide either `timeseries` or matching `labels` and `values` arrays of equal length."
            )

        # Downsample labels/values together
        if max_points > 0 and len(values) > max_points:
            step = max(1, len(values) // max_points)
            labels = labels[::step]
            values = values[::step]

        labels_json = json.dumps(labels)
        values_json = json.dumps(values)
        data_injection_js = f"const labels = {labels_json};\nconst series = {values_json};"

    # Generate HTML using Chart.js CDN
    y_axis_title_js = ("title: { display: true, text: '" + y_axis_label +
                       "' }" if y_axis_label else "title: { display: false }")

    container_html = (
        f"<div class=\"chart-container\" style=\"width:{width_px}px\"><canvas id=\"chart\" height=\"{height_px}\"></canvas></div>"
    )
    script_js = f"""
<script src=\"https://cdn.jsdelivr.net/npm/chart.js\"></script>
<script>
{data_injection_js}

const ctx = document.getElementById('chart').getContext('2d');
new Chart(ctx, {{
  type: '{chart_type}',
  data: {{
    labels,
    datasets: [{{
      label: '{dataset_label}',
      data: series,
      borderColor: '{color}',
      backgroundColor: '{color}',
      fill: {str(fill).lower()},
      pointRadius: 0,
      tension: 0.2
    }}]
  }},
  options: {{
    responsive: true,
    maintainAspectRatio: false,
    plugins: {{
      legend: {{ display: true }},
      title: {{ display: true, text: '{title}' }}
    }},
    scales: {{
      x: {{ ticks: {{ maxTicksLimit: 12 }} }},
      y: {{ {y_axis_title_js} }}
    }}
  }}
}});
</script>
"""

    if include_html:
        html = f"""
<!doctype html>
<html>
  <head>
    <meta charset=\"utf-8\" />
    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
    <title>{title}</title>
    <style>
      body {{ font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; margin: 24px; }}
    </style>
  </head>
  <body>
    {container_html}
    {script_js}
  </body>
  </html>
"""
    else:
        html = f"{container_html}\n{script_js}"

    return {
        "status": "success",
        "content": [{
            "text": html
        }],
    }


