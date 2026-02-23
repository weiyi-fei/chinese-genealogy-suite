# 族谱思维导图系统

一个使用 Python 和 tkinter 构建的桌面应用程序，用于创建、管理和可视化您的家族谱系。

## ✨ 主要功能

- **可视化族谱:** 以思维导图的形式直观地展示家族关系。
- **详细信息管理:** 录入和编辑每个家庭成员的详细信息（姓名、性别、生卒、居住地、肖像、生平等）。
- **配偶管理:** 支持为单个成员添加和管理多个配偶。
- **村落管理:** 记录与家族相关的村落信息，并在地图上进行可视化。
- **数据持久化:** 所有数据都保存在一个 SQLite 数据库文件 (`family_tree.db`) 中。
- **高度可定制:** 通过 `deployment_config.json` 文件可以自定义应用程序的外观（字体、颜色、节点大小等）。
- **导入/导出:** 支持将族谱数据导出为多种格式。

## 🚀 快速开始

### 环境要求

- Python 3.8+
- `tkinter` (通常随 Python 一起安装)

### 安装与运行

1.  **克隆仓库**
    ```bash
    git clone https://github.com/weiyi-fei/chinese-genealogy-suite.git
    cd family-tree
    ```

2.  **创建并激活虚拟环境**
    ```bash
    # Linux / macOS
    python3 -m venv .venv
    source .venv/bin/activate

    # Windows
    python -m venv .venv
    .venv\Scripts\activate
    ```

3.  **安装依赖**
    ```bash
    pip install -r requirements.txt
    ```

4.  **运行程序**
    ```bash
    python main.py
    ```

## 项目结构

```
/
├── main.py                    # 应用程序主入口
├── database.py                # 数据库管理 (SQLite)
├── config_manager.py          # 配置文件管理
├── requirements.txt           # Python 依赖
├── family_tree.db             # 默认数据库文件
├── deployment_config.json     # 默认配置文件
├── data_entry_form.py         # 人物信息录入界面
├── village_form.py            # 村落信息录入界面
├── images/                    # 示例图片
└── ...                        # 其他辅助模块和资源
```

## 🤝 贡献

欢迎任何形式的贡献！如果您有任何想法、建议或发现任何错误，请随时[提交一个 Issue](https://github.com/weiyi-fei/chinese-genealogy-suite.git)。

## 📄 许可证

该项目使用 MIT 许可证。
