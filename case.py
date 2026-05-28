#!/usr/bin/env python3
import argparse
import json
import os
import sys
from datetime import datetime

DATA_FILE = os.path.expanduser("~/.cases.json")

VALID_TYPES = ["婚姻家庭", "房产纠纷", "劳动争议", "刑事辩护", "合同纠纷", "其他"]
VALID_STATUSES = ["待立案", "进行中", "调解中", "已结案"]

STATUS_GROUPS = {
    "进行中": ["进行中", "调解中"],
    "已结案": ["已结案"],
    "待立案": ["待立案"],
}


def load_data():
    if not os.path.exists(DATA_FILE):
        return {"cases": [], "next_id": 1}
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return {"cases": [], "next_id": 1}


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def generate_id(data):
    case_id = data["next_id"]
    data["next_id"] += 1
    return case_id


def validate_type(case_type):
    if case_type not in VALID_TYPES:
        print(f"错误：案件类型必须是以下之一：{', '.join(VALID_TYPES)}", file=sys.stderr)
        sys.exit(1)


def validate_status(status):
    if status not in VALID_STATUSES:
        print(f"错误：状态必须是以下之一：{', '.join(VALID_STATUSES)}", file=sys.stderr)
        sys.exit(1)


def find_case(data, case_id):
    for case in data["cases"]:
        if case["id"] == case_id:
            return case
    return None


def cmd_add(args):
    validate_type(args.type)
    data = load_data()
    case_id = generate_id(data)
    case = {
        "id": case_id,
        "name": args.name,
        "client": args.client,
        "type": args.type,
        "lawyer": args.lawyer,
        "date": args.date,
        "status": "待立案",
        "notes": [],
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    data["cases"].append(case)
    save_data(data)
    print(f"案件已添加，ID: {case_id}")


def cmd_update(args):
    validate_status(args.status)
    data = load_data()
    case = find_case(data, args.id)
    if not case:
        print(f"错误：找不到 ID 为 {args.id} 的案件", file=sys.stderr)
        sys.exit(1)
    old_status = case["status"]
    case["status"] = args.status
    case["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    save_data(data)
    print(f"案件状态已更新：{old_status} → {args.status}")


def cmd_note(args):
    data = load_data()
    case = find_case(data, args.id)
    if not case:
        print(f"错误：找不到 ID 为 {args.id} 的案件", file=sys.stderr)
        sys.exit(1)
    note = {
        "content": args.content,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    case["notes"].append(note)
    case["updated_at"] = note["timestamp"]
    save_data(data)
    print("备注已添加")


def cmd_list(args):
    data = load_data()
    if not data["cases"]:
        print("暂无案件")
        return

    grouped = {}
    for group_name, statuses in STATUS_GROUPS.items():
        grouped[group_name] = [c for c in data["cases"] if c["status"] in statuses]

    for group_name in ["进行中", "待立案", "已结案"]:
        cases = grouped[group_name]
        if cases:
            print(f"\n【{group_name}】")
            for case in cases:
                print(f"  {case['id']:3d} | {case['name']} | {case['type']} | {case['lawyer']} | {case['date']}")


def cmd_show(args):
    data = load_data()
    case = find_case(data, args.id)
    if not case:
        print(f"错误：找不到 ID 为 {args.id} 的案件", file=sys.stderr)
        sys.exit(1)

    print(f"案件 ID: {case['id']}")
    print(f"案件名称: {case['name']}")
    print(f"当事人: {case['client']}")
    print(f"案件类型: {case['type']}")
    print(f"负责律师: {case['lawyer']}")
    print(f"立案日期: {case['date']}")
    print(f"当前状态: {case['status']}")
    print(f"创建时间: {case['created_at']}")
    if "updated_at" in case:
        print(f"更新时间: {case['updated_at']}")
    print()
    if case["notes"]:
        notes = case["notes"]
        total = len(notes)
        if not args.all and total > 20:
            print(f"备注记录 (共 {total} 条，显示最近 20 条，加 --all 查看全部):")
            display_notes = notes[-20:]
            start_num = total - 19
        else:
            print(f"备注记录 (共 {total} 条):")
            display_notes = notes
            start_num = 1
        for i, note in enumerate(display_notes, start_num):
            print(f"  {i}. [{note['timestamp']}] {note['content']}")
    else:
        print("暂无备注")


def main():
    parser = argparse.ArgumentParser(description="案件管理工具")
    subparsers = parser.add_subparsers(dest="command", required=True)

    add_parser = subparsers.add_parser("add", help="添加新案件")
    add_parser.add_argument("name", help="案件名称")
    add_parser.add_argument("--client", required=True, help="当事人")
    add_parser.add_argument("--type", required=True, choices=VALID_TYPES, help="案件类型")
    add_parser.add_argument("--lawyer", required=True, help="负责律师")
    add_parser.add_argument("--date", required=True, help="立案日期 (YYYY-MM-DD)")
    add_parser.set_defaults(func=cmd_add)

    update_parser = subparsers.add_parser("update", help="更新案件状态")
    update_parser.add_argument("id", type=int, help="案件ID")
    update_parser.add_argument("--status", required=True, choices=VALID_STATUSES, help="新状态")
    update_parser.set_defaults(func=cmd_update)

    note_parser = subparsers.add_parser("note", help="添加案件备注")
    note_parser.add_argument("id", type=int, help="案件ID")
    note_parser.add_argument("content", help="备注内容")
    note_parser.set_defaults(func=cmd_note)

    list_parser = subparsers.add_parser("list", help="列出所有案件")
    list_parser.set_defaults(func=cmd_list)

    show_parser = subparsers.add_parser("show", help="显示案件详情")
    show_parser.add_argument("id", type=int, help="案件ID")
    show_parser.add_argument("--all", action="store_true", help="显示全部备注")
    show_parser.set_defaults(func=cmd_show)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
