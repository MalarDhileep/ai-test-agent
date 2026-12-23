import argparse
import pathlib

from agent import generator, writer, runner, analyzer

p = argparse.ArgumentParser()
p.add_argument("--story", required=True)
args = p.parse_args()

story = pathlib.Path(args.story).read_text(encoding="utf-8")
cases = generator.generate_cases(story)
print(f"Generated {len(cases)} test cases")
path = writer.write_tests(cases, pathlib.Path(args.story).stem)
print(f"Wrote {path}")
result = runner.run(path)
analyzer.analyze(result)
print("Report: reports/report.html  Analysis: reports/analysis.md")
