#!/usr/bin/env python3
"""
wcst_analysis.py
----------------
Calculates standard WCST indices and produces per-participant profile plots
plus a group-level comparison figure.

Outputs (saved to results/):
  wcst_profile_<PID>.png   — 4-panel individual profile
  wcst_group_comparison.png
  wcst_summary.csv
"""

import os
import ast
import glob

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')          # non-interactive backend; safe in all environments
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.gridspec import GridSpec
from matplotlib.ticker import MaxNLocator

# ── Output directory ───────────────────────────────────────────────────────
OUTPUT_DIR = 'results'

# ── Experiment constants ───────────────────────────────────────────────────
# Pile 1–4 each have a unique value on every dimension
PILE_ATTRS = {
    'Pile1': {'Color': 'Red',    'Shape': 'Triangle', 'Count': 1},
    'Pile2': {'Color': 'Green',  'Shape': 'Diamond',  'Count': 2},
    'Pile3': {'Color': 'Yellow', 'Shape': 'Cross',    'Count': 3},
    'Pile4': {'Color': 'Blue',   'Shape': 'Circle',   'Count': 4},
}
# Reverse look-up: given a rule + stimulus value → correct pile
ATTR_TO_PILE = {
    'Color': {v['Color']: k for k, v in PILE_ATTRS.items()},
    'Shape': {v['Shape']: k for k, v in PILE_ATTRS.items()},
    'Count': {v['Count']: k for k, v in PILE_ATTRS.items()},
}
RULE_ORDER  = ['Color', 'Shape', 'Count']
RULE_COLORS = {'Color': '#D64141', 'Shape': '#3A9E6B', 'Count': '#4469C0'}
RULE_BG     = {'Color': '#FDECEA', 'Shape': '#EBF7F1', 'Count': '#EBF0FD'}


# ════════════════════════════════════════════════════════════════════════════
# Helper utilities
# ════════════════════════════════════════════════════════════════════════════

def parse_first(s):
    """'["Pile1"]' → 'Pile1';  '[2.85]' → 2.85.  Returns np.nan on failure."""
    try:
        val = ast.literal_eval(str(s))
        return val[0] if isinstance(val, list) else val
    except Exception:
        return np.nan


def get_correct_pile(row, rule):
    """Return the name of the pile that is correct for this card under *rule*."""
    if rule == 'Count':
        key = int(row['Drawn_Card_Count'])
    else:
        key = row[f'Drawn_Card_{rule}']
    return ATTR_TO_PILE[rule][key]


def reconstruct_applied_rule(trials):
    """
    Rebuild the rule that was actually *used to judge* each trial.

    The PsychoPy code logs rule_used AFTER any potential rule switch,
    so rule_used[i] is the rule in effect from trial i+1 onward.
    Therefore:

        applied_rule[i] = rule_used[i-1]   for i > 0
        applied_rule[0] = 'Color'           (experiment always starts with Color)
    """
    rules = ['Color']
    for i in range(1, len(trials)):
        rules.append(trials.iloc[i - 1]['rule_used'])
    return rules


# ════════════════════════════════════════════════════════════════════════════
# Data loading
# ════════════════════════════════════════════════════════════════════════════

def load_valid_files(data_dir='data'):
    """
    Scan *data_dir* for CSVs.  Keep only files with exactly 64 trial rows
    (i.e., complete runs that have is_correct logged).

    If a participant has multiple complete runs, keep the most recent one
    (determined by the 'date' string in the CSV, which sorts lexicographically).

    Returns
    -------
    dict  {pid (int): trials_df}
    """
    best = {}   # pid → (date_str, trials_df)

    for path in sorted(glob.glob(os.path.join(data_dir, '*.csv'))):
        df = pd.read_csv(path)
        if 'is_correct' not in df.columns:
            continue

        trials = df[df['is_correct'].notna()].copy().reset_index(drop=True)
        if len(trials) != 64:
            continue

        pid = int(float(df['participant'].dropna().iloc[0]))
        date_str = (df['date'].dropna().iloc[0]
                    if 'date' in df.columns else '')

        if pid not in best or date_str > best[pid][0]:
            # ── Parse columns needed for analysis ──
            trials['RT']           = trials['mouse.time'].apply(parse_first).astype(float)
            trials['clicked_pile'] = trials['mouse.clicked_name'].apply(parse_first)
            trials['is_correct']   = trials['is_correct'].astype(int)
            trials['Drawn_Card_Count'] = trials['Drawn_Card_Count'].astype(int)
            best[pid] = (date_str, trials)

    return {pid: tdf for pid, (_, tdf) in sorted(best.items())}


# ════════════════════════════════════════════════════════════════════════════
# Metric calculation
# ════════════════════════════════════════════════════════════════════════════

def calculate_metrics(trials):
    """
    Compute all WCST indices for one participant.

    Returns a flat dict of scalar metrics plus some lists/dicts used
    only for plotting.
    """
    n      = len(trials)
    trials = trials.copy()
    trials['applied_rule'] = reconstruct_applied_rule(trials)

    # ── A. Basic ────────────────────────────────────────────────────────────
    tc  = int(trials['is_correct'].sum())
    te  = n - tc
    acc = tc / n * 100

    # ── B. Category structure ────────────────────────────────────────────────
    # A category completes when: is_correct == 1 AND consecutive_correct == 0
    # (the code resets consecutive_correct to 0 upon a rule switch, not on error,
    #  so this combination uniquely flags a successful 5-in-a-row triggering a switch)
    categories    = []
    switch_indices = []
    cat_start      = 0
    current_rule   = 'Color'

    for i in range(n):
        row = trials.iloc[i]
        if row['is_correct'] == 1 and row['consecutive_correct'] == 0:
            switch_indices.append(i)
            block = trials.iloc[cat_start: i + 1]
            categories.append({
                'rule'     : current_rule,
                'start'    : cat_start,
                'end'      : i,
                'n_trials' : i - cat_start + 1,
                'n_errors' : int((block['is_correct'] == 0).sum()),
                'completed': True,
            })
            cat_start    = i + 1
            current_rule = row['rule_used']   # newly activated rule

    # Remaining trials that didn't finish a category
    if cat_start < n:
        block = trials.iloc[cat_start:]
        categories.append({
            'rule'     : current_rule,
            'start'    : cat_start,
            'end'      : n - 1,
            'n_trials' : n - cat_start,
            'n_errors' : int((block['is_correct'] == 0).sum()),
            'completed': False,
        })

    cc    = sum(1 for c in categories if c['completed'])
    ttcfc = categories[0]['n_trials'] if categories else n

    # ── C. Perseverative errors ──────────────────────────────────────────────
    # After each rule switch, errors that still match the *abandoned* rule
    # are perseverative errors; the rest are non-perseverative.
    pe, npe  = 0, 0
    pe_idx   = []   # trial indices of perseverative errors
    prev_rule = None

    for i in range(n):
        row = trials.iloc[i]

        # Detect switch: update the "abandoned rule"
        if row['is_correct'] == 1 and row['consecutive_correct'] == 0:
            prev_rule = trials.iloc[i]['applied_rule']

        if row['is_correct'] == 0:
            if prev_rule is not None:
                expected_old_pile = get_correct_pile(row, prev_rule)
                if row['clicked_pile'] == expected_old_pile:
                    pe += 1
                    pe_idx.append(i)
                else:
                    npe += 1
            else:
                # Error before the very first switch — cannot be perseverative
                npe += 1

    persev_rate = pe / te * 100 if te > 0 else 0.0

    # ── D. Failures to Maintain Set (FMS) ───────────────────────────────────
    # The participant had ≥ 3 consecutive correct responses but then made an error
    # before completing 5 in a row.
    # Detection: trial i is an error AND consecutive_correct[i-1] >= 3
    # (consecutive_correct[i-1] reflects the streak going INTO trial i)
    fms     = 0
    fms_idx = []

    for i in range(1, n):
        prev_consec = trials.iloc[i - 1]['consecutive_correct']
        if trials.iloc[i]['is_correct'] == 0 and prev_consec >= 3:
            fms += 1
            fms_idx.append(i)

    # ── E. Reaction time ─────────────────────────────────────────────────────
    mean_rt    = trials['RT'].mean()
    rt_correct = trials.loc[trials['is_correct'] == 1, 'RT'].mean()
    rt_error   = trials.loc[trials['is_correct'] == 0, 'RT'].mean()
    rt_by_rule = (trials.groupby('applied_rule')['RT']
                  .mean()
                  .reindex(RULE_ORDER)
                  .to_dict())

    return {
        # Scalars (also written to CSV / group comparison)
        'n'             : n,
        'tc'            : tc,
        'te'            : te,
        'accuracy'      : acc,
        'cc'            : cc,
        'ttcfc'         : ttcfc,
        'pe'            : pe,
        'npe'           : npe,
        'persev_rate'   : persev_rate,
        'fms'           : fms,
        'mean_rt'       : mean_rt,
        'rt_correct'    : rt_correct,
        'rt_error'      : rt_error,
        # Dicts / lists (used only in plots)
        'rt_by_rule'    : rt_by_rule,
        'categories'    : categories,
        'switch_indices': switch_indices,
        'pe_idx'        : pe_idx,
        'fms_idx'       : fms_idx,
        'trials_proc'   : trials,   # processed dataframe with applied_rule column
    }


# ════════════════════════════════════════════════════════════════════════════
# Per-participant plot
# ════════════════════════════════════════════════════════════════════════════

def plot_participant(pid, m, output_dir):
    """
    4-panel figure for a single participant:
      Panel 1 (top, full-width)  — Trial sequence (correct/error, rule shading,
                                   PE rings, FMS squares)
      Panel 2 (mid, full-width)  — RT per trial with rolling mean
      Panel 3 (bottom-left)      — Trials per category (learning curve)
      Panel 4 (bottom-right)     — Summary metric text box
    """
    trials     = m['trials_proc']
    n          = m['n']
    categories = m['categories']
    switch_idx = m['switch_indices']
    pe_set     = set(m['pe_idx'])
    fms_set    = set(m['fms_idx'])

    fig = plt.figure(figsize=(16, 12))
    fig.suptitle(f'WCST Profile — Participant {pid:03d}',
                 fontsize=15, fontweight='bold', y=0.985)

    gs = GridSpec(3, 2, figure=fig,
                  height_ratios=[2.6, 2.2, 2.8],
                  hspace=0.52, wspace=0.30,
                  top=0.95, bottom=0.06, left=0.07, right=0.97)

    ax1 = fig.add_subplot(gs[0, :])   # Trial sequence
    ax2 = fig.add_subplot(gs[1, :])   # Reaction time
    ax3 = fig.add_subplot(gs[2, 0])   # Trials per category
    ax4 = fig.add_subplot(gs[2, 1])   # Summary text

    # ── Panel 1 : Trial Sequence ─────────────────────────────────────────────
    # Background shading + rule label per category block
    for cat in categories:
        ax1.axvspan(cat['start'] - 0.5, cat['end'] + 0.5,
                    color=RULE_COLORS[cat['rule']], alpha=0.18, zorder=0)
        mid = (cat['start'] + cat['end']) / 2
        ax1.text(mid, 1.32, cat['rule'],
                 ha='center', va='center', fontsize=7.5,
                 color=RULE_COLORS[cat['rule']], fontweight='bold')

    # One scatter call per trial to keep z-order correct
    for i in range(n):
        rule    = trials.iloc[i]['applied_rule']
        correct = trials.iloc[i]['is_correct']
        color   = RULE_COLORS[rule]
        y_pos   = 1 if correct else 0

        if correct:
            ax1.scatter(i, y_pos, c=color, s=75, marker='o',
                        edgecolors='white', linewidths=0.8, zorder=3)
        else:
            ax1.scatter(i, y_pos, c=color, s=90, marker='X',
                        edgecolors='white', linewidths=0.5, zorder=3)

        # Perseverative error: black ring
        if i in pe_set:
            ax1.scatter(i, 0, s=300, marker='o', facecolors='none',
                        edgecolors='#111111', linewidths=2.0, zorder=5)
            ax1.scatter(i, 0, s=65,  marker='*', color='#111111', zorder=6)

        # Failure to Maintain Set: dark-red square frame
        if i in fms_set:
            ax1.scatter(i, 0, s=320, marker='s', facecolors='none',
                        edgecolors='#8B0000', linewidths=2.0, zorder=4)

    # Vertical dashed lines at rule switches
    for sw in switch_idx:
        ax1.axvline(sw + 0.5, color='#444444', linestyle='--',
                    linewidth=0.9, alpha=0.6, zorder=2)

    ax1.set_xlim(-1, n)
    ax1.set_ylim(-0.60, 1.60)
    ax1.set_yticks([0, 1])
    ax1.set_yticklabels(['Error', 'Correct'], fontsize=10)
    ax1.set_xlabel('Trial Number', fontsize=10)
    ax1.set_title('Trial-by-Trial Performance', fontsize=11, pad=10)

    # Legend
    rule_patches = [mpatches.Patch(facecolor=RULE_COLORS[r],
                                   alpha=0.7, label=f'{r} rule')
                    for r in RULE_ORDER]
    h_correct = plt.scatter([], [], c='gray', marker='o', s=60, label='Correct')
    h_error   = plt.scatter([], [], c='gray', marker='X', s=70, label='Error')
    h_pe      = plt.scatter([], [], s=120, marker='o', facecolors='none',
                            edgecolors='black', linewidths=2, label='Persev. Error')
    h_fms     = plt.scatter([], [], s=120, marker='s', facecolors='none',
                            edgecolors='darkred', linewidths=2, label='FMS')
    ax1.legend(handles=rule_patches + [h_correct, h_error, h_pe, h_fms],
               loc='lower right', fontsize=7.5, ncol=4, framealpha=0.90)

    # ── Panel 2 : Reaction Time ──────────────────────────────────────────────
    # Light background shading (same rule periods)
    for cat in categories:
        ax2.axvspan(cat['start'] - 0.5, cat['end'] + 0.5,
                    color=RULE_COLORS[cat['rule']], alpha=0.10, zorder=0)

    correct_mask = trials['is_correct'] == 1
    error_mask   = ~correct_mask

    ax2.bar(trials.index[correct_mask],
            trials.loc[correct_mask, 'RT'],
            color='#4A90D9', alpha=0.75, width=0.85, label='Correct', zorder=2)
    ax2.bar(trials.index[error_mask],
            trials.loc[error_mask, 'RT'],
            color='#D64141', alpha=0.85, width=0.85, label='Error', zorder=2)

    # Mark perseverative errors with a star above their bar
    for idx in m['pe_idx']:
        rt_val = trials.iloc[idx]['RT']
        ax2.text(idx, rt_val + 0.08, '★', ha='center', va='bottom',
                 fontsize=9, color='#111111', zorder=4)

    # 7-trial centred rolling mean (shows RT trend)
    rt_roll = trials['RT'].rolling(7, center=True, min_periods=3).mean()
    ax2.plot(range(n), rt_roll,
             color='#333333', linewidth=1.8, linestyle='-',
             alpha=0.75, label='7-trial rolling mean', zorder=5)

    # Dotted horizontal lines for group means
    if not np.isnan(m['rt_correct']):
        ax2.axhline(m['rt_correct'], color='#4A90D9',
                    linestyle=':', linewidth=1.2, alpha=0.8)
    if not np.isnan(m['rt_error']):
        ax2.axhline(m['rt_error'], color='#D64141',
                    linestyle=':', linewidth=1.2, alpha=0.8)

    for sw in switch_idx:
        ax2.axvline(sw + 0.5, color='#444444', linestyle='--',
                    linewidth=0.9, alpha=0.45, zorder=2)

    ax2.set_xlim(-1, n)
    ax2.set_xlabel('Trial Number', fontsize=10)
    ax2.set_ylabel('RT (sec)', fontsize=10)
    ax2.set_title('Reaction Time per Trial  (★ = Perseverative Error)', fontsize=11, pad=8)
    ax2.legend(fontsize=8, loc='upper right', ncol=3, framealpha=0.90)

    # ── Panel 3 : Trials per Category ───────────────────────────────────────
    n_cats      = len(categories)
    cat_labels  = [f"#{i+1}\n({c['rule'][:2]})"  for i, c in enumerate(categories)]
    cat_ntrials = [c['n_trials']                  for c in categories]
    cat_nerrors = [c['n_errors']                  for c in categories]
    cat_colors  = [RULE_COLORS[c['rule']]         for c in categories]

    bars = ax3.bar(range(n_cats), cat_ntrials,
                   color=cat_colors, alpha=0.80, edgecolor='white', linewidth=1.2)

    # Hatch the incomplete final category
    if not categories[-1]['completed']:
        bars[-1].set_hatch('///')
        bars[-1].set_alpha(0.45)
        ax3.text(n_cats - 1, cat_ntrials[-1] + 0.4, '(incomplete)',
                 ha='center', va='bottom', fontsize=7, color='gray')

    # Error count above each bar
    for j, (bar, ne) in enumerate(zip(bars, cat_nerrors)):
        ax3.text(bar.get_x() + bar.get_width() / 2,
                 bar.get_height() + 0.15,
                 f'{ne}e',
                 ha='center', va='bottom',
                 fontsize=8.5, color='#B03030', fontweight='bold')

    ax3.axhline(5, color='gray', linestyle=':', linewidth=1.2,
                alpha=0.65, label='Min. possible (5)')
    ax3.set_xticks(range(n_cats))
    ax3.set_xticklabels(cat_labels, fontsize=8.5)
    ax3.set_ylabel('Trials to Complete', fontsize=10)
    ax3.set_title('Trials per Category  (label = errors inside category)',
                  fontsize=10, pad=6)
    ax3.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax3.legend(fontsize=8, loc='upper right')

    # ── Panel 4 : Summary text box ───────────────────────────────────────────
    ax4.axis('off')

    def fmt_rt(v):
        return f'{v:.2f} s' if pd.notna(v) and not np.isnan(v) else 'N/A'

    rb = m['rt_by_rule']
    rows = [
        ('Accuracy',              f"{m['accuracy']:.1f}%  ({m['tc']}/{m['n']})"),
        ('Categories Completed',  f"{m['cc']}"),
        ('Trials — 1st Category', f"{m['ttcfc']}"),
        None,   # separator
        ('Total Errors',          f"{m['te']}"),
        ('  Perseverative (PE)',   f"{m['pe']}  ({m['persev_rate']:.0f}% of errors)"),
        ('  Non-Perseverative',    f"{m['npe']}"),
        ('Failures to Maintain',  f"{m['fms']}"),
        None,
        ('Mean RT (overall)',     fmt_rt(m['mean_rt'])),
        ('Mean RT (correct)',     fmt_rt(m['rt_correct'])),
        ('Mean RT (error)',       fmt_rt(m['rt_error'])),
        ('  RT [Color rule]',     fmt_rt(rb.get('Color', np.nan))),
        ('  RT [Shape rule]',     fmt_rt(rb.get('Shape', np.nan))),
        ('  RT [Count rule]',     fmt_rt(rb.get('Count', np.nan))),
    ]

    ax4.text(0.05, 0.98, f'Participant {pid:03d}  —  Metric Summary',
             fontsize=11, fontweight='bold',
             transform=ax4.transAxes, va='top', color='#1a1a2e')

    # step sizes chosen so all 12 rows + 2 separators fit within y=[0.09, 0.87]
    y          = 0.87
    step_normal = 0.060
    step_sep    = 0.028

    for row in rows:
        if row is None:
            ax4.plot([0.03, 0.97], [y + 0.008, y + 0.008],
                     color='#cccccc', linewidth=0.8,
                     transform=ax4.transAxes, clip_on=False)
            y -= step_sep
            continue

        label, value = row
        is_sub = label.startswith('  ')
        lcolor = '#666666' if is_sub else '#222222'
        ax4.text(0.05, y, label, fontsize=8.8,
                 transform=ax4.transAxes, va='top', color=lcolor)
        ax4.text(0.72, y, value, fontsize=8.8,
                 transform=ax4.transAxes, va='top',
                 color='#154360', fontweight='bold', ha='left')
        y -= step_normal

    # Warning note if perseverative errors dominate
    if m['te'] > 0 and m['persev_rate'] >= 50:
        ax4.text(0.05, 0.02,
                 '(!) Majority of errors are perseverative',
                 fontsize=8, color='#c0392b',
                 transform=ax4.transAxes, va='bottom', style='italic')

    # ── Save ────────────────────────────────────────────────────────────────
    out_path = os.path.join(output_dir, f'wcst_profile_{pid:03d}.png')
    plt.savefig(out_path, dpi=150, bbox_inches='tight')
    plt.close(fig)
    return out_path


# ════════════════════════════════════════════════════════════════════════════
# Group comparison plot
# ════════════════════════════════════════════════════════════════════════════

def plot_group_comparison(all_metrics, output_dir):
    """
    2 × 4 grid of bar charts comparing key WCST indices across participants.
    Each panel shows one metric; bars represent individual participants.
    """
    pids       = sorted(all_metrics.keys())
    pid_labels = [f'P{p:03d}' for p in pids]
    x          = np.arange(len(pids))

    panels = [
        # (metric_key,    y-axis label,              bar colour)
        ('cc',          'Categories Completed',      '#4469C0'),
        ('ttcfc',       'Trials to 1st Category',   '#1ABC9C'),
        ('te',          'Total Errors',              '#D64141'),
        ('accuracy',    'Accuracy (%)',              '#27AE60'),
        ('pe',          'Perseverative Errors',      '#E8A838'),
        ('npe',         'Non-Persev. Errors',        '#9B59B6'),
        ('persev_rate', 'Persev. Rate (% of errors)','#C0392B'),
        ('fms',         'Failures to Maintain Set',  '#16A085'),
    ]

    fig, axes = plt.subplots(2, 4, figsize=(16, 7.5))
    fig.suptitle('Group Comparison — WCST Key Metrics',
                 fontsize=14, fontweight='bold', y=0.99)
    axes = axes.flatten()

    for ax, (key, ylabel, color) in zip(axes, panels):
        values = [all_metrics[p][key] for p in pids]

        bars = ax.bar(x, values, color=color, alpha=0.78,
                      edgecolor='white', linewidth=1.2)

        # Value labels above bars
        for bar, val in zip(bars, values):
            label = f'{val:.1f}' if isinstance(val, float) else str(val)
            ax.text(bar.get_x() + bar.get_width() / 2,
                    bar.get_height() + max(values) * 0.03,
                    label, ha='center', va='bottom',
                    fontsize=9, fontweight='bold', color='#222222')

        ax.set_xticks(x)
        ax.set_xticklabels(pid_labels, fontsize=9)
        ax.set_ylabel(ylabel, fontsize=9)
        ax.set_ylim(0, max(values) * 1.30 + 0.5)
        ax.spines[['top', 'right']].set_visible(False)

    plt.tight_layout(rect=[0, 0, 1, 0.96])
    out_path = os.path.join(output_dir, 'wcst_group_comparison.png')
    plt.savefig(out_path, dpi=150, bbox_inches='tight')
    plt.close(fig)
    return out_path


# ════════════════════════════════════════════════════════════════════════════
# Main
# ════════════════════════════════════════════════════════════════════════════

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9})

    print('Loading data...')
    participant_data = load_valid_files('data')

    if not participant_data:
        print('No valid 64-trial data files found in data/.')
        return

    pids = sorted(participant_data.keys())
    print(f'Valid complete runs: {len(pids)} participant(s) → {pids}')

    all_metrics = {}
    summary_rows = []

    for pid in pids:
        trials = participant_data[pid]
        print(f'\n── Participant {pid:03d} ─────────────────────────────')

        m = calculate_metrics(trials)
        all_metrics[pid] = m

        # Console summary
        rb = m['rt_by_rule']
        print(f"  Accuracy               : {m['accuracy']:.1f}%  "
              f"({m['tc']}/{m['n']})")
        print(f"  Categories Completed   : {m['cc']}")
        print(f"  Trials to 1st Category : {m['ttcfc']}")
        print(f"  Total Errors           : {m['te']}")
        print(f"  Perseverative Errors   : {m['pe']}  "
              f"({m['persev_rate']:.0f}% of errors)")
        print(f"  Non-Perseverative Err  : {m['npe']}")
        print(f"  Failures to Maintain   : {m['fms']}")
        print(f"  Mean RT (all)          : {m['mean_rt']:.2f} s")
        print(f"  Mean RT (correct)      : {m['rt_correct']:.2f} s")
        print(f"  Mean RT (error)        : {m['rt_error']:.2f} s")
        for rule in RULE_ORDER:
            rt = rb.get(rule, np.nan)
            print(f"  RT [{rule:5s} rule]      : "
                  f"{rt:.2f} s" if not np.isnan(rt) else "  N/A")

        path = plot_participant(pid, m, OUTPUT_DIR)
        print(f'  → Saved profile : {path}')

        # Build summary row
        summary_rows.append({
            'Participant'               : f'{pid:03d}',
            'n_trials'                  : m['n'],
            'Accuracy_%'               : round(m['accuracy'],   1),
            'Total_Correct'            : m['tc'],
            'Total_Errors'             : m['te'],
            'Categories_Completed'     : m['cc'],
            'Trials_to_1st_Category'   : m['ttcfc'],
            'Perseverative_Errors'     : m['pe'],
            'NonPerseverative_Errors'  : m['npe'],
            'Persev_Rate_%'            : round(m['persev_rate'], 1),
            'Failures_to_Maintain_Set' : m['fms'],
            'Mean_RT_s'                : round(m['mean_rt'],     3),
            'RT_Correct_s'             : round(m['rt_correct'],  3),
            'RT_Error_s'               : round(m['rt_error'],    3),
            'RT_Color_Rule_s'          : round(rb.get('Color', np.nan), 3),
            'RT_Shape_Rule_s'          : round(rb.get('Shape', np.nan), 3),
            'RT_Count_Rule_s'          : round(rb.get('Count', np.nan), 3),
        })

    # Group comparison (only if > 1 participant)
    if len(all_metrics) > 1:
        path = plot_group_comparison(all_metrics, OUTPUT_DIR)
        print(f'\n→ Group comparison  : {path}')

    # Summary CSV
    csv_path = os.path.join(OUTPUT_DIR, 'wcst_summary.csv')
    pd.DataFrame(summary_rows).to_csv(csv_path, index=False)
    print(f'→ Summary CSV       : {csv_path}')
    print('\nAll done.')


if __name__ == '__main__':
    main()
