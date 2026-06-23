# D-note 小米便签系统实验仓库

本仓库用于软件工程课程实验，项目按 Git 使用要求整理：

- `src/`：小组源代码与网页文件。
- `tests/`：单元测试代码。
- `doc/`：实验报告、截图、模板和开发过程文档。
- `scripts/`：运行或辅助脚本。

## 数据存储

- Python 版便签系统使用 SQLite 数据库，数据库文件为 `notes.db`。
- 首次运行 Python 程序时，如果根目录存在旧版 `notes.json`，系统会自动将旧数据迁移到 `notes.db`。
- 网页版 `src/d_note.html` 是本地静态页面，仍使用浏览器 `localStorage` 保存网页端数据。

## 运行方式

网页端：

```bat
scripts\run_d_note.bat
```

Python 命令行端：

```powershell
python src\d_note.py
```

单元测试：

```powershell
python -m unittest discover -s tests -v
```
