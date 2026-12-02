"""Exploratory reverse comparison: word predictions added to measured profile plus pace."""
import argparse
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent


def calculate(scores):
    results = {}
    original_weights = None
    for model in ('flexible', 'linear'):
        with np.load(scores/f'scores_{model}.npz', allow_pickle=False) as data:
            names = list(data['models'])
            losses = data['weighted_losses']
            weights = data['weights']
            if losses.shape != (500, 16, 6, 2) or weights.shape != (500, 54):
                raise ValueError(f'Unexpected loss or bootstrap dimensions for {model}')
            if original_weights is None:
                original_weights = weights.copy()
            else:
                np.testing.assert_array_equal(original_weights, weights)
            np.testing.assert_array_equal(weights[0], np.ones(54))
            denominator = losses[:, :, names.index('observed_and_pace'), :].sum(axis=-1)
            augmented = losses[:, :, names.index('augmented'), :].sum(axis=-1)
            if not np.isfinite(losses).all() or np.any(denominator <= 0):
                raise ValueError('Losses must be finite and denominator losses positive')
            per_partition = 100*(1-augmented/denominator)
            medians = np.median(per_partition, axis=1)
            low, high = np.quantile(medians[1:], [.025, .975])
            results[model] = {'signed_error_reduction_pct': float(medians[0]),
                              'ci95_pct': [float(low), float(high)]}
    return {'status': 'exploratory', 'denominator': 'measured displacement, curvature, and usual pace',
            'partitions': 16, 'paired_reader_bootstrap_draws': 499, 'models': results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scores', type=Path, default=ROOT/'rerun/immediate')
    parser.add_argument('--output', type=Path, default=ROOT/'rerun/reverse_prediction.json')
    args = parser.parse_args()
    result = calculate(args.scores)
    reference = json.loads((ROOT/'reverse_prediction_expected.json').read_text(encoding='utf-8'))
    from reproduce_all import compare
    stats = {'numbers': 0, 'max_absolute_difference': 0.0}
    compare(reference, result, 'reverse_prediction', stats)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'status': 'PASS', 'comparison': stats, 'result': result}, indent=2))


if __name__ == '__main__':
    main()
