import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.d_note import NoteManager


class TestNoteManager(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.data_file = os.path.join(self.temp_dir.name, "notes.db")
        self.manager = NoteManager(self.data_file)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_add_note(self):
        note = self.manager.add_note("学习计划", "完成软件工程实验", "学习")

        self.assertEqual(note.id, 1)
        self.assertEqual(note.title, "学习计划")
        self.assertEqual(note.content, "完成软件工程实验")
        self.assertEqual(note.category, "学习")
        self.assertFalse(note.pinned)
        self.assertEqual(len(self.manager.notes), 1)

    def test_update_note(self):
        note = self.manager.add_note("旧标题", "旧内容", "学习")

        updated = self.manager.update_note(note.id, "新标题", "新内容", "实验")

        self.assertIsNotNone(updated)
        self.assertEqual(updated.title, "新标题")
        self.assertEqual(updated.content, "新内容")
        self.assertEqual(updated.category, "实验")

    def test_delete_note(self):
        note = self.manager.add_note("待删除便签", "测试删除功能", "测试")

        result = self.manager.delete_note(note.id)

        self.assertTrue(result)
        self.assertEqual(len(self.manager.notes), 0)
        self.assertIsNone(self.manager.find_by_id(note.id))

    def test_search_note(self):
        self.manager.add_note("Python学习", "单元测试内容", "学习")
        self.manager.add_note("生活记录", "今天完成实验", "生活")

        result = self.manager.search("Python")

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].title, "Python学习")

    def test_filter_by_category(self):
        self.manager.add_note("实验一", "Git使用", "实验")
        self.manager.add_note("随手记", "生活内容", "生活")

        result = self.manager.filter_by_category("实验")

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].category, "实验")

    def test_toggle_pin_and_list_order(self):
        note1 = self.manager.add_note("普通便签", "内容1", "默认")
        note2 = self.manager.add_note("置顶便签", "内容2", "默认")

        self.manager.toggle_pin(note2.id)
        notes = self.manager.list_notes()

        self.assertTrue(note2.pinned)
        self.assertEqual(notes[0].id, note2.id)
        self.assertEqual(notes[1].id, note1.id)


if __name__ == "__main__":
    unittest.main()
