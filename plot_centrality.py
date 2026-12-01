"""Four-panel comparison and separate metric figures: plot_centrality.py [snapshot] [--top N]."""
import argparse
import csv

from matplotlib.ticker import MaxNLocator

from avatars import user_box
from centrality import METRICS, analyze, export, ranking
from chart_layout import Chart, measure, panel_title, place_box, text_box
from snapshots import resolve_snapshot
from theme import TOP_LEVEL_COLOR, count_axis, format_count, format_percentage, percentage_axis, style_axes

TITLES = {'degree': 'Degree', 'strength': 'Strength', 'pagerank': 'PageRank', 'betweenness': 'Betweenness'}
AXIS_LABELS = {'degree': 'Distinct connections', 'strength': 'Interactions',
               'pagerank': 'PageRank share', 'betweenness': 'Normalized betweenness'}


NOTES = {
    'degree': 'Distinct neighbors; connections combine both directions.',
    'strength': 'Total interactions in both directions; equal interaction weights.',
    'pagerank': "Replies, quotes, and likes point from the interacting user to the target post's author; damping = 0.85.",
    'betweenness': 'Undirected, unweighted shortest paths; normalized over the full population. Scores shown as percentages.',
}


def draw_ranking(chart, selected, snapshot, metric, *, cell=None, letter=None):
    compact = letter is not None
    boxes = [user_box(chart.fig, snapshot / 'avatars', row['handle'], diameter=11 if compact else 14) for row in selected]
    title = f'Panel {letter}. {TITLES[metric]}' if compact else ''
    label_width = max(measure(chart.fig, text_box(title, 9))[0], *(measure(chart.fig, box)[0] for box in boxes))
    available = chart.body_width / 2 if compact else chart.body_width
    who, ax = chart.columns([label_width, available - label_width], fixed=(0,), cell=cell)
    who.sharey(ax)
    who.set_axis_off()
    who.set_xlim(0, 1)
    values = [row[metric] for row in selected]
    formatter = format_count if metric in ('degree', 'strength') else format_percentage
    bars = ax.barh(range(len(selected)), values, height=0.6, color=TOP_LEVEL_COLOR)
    labels = ax.bar_label(bars, labels=[formatter(value) for value in values], padding=4, fontsize=7 if compact else 9)
    ax.set_ylim(len(selected) - 0.5, -0.5)
    ax.set_yticks([])
    ax.set_xlabel(AXIS_LABELS[metric], fontsize=8 if compact else 9)
    ax.tick_params(axis='x', labelsize=7 if compact else 9)
    style_axes(ax)
    (count_axis if metric in ('degree', 'strength') else percentage_axis)(ax, 'x')
    ax.xaxis.set_major_locator(MaxNLocator(nbins=3 if compact else 5, integer=metric in ('degree', 'strength')))
    ax.grid(axis='y', visible=False)
    ax.grid(axis='x', visible=True, alpha=0.25)
    ax.set_xlim(0, max(values) or 1)
    for row, box in enumerate(boxes):
        place_box(who, box, (0, row), coordinates=who.get_yaxis_transform(), alignment=(0, 0.5))
    if compact:
        panel_title(who, letter, TITLES[metric])
    return ax, labels, max(values)


def finish(chart, panels, path):
    chart.finalize()
    renderer = chart.fig.canvas.get_renderer()
    for ax, labels, maximum in panels:
        # Reserve measured bar-label width instead of a guessed data multiplier.
        extra = max(label.get_window_extent(renderer).width for label in labels) + renderer.points_to_pixels(8)
        available = ax.get_window_extent(renderer).width
        ax.set_xlim(0, maximum / max(0.1, 1 - extra / available) if maximum else 1)
    chart.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot', nargs='?')
    parser.add_argument('--top', type=int, default=10)
    args = parser.parse_args()
    if args.top < 1:
        parser.error('top must be positive')
    snapshot = resolve_snapshot(args.snapshot)
    def read(name):
        path = snapshot / f'{name}.csv'
        if not path.exists():
            parser.error('This snapshot lacks network data; run fetch_posts.py first.')
        with path.open() as f:
            return list(csv.DictReader(f))
    rows = analyze(read('users'), read('interactions'))
    if not rows:
        parser.error('No users in this snapshot.')
    export(rows, snapshot)
    top = min(args.top, len(rows))
    # Two rows of ten avatar labels need more physical space than one chart.
    # Keep 16:9 for the standard top-10 figure, growing height for longer rankings.
    chart = Chart('Delvetown Network Centrality', snapshot / 'posts.csv',
                  subtitle=f'Top {format_count(top)} users per measure | Full snapshot network',
                  notes='PageRank is directed and weighted; betweenness is undirected and unweighted. Fractional scores shown as percentages.',
                  figsize=(12, max(6.75, 2.5 + 0.425 * top)))
    grid = chart.body.subgridspec(2, 2)
    panels = [draw_ranking(chart, ranking(rows, metric, top), snapshot, metric,
                           cell=grid[index // 2, index % 2], letter=chr(65 + index))
              for index, metric in enumerate(METRICS)]
    finish(chart, panels, snapshot / f'centrality_top{args.top}.png')
    for metric in METRICS:
        chart = Chart(f'Delvetown Centrality | {TITLES[metric]}', snapshot / 'posts.csv',
                      subtitle=None if metric == 'pagerank' else f'Top {format_count(top)} users | Full snapshot network',
                      notes=NOTES[metric],
                      figsize=(8, max(4.5, 1.5 + 0.3 * top)))
        panel = draw_ranking(chart, ranking(rows, metric, top), snapshot, metric)
        finish(chart, [panel], snapshot / f'centrality_{metric}_top{args.top}.png')



if __name__ == '__main__':
    main()
