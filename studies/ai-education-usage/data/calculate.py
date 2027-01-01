"""Recalculates the figures in "How people use Claude for education" from Anthropic's published data.

Download three files from https://huggingface.co/datasets/Anthropic/EconomicIndex into one folder:
  release_2026_01_15/data/intermediate/aei_raw_claude_ai_2025-11-13_to_2025-11-20.csv
  release_2026_01_15/data/intermediate/aei_raw_1p_api_2025-11-13_to_2025-11-20.csv
  release_2025_09_15/data/intermediate/onet_task_statements.csv
Then run: python3 calculate.py <that folder>

It prints the figures as JSON. Only Python's standard library is needed.
"""
import csv, json, sys
from collections import defaultdict
from pathlib import Path

FOLDER = Path(sys.argv[1])
HIDDEN = ("none", "not_classified")  # no matching task, or withheld to protect privacy
GROUPS = {"1": "Postsecondary", "2": "K-12 Teachers", "3": "Other Teachers", "4": "Library", "9": "Edu Support"}


def clean(task):
    return task.strip().lower().rstrip(".").strip()


# An education task is one that O*NET lists under a job whose code starts with 25.
# A task listed under jobs in two education groups goes in the group with the lower code.
codes, wording = defaultdict(set), {}
for row in csv.DictReader(open(FOLDER / "onet_task_statements.csv", encoding="utf-8")):
    if row["O*NET-SOC Code"].startswith("25-"):
        codes[clean(row["Task"])].add(row["O*NET-SOC Code"])
        wording[clean(row["Task"])] = row["Task"].strip().rstrip(".")
group_of = {task: GROUPS[min(c)[3]] for task, c in codes.items()}


def load(name):
    data = defaultdict(dict)
    for row in csv.DictReader(open(FOLDER / name, encoding="utf-8")):
        if row["variable"].endswith("_count") and row["geography"] in ("global", "country"):
            data[row["geo_id"], row["facet"]][row["cluster_name"]] = float(row["value"])
    return data


def shares(counts):
    """Percentages of the conversations that were given an answer."""
    kept = {k: v for k, v in counts.items() if k not in HIDDEN}
    return {k: 100 * v / sum(kept.values()) for k, v in kept.items()}


def by_task(data, question, tasks):
    """Averages the percentages of several tasks. A task with more conversations counts for more."""
    answers, volume = defaultdict(dict), data["GLOBAL", "onet_task"]
    for name, value in data["GLOBAL", "onet_task::" + question].items():
        task, answer = name.rsplit("::", 1)
        if task in tasks:
            answers[task][answer] = value
    total, result, used = 0, defaultdict(float), 0
    for task, counts in answers.items():
        if any(k not in HIDDEN for k in counts):
            used, total = used + 1, total + volume[task]
            for answer, share in shares(counts).items():
                result[answer] += volume[task] * share
    return {k: round(v / total, 2) for k, v in result.items()}, used


app, api = load("aei_raw_claude_ai_2025-11-13_to_2025-11-20.csv"), load("aei_raw_1p_api_2025-11-13_to_2025-11-20.csv")
volume = app["GLOBAL", "onet_task"]
education = {t for t in volume if clean(t) in codes}
whole = lambda question: {k: round(v, 2) for k, v in shares(app["GLOBAL", question]).items()}

groups = {}
for name in GROUPS.values():
    tasks = {t for t in education if group_of[clean(t)] == name}
    success, used = by_task(app, "task_success", tasks)
    groups[name] = {"tasks": len(tasks), "conversations": sum(volume[t] for t in tasks), "patterns": by_task(app, "collaboration", tasks)[0], "completed": success["yes"], "tasks_with_a_completed_figure": used}

countries = []
for (place, facet), counts in app.items():
    if facet == "onet_task" and place != "GLOBAL":
        total = sum(counts.values())
        pc = lambda keys: round(100 * sum(counts.get(k, 0) for k in keys) / total, 2)
        countries.append({"code": place, "conversations": int(total), "education": pc([t for t in counts if clean(t) in codes]), "no_task_shown": pc(HIDDEN)})
countries.sort(key=lambda c: -c["education"])

purposes = defaultdict(float)
for name, value in app["GLOBAL", "onet_task::use_case"].items():
    task, answer = name.rsplit("::", 1)
    if answer == "coursework":
        purposes["education" if task in education else "other"] += value

top = []
for task in sorted(education, key=lambda t: -volume[t])[:10]:
    top.append({"task": wording[clean(task)], "group": group_of[clean(task)], "conversations": volume[task], "purpose": by_task(app, "use_case", {task})[0], "completed": by_task(app, "task_success", {task})[0].get("yes")})

print(json.dumps({
    "conversations": sum(volume.values()),
    "tasks": len([t for t in volume if t not in HIDDEN]),
    "education_tasks": len(education),
    "education_conversations": sum(volume[t] for t in education),
    "purpose": {"education": by_task(app, "use_case", education)[0], "all": whole("use_case")},
    "patterns": {"education": by_task(app, "collaboration", education)[0], "all": whole("collaboration"), "education_through_the_api": by_task(api, "collaboration", {t for t in api["GLOBAL", "onet_task"] if clean(t) in codes})[0]},
    "completed": {"education": by_task(app, "task_success", education)[0]["yes"], "all": whole("task_success")["yes"]},
    "groups": groups,
    "coursework_conversations": purposes,
    "top_tasks": top,
    "countries": countries,
}, indent=1, ensure_ascii=False))
