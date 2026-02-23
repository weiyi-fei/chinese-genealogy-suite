# Repository Guidelines

## 项目结构与模块组织
- 核心界面：`main.py` 提供 Tkinter 思维导图与节点操作；表单与弹窗集中在 `data_entry_form.py`、`village_form.py`、`family_generator_gui.py`、`startup_config_form.py`。
- 数据层：`database.py` 操作 SQLite；示例数据 `88.json`、`*.db`；转换与批处理脚本在 `convert_mm_to_db.py`、`batch_operations.py`、`sync_person_village_data.py`、`update_village_origin_location.py`。
- 配置与外观：`appearance_config.json`、`family_tree_config.json`、`deployment_config.json` 配合 `config_manager.py`、`config_launcher.py`；静态资源位于 `images/`。
- 辅助工具：重复校验 `duplicate_detector.py`/`duplicate_detector_gui.py`，图片处理 `portrait_utils.py`，提示逻辑 `smart_suggestions.py`，示例/启动脚本 `demo.py`、`start.py`。

## 构建、测试与开发命令
- 创建环境：`python -m venv .venv && source .venv/bin/activate`（Windows 使用 `.\.venv\Scripts\activate`）。
- 安装依赖：`pip install -r requirements.txt`（核心 Pillow，可选 `reportlab` 支持 PDF 导出）。
- 运行主程序：`python main.py`；快捷启动示例：`python start.py`。
- 数据转换示例：`python convert_mm_to_db.py 韦氏山涛.mm 韦氏山涛_v2.db`（按需替换路径）。
- 当前无自动化测试命令，新增测试请放入 `tests/` 或独立脚本并更新本节说明。

## 代码风格与命名规范
- 遵循 PEP 8，4 空格缩进；类名 PascalCase，函数/变量 snake_case，常量全大写。
- UI 文案与注释以简洁中文为主；配置键名与 JSON 字段使用小写加下划线。
- 界面样式集中在 `appearance_settings.py` 与 `config_manager.py`，调整前先查已有键值并复用。

## 测试指南
- 核心手工流程：启动 `main.py`，加载/创建族谱，新增/编辑/删除成员，录入配偶与村落颜色，导入/导出 JSON 或 SQLite。
- 修改数据库或布局逻辑后，用 `88.json` 或现有 `*.db` 验证保存、重启后的展示一致；检查批量操作与重复检测（`duplicate_detector_gui.py`）能否正常完成。
- 建议补充轻量脚本覆盖 `FamilyTreeDB` 读写、`TreeNode` 布局函数的边界条件，命名格式 `test_*.py`。

## 提交与合并请求指南
- 提交信息使用约定式前缀：`feat: `、`fix: `、`docs: `、`style: `、`refactor: `、`test: `、`chore: `，后接简要中文摘要。
- PR 需说明变更目的、主要修改点、影响范围/兼容性；GUI 相关附前后截图或录屏，并关联 Issue。
- 涉及数据文件时声明是否可公开，避免提交含个人隐私的族谱，必要时提供脱敏样例。

## 安全与配置提示
- SQLite 数据与导入导出文件默认存放于仓库根目录，提交前确认是否需要 `.gitignore` 保护私有族谱。
- 调整配置前备份 `appearance_config.json`、`family_tree_config.json`；部署参数集中于 `deployment_config.json`，修改后在 PR 描述中写明默认值与差异。
