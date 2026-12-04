"""Compile archived C++ workload sources using the local OpenCV installation."""
import argparse
from pathlib import Path
import shlex
import subprocess

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('choose a new output directory')
    flags = shlex.split(subprocess.check_output(['pkg-config','--cflags','--libs','opencv4'], text=True))
    sources = sorted((ROOT/'experiments/main/app/pkg/ocv_wl/wl').glob('*/src/*.cpp'))
    assert len(sources)==4
    args.output.mkdir(parents=True)
    for source in sources:
        command = ['g++','-std=c++17',str(source),'-o',str(args.output/source.stem),*flags]
        subprocess.run(command, check=True)
        print('Compiled '+source.stem)

if __name__ == '__main__':
    main()
