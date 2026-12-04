# Scripts and supporting material

When the same extraction, calculation, validation or conversion happens repeatedly, put the rules in a script. Straight text rewriting can be handled with a set of constraints and examples.

## Writing a command-line tool

State the input, the output, the encoding, how it is called and the exit codes. Paths come from the caller. Prefer the standard library; when extra dependencies are unavoidable, pin versions in `requirements.txt` and state the environment in `metadata.runtime` or in the host's `compatibility` field. Provide `--help`, and make argument errors, business failures and success distinguishable by exit status: this workshop uses 0 for success, 1 for a failed operation and 2 for a bad argument. Read and write only within what the user authorised; chunk large files, and offer a clear preview or recovery path before overwriting anything.

## A worked example

Save the following as `unique_lines.py`. Running `python unique_lines.py input.txt new.txt` strips whitespace from each non-empty line and keeps the first occurrence of each. Empty input produces empty output. The output must be a new file.

```python
import argparse
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description="Keep unique non-empty lines")
    parser.add_argument("input", type=Path, help="UTF-8 input text, BOM allowed")
    parser.add_argument("output", type=Path, help="New UTF-8 output file")
    args = parser.parse_args()
    try:
        lines = args.input.read_text(encoding="utf-8-sig").splitlines()
        unique = dict.fromkeys(line.strip() for line in lines if line.strip())
        payload = "".join(line + "\n" for line in unique)
        with args.output.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(payload)
    except (OSError, UnicodeError) as error:
        print(f"failed: {error}", file=sys.stderr)
        return 1
    print(f"wrote {len(unique)} lines")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

Try it with four lines — `north`, `south`, `north`, a blank line — and expect `north` then `south`. Run it again against the same output path: it should return 1 and leave the original bytes untouched. Pointing input and output at the same file, a missing input or undecodable bytes must also report failure clearly. After the business rule changes, re-run both the good case and a wrong case that the check must catch.

## Directories and evidence

- `scripts/` holds the business commands; add `scripts/lib/` only when the logic really repeats.
- `assets/templates/` holds templates that are actually used, with placeholders explained. Build examples from fictional or properly authorised, de-identified data.
- `tests/fixtures/` keeps inputs and expected results separately; `tests/acceptance.yaml` holds the actual assertions.
- This round's output goes to a new run directory outside the skill. When shipping existing output with the package, label it as archived and say how to regenerate it. See the [testing protocol](08-testing-protocol.md).
- Check the package contents before delivery. Private environment configuration, caches and temporary files stay in the development environment; a public sample may be `.env.example` with test values only. Before running a third-party script, check what it reads and writes, its dependencies and its network behaviour.
