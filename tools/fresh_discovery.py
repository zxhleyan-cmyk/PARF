"""Run fresh discovery with frozen client snapshots and training-only sandboxes."""
import argparse
import os
from pathlib import Path
import sys
import tempfile

PACKAGE = Path(__file__).resolve().parents[1]
ARMS = ('typed', 'graphrag', 'qwen8b', 'qwen32b', 'SmolLM3-3B',
        'Qwen2.5-3B-Instruct', 'Llama-3.2-3B-Instruct', 'Phi-4-mini-instruct',
        'Qwen2.5-7B-Instruct', 'Meta-Llama-3-8B-Instruct', 'Qwen3-8B-thinking', 'gpt-oss-20b')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--arm', choices=ARMS, required=True)
    parser.add_argument('--output', type=Path, required=True, help='new directory for all 18 formal cells')
    parser.add_argument('--cpu', type=int, required=True, help='available CPU excluded from vLLM affinity')
    parser.add_argument('--port', type=int, help='OpenAI-compatible local service port for model arms')
    parser.add_argument('--check-inputs', action='store_true', help='verify hashes and isolation without inference')
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        parser.error('output already exists; select a new directory')
    model = args.arm not in ('typed', 'graphrag')
    if model and args.port is None and not args.check_inputs:
        parser.error('model arms require --port')
    if hasattr(os, 'sched_getaffinity') and args.cpu not in os.sched_getaffinity(0):
        parser.error('CPU is outside the available affinity mask')
    sys.path[:0] = [str(PACKAGE/'code'), str(PACKAGE/'experiments/run02')]
    from replay_all import workspace
    import run_path_a_matrix_v2 as runner
    import evaluate_path_a_matrix as evaluation
    code = PACKAGE/'code' if args.arm in ('typed','graphrag','qwen8b','qwen32b') else PACKAGE/'experiments/run03'/args.arm/'code'
    with tempfile.TemporaryDirectory(prefix='parf-discovery-') as directory:
        scratch = Path(directory)
        baseline = workspace(scratch)
        os.chdir(scratch)
        spring = PACKAGE/'experiments/main/data/cases'
        guava = baseline/'guava_bias.pl'
        inputs = runner.inputs_for(spring, guava)
        if args.check_inputs:
            print('Verified all 18 graph/split hashes and source-entity isolation')
            return
        import fcntl
        with open('/tmp/parf-public-discovery.lock','a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            os.environ['PARF_V2_CPU'] = str(args.cpu)
            runner.ARMS = {args.arm: ('agent' if model else args.arm, args.port if model else None)}
            output.parent.mkdir(parents=True, exist_ok=True)
            runner.matrix(output, code, inputs)
            evaluation.cells = runner.cells
            evaluation.ARMS = [args.arm]
            sys.argv = [sys.argv[0], str(output), str(spring), str(guava)]
            evaluation.main()

if __name__ == '__main__':
    main()
