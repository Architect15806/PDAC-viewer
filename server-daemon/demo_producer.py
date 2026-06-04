import argparse
from utils.producer import producer

def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument('-i', type=str, required=True)

    return parser.parse_args()

if __name__ == '__main__':
    args = parse_args()
    producer(args.i)