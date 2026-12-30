"""AA verification records. Run from repository root with Python 3.9+."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

PLAN = [
    "記録者・版",
    "当初の命題",
    "今回の範囲",
    "成立条件",
    "反例・停止条件",
    "引継ぎと未成立",
    "数論媒質と空間媒質",
    "IKERU TABLE",
    "BG-Sync",
    "第二層・Select",
    "人間・AIの事前選択",
    "盲点・対照・費用",
    "独立確認"
]
RESULT = [
    "元の成立条件での判定", "根拠・再現手順", "観測と選択の履歴",
    "各機構の実使用と人間・AIの介入", "未成立・盲点・次への引継ぎ",
    "独立確認と限界", "条件変更・訂正の有無と理由", "保持費用と結論の範囲",
]


def git(*args):
    return subprocess.check_output(["git", *args])


def write_new(path, obj):
    with path.open("x", encoding="utf8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")


def validate(raw, fields):
    obj = json.loads(raw)
    if not isinstance(obj, dict):
        raise ValueError("JSON object required")
    for key in fields:
        s = obj.get(key)
        if not isinstance(s, str) or s.strip().lower() in {
            "", "todo", "tbd", "未記入", "未定", "-", "なし", "n/a"
        }:
            raise ValueError("記入または理由が必要です " + key)
    return obj


def run(mode, name):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", name):
        raise ValueError("invalid record name")
    folder = Path("aa_protocol/records") / name
    plan, result = folder / "plan.json", folder / "result.json"
    if mode == "init":
        folder.mkdir(parents=True, exist_ok=True)
        write_new(plan, dict.fromkeys(PLAN, ""))
        return
    raw = plan.read_bytes()
    validate(raw, PLAN)
    digest = hashlib.sha256(raw).hexdigest()
    head = git("rev-parse", "HEAD").decode().strip()
    if git("show", head + ":" + plan.as_posix()) != raw:
        raise ValueError("未コミットの計画変更があります")
    first = git("log", "--diff-filter=A", "--format=%H", "--", plan.as_posix()).decode().splitlines()
    if len(first) != 1 or git("show", first[0] + ":" + plan.as_posix()) != raw:
        raise ValueError("初回登録から計画が変更されています。新しい識別子を使ってください")
    if mode == "before" and not result.exists():
        write_new(result, {"plan_commit": head, "sha256": digest,
                           **dict.fromkeys(RESULT, "")})
    record = validate(result.read_bytes(), ["plan_commit", "sha256"])
    ref = record["plan_commit"]
    if not re.fullmatch(r"[a-f0-9]{40}", ref):
        raise ValueError("invalid commit")
    git("merge-base", "--is-ancestor", ref, head)
    if git("show", ref + ":" + plan.as_posix()) != raw or record["sha256"] != digest:
        raise ValueError("計画が変わりました。旧記録を参照する別の識別子を使ってください")
    if mode == "after":
        validate(result.read_bytes(), RESULT)
    print(mode, name, "記録照合済み", ref)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["init", "before", "after"])
    parser.add_argument("name")
    args = parser.parse_args()
    try:
        run(args.mode, args.name)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, str(exc) + "\n")
