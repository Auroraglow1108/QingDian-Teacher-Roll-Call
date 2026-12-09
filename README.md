# 清点教师点名助手 1.1.2

Windows 本地点名工具。可以导入 Excel 或 CSV 名单、核对姓名及班级、随机抽签、单独点名和标记考勤。程序使用 SQLite 在当前用户的电脑上保存名单和记录。

## 从源码运行

在源码目录用 Python 3.13 运行以下命令。

    python -m pip install -r requirements.txt
    python run_app.py

## 测试和打包

    python -m pip install pytest==9.1.1 pyinstaller==6.22.2
    python -m pytest -q
    python build_icon.py
    python -m PyInstaller --noconfirm qingdian_v1_1_onefile.spec

生成的 Windows 程序位于 dist 目录。使用说明见《使用说明.txt》。

## 源码来源

Python 源码、测试、图标生成脚本、版本资料和使用说明来自 v1.1.2 的原开发记录。恢复时将 PyInstaller 配置中的绝对路径改为配置文件所在目录，并补充了依赖表和这份说明。
