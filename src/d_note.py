import json
import os
import sqlite3
import sys
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime


DB_FILE = "notes.db"
DATA_FILE = DB_FILE
LEGACY_JSON_FILE = "notes.json"

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")


@dataclass
class Note:
    id: int
    title: str
    content: str
    category: str
    pinned: bool
    created_at: str
    updated_at: str


class NoteManager:
    def __init__(self, data_file=DB_FILE):
        self.data_file = data_file
        self.notes = []
        self.next_id = 1
        self.init_db()
        self.migrate_legacy_json()
        self.load()

    def connect(self):
        return sqlite3.connect(self.data_file)

    def init_db(self):
        with closing(self.connect()) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS notes (
                    id INTEGER PRIMARY KEY,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    category TEXT NOT NULL,
                    pinned INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def migrate_legacy_json(self):
        if self.data_file != DB_FILE or not os.path.exists(LEGACY_JSON_FILE):
            return
        with closing(self.connect()) as conn:
            count = conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
            if count:
                return
            try:
                with open(LEGACY_JSON_FILE, "r", encoding="utf-8") as f:
                    raw_notes = json.load(f)
                conn.executemany(
                    """
                    INSERT OR REPLACE INTO notes
                    (id, title, content, category, pinned, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            item["id"],
                            item["title"],
                            item["content"],
                            item.get("category") or "默认",
                            1 if item.get("pinned") else 0,
                            item["created_at"],
                            item["updated_at"],
                        )
                        for item in raw_notes
                    ],
                )
                conn.commit()
            except (json.JSONDecodeError, KeyError, TypeError, OSError):
                print("提示：旧版 notes.json 数据异常，已跳过迁移。")

    def load(self):
        with closing(self.connect()) as conn:
            rows = conn.execute(
                """
                SELECT id, title, content, category, pinned, created_at, updated_at
                FROM notes
                ORDER BY id
                """
            ).fetchall()
        self.notes = [
            Note(
                id=row[0],
                title=row[1],
                content=row[2],
                category=row[3],
                pinned=bool(row[4]),
                created_at=row[5],
                updated_at=row[6],
            )
            for row in rows
        ]
        self.next_id = max((note.id for note in self.notes), default=0) + 1

    def save(self):
        with closing(self.connect()) as conn:
            conn.execute("DELETE FROM notes")
            conn.executemany(
                """
                INSERT INTO notes
                (id, title, content, category, pinned, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        note.id,
                        note.title,
                        note.content,
                        note.category,
                        1 if note.pinned else 0,
                        note.created_at,
                        note.updated_at,
                    )
                    for note in self.notes
                ],
            )
            conn.commit()

    def add_note(self, title, content, category):
        now = current_time()
        note = Note(
            id=self.next_id,
            title=title,
            content=content,
            category=category or "默认",
            pinned=False,
            created_at=now,
            updated_at=now,
        )
        self.notes.append(note)
        self.next_id += 1
        self.save()
        return note

    def list_notes(self):
        return sorted(self.notes, key=lambda note: (not note.pinned, -note.id))

    def find_by_id(self, note_id):
        for note in self.notes:
            if note.id == note_id:
                return note
        return None

    def update_note(self, note_id, title, content, category):
        note = self.find_by_id(note_id)
        if note is None:
            return None
        note.title = title or note.title
        note.content = content or note.content
        note.category = category or note.category
        note.updated_at = current_time()
        self.save()
        return note

    def delete_note(self, note_id):
        note = self.find_by_id(note_id)
        if note is None:
            return False
        self.notes.remove(note)
        self.save()
        return True

    def search(self, keyword):
        keyword = keyword.lower()
        return [
            note
            for note in self.list_notes()
            if keyword in note.title.lower()
            or keyword in note.content.lower()
            or keyword in note.category.lower()
        ]

    def filter_by_category(self, category):
        return [
            note
            for note in self.list_notes()
            if note.category.lower() == category.lower()
        ]

    def toggle_pin(self, note_id):
        note = self.find_by_id(note_id)
        if note is None:
            return None
        note.pinned = not note.pinned
        note.updated_at = current_time()
        self.save()
        return note


def current_time():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def pause():
    input("\n按回车键返回主菜单...")


def read_required(prompt):
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("输入不能为空，请重新输入。")


def read_note_id():
    raw = input("请输入便签编号：").strip()
    if not raw.isdigit():
        print("编号必须是数字。")
        return None
    return int(raw)


def print_note(note):
    pin = "是" if note.pinned else "否"
    print("-" * 60)
    print(f"编号：{note.id}    置顶：{pin}    分类：{note.category}")
    print(f"标题：{note.title}")
    print(f"内容：{note.content}")
    print(f"创建时间：{note.created_at}")
    print(f"更新时间：{note.updated_at}")


def print_note_list(notes):
    if not notes:
        print("暂无便签。")
        return
    for note in notes:
        print_note(note)
    print("-" * 60)


def add_note_ui(manager):
    print("\n【新建便签】")
    title = read_required("标题：")
    content = read_required("内容：")
    category = input("分类（直接回车为默认）：").strip()
    note = manager.add_note(title, content, category)
    print(f"保存成功！新便签编号为 {note.id}。")


def edit_note_ui(manager):
    print("\n【编辑便签】")
    note_id = read_note_id()
    if note_id is None:
        return
    old_note = manager.find_by_id(note_id)
    if old_note is None:
        print("未找到该编号的便签。")
        return
    print("直接回车表示保留原内容。")
    title = input(f"标题（原：{old_note.title}）：").strip()
    content = input(f"内容（原：{old_note.content}）：").strip()
    category = input(f"分类（原：{old_note.category}）：").strip()
    manager.update_note(note_id, title, content, category)
    print("修改成功！")


def delete_note_ui(manager):
    print("\n【删除便签】")
    note_id = read_note_id()
    if note_id is None:
        return
    if manager.delete_note(note_id):
        print("删除成功！")
    else:
        print("未找到该编号的便签。")


def search_note_ui(manager):
    print("\n【搜索便签】")
    keyword = read_required("请输入关键词：")
    result = manager.search(keyword)
    print(f"共找到 {len(result)} 条结果：")
    print_note_list(result)


def category_filter_ui(manager):
    print("\n【分类查看】")
    category = read_required("请输入分类名称：")
    result = manager.filter_by_category(category)
    print(f"分类“{category}”下共有 {len(result)} 条便签：")
    print_note_list(result)


def toggle_pin_ui(manager):
    print("\n【置顶/取消置顶】")
    note_id = read_note_id()
    if note_id is None:
        return
    note = manager.toggle_pin(note_id)
    if note is None:
        print("未找到该编号的便签。")
        return
    status = "已置顶" if note.pinned else "已取消置顶"
    print(f"操作成功：{note.title} {status}。")


def show_menu():
    print("\n" + "=" * 60)
    print("D-note 小米便签系统")
    print("=" * 60)
    print("1. 新建便签")
    print("2. 查看全部便签")
    print("3. 编辑便签")
    print("4. 删除便签")
    print("5. 搜索便签")
    print("6. 按分类查看")
    print("7. 置顶/取消置顶")
    print("0. 退出系统")
    print("=" * 60)


def main():
    manager = NoteManager()
    while True:
        show_menu()
        choice = input("请选择功能：").strip()
        if choice == "1":
            add_note_ui(manager)
            pause()
        elif choice == "2":
            print("\n【全部便签】")
            print_note_list(manager.list_notes())
            pause()
        elif choice == "3":
            edit_note_ui(manager)
            pause()
        elif choice == "4":
            delete_note_ui(manager)
            pause()
        elif choice == "5":
            search_note_ui(manager)
            pause()
        elif choice == "6":
            category_filter_ui(manager)
            pause()
        elif choice == "7":
            toggle_pin_ui(manager)
            pause()
        elif choice == "0":
            print("感谢使用 D-note，再见！")
            break
        else:
            print("无效选项，请输入 0-7 之间的数字。")
            pause()


if __name__ == "__main__":
    main()
