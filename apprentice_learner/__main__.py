"""Run the fraction protocol with aggregate-only output."""

import argparse

from .config import build_agent, normalize_config
from .dataset import FractionDataset
from .experiment import run, write_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset")
    parser.add_argument("output")
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--train-limit", type=int)
    parser.add_argument("--teaching", choices=("demonstration", "feedback"), default="demonstration")
    args = parser.parse_args()
    dataset = FractionDataset.load(args.dataset)
    print(dataset.validate(), flush=True)
    result = run(
        dataset, build_agent, normalize_config(), epochs=args.epochs,
        seed=args.seed, teaching=args.teaching, train_limit=args.train_limit,
    )
    write_json(result, args.output)


if __name__ == "__main__":
    main()
