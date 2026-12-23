"""Fast keyword-based score on the 30 golden questions (no judge LLM needed).
Run:  python -m evals.quick_eval --k 5
Prints how many answers contain the expected facts, and how many cite a source.
"""
import argparse
import json
import time

from app.rag import ask

p = argparse.ArgumentParser()
p.add_argument("--k", type=int, default=5)
args = p.parse_args()

golden = json.load(open("evals/golden.json", encoding="utf-8"))
correct = cited = 0
for g in golden:
    ans = ""
    for attempt in range(5):
        try:
            ans = ask(g["question"], k=args.k)["answer"]
            break
        except Exception as e:  # free-tier rate limit: wait longer each time, then retry
            print("rate limited, waiting", 20 * (attempt + 1), "s"); time.sleep(20 * (attempt + 1))
    if not ans:
        print("SKIP (no answer) " + g["question"]); continue
    ok = all(kw.lower() in ans.lower() for kw in g["keywords"])
    correct += ok
    cited += "[" in ans and ":" in ans
    print(("PASS " if ok else "FAIL ") + g["question"])
    time.sleep(8)  # stay under the free tier's tokens-per-minute limit
    if not ok:
        print("      got:", ans[:200].replace("\n", " "))
print(f"\nk={args.k}: {correct}/{len(golden)} correct, {cited}/{len(golden)} answers cite a source")
