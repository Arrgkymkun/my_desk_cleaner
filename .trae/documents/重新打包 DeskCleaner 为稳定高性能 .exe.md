## 问题复盘
- 启动慢：使用单文件（onefile）每次运行都需解压到临时目录，且打包时“收集全部 PySide6”导致体积大与加载开销。
- 刷新无效/不显示图标：打包后运行时数据目录指向临时路径，`shortcuts/` 与 `icons/` 不在稳定位置，UI刷新看不到效果。
- 无日志：`-w/--noconsole` 隐藏控制台，刷新过程不可见，易误判为无响应。

## 改进方案
- 构建两套版本：
  - Release：`--onedir`（启动更快），`--noconsole` 保持无控制台窗口。
  - Debug：`--onedir` + 控制台（便于查看刷新日志与排查问题）。
- 冻结环境数据路径：在打包运行（`sys.frozen`）时，将 `project_root` 统一指向 `%APPDATA%\DeskCleaner`，保证 `shortcuts/`、`icons/`、`icons_map.json` 存储稳定、可写。
- 精简 PySide6：不再使用 `--collect-all PySide6`；通过 `--exclude-module` 移除未使用的模块（如 Qt3D、QML/Quick、Multimedia、Help、GraphsWidgets、Location、Positioning、HttpServer 等）。
- 保持 pywin32 相关隐藏导入：`win32api`、`win32gui`、`win32con`、`win32com.client`。
- 可选：若必须单文件，增加 `--runtime-tmpdir "%APPDATA%\\DeskCleaner\\_tmp"`，但仍建议使用 `--onedir` 优先。

## 修改与打包步骤
- 代码调整（1项）：
  - 在 UI 启动处（`ui/run.py`）判定 `sys.frozen` 时，将 `project_root` 设置为 `%APPDATA%\DeskCleaner`（首次运行自动创建）。
- Release 构建命令（示例）：
  - `pyinstaller -w --onedir -n DeskCleaner desk_cleaner.py --hidden-import win32api --hidden-import win32gui --hidden-import win32con --hidden-import win32com.client --exclude-module PySide6.Qt3DCore --exclude-module PySide6.Qt3DAnimation --exclude-module PySide6.Qt3DRender --exclude-module PySide6.Qt3DExtras --exclude-module PySide6.Qt3DInput --exclude-module PySide6.Qt3DLogic --exclude-module PySide6.QtQml --exclude-module PySide6.QtQuick --exclude-module PySide6.QtQuickWidgets --exclude-module PySide6.QtMultimedia --exclude-module PySide6.QtMultimediaWidgets --exclude-module PySide6.QtHelp --exclude-module PySide6.QtGraphsWidgets --exclude-module PySide6.QtLocation --exclude-module PySide6.QtPositioning --exclude-module PySide6.QtHttpServer`
- Debug 构建命令（示例）：
  - `pyinstaller --onedir -n DeskCleanerDebug desk_cleaner.py --hidden-import win32api --hidden-import win32gui --hidden-import win32con --hidden-import win32com.client`（不排除模块也可，但建议相同排除项）
- 可选单文件：
  - `pyinstaller -F -w -n DeskCleaner desk_cleaner.py --runtime-tmpdir "%APPDATA%\\DeskCleaner\\_tmp" [同样的 hidden-import 与 exclude-module]`

## 验证清单
- 启动时间：对比 `onefile` 与 `onedir` 的启动耗时，应显著改善。
- 刷新功能：点击刷新后，检查 `%APPDATA%\DeskCleaner\shortcuts` 与 `%APPDATA%\DeskCleaner\icons` 变化；UI列表应更新显示 PNG 图标。
- 映射文件：确认 `%APPDATA%\DeskCleaner\ui\icons_map.json` 被更新且点击图标能启动对应 `.lnk`。
- Debug 日志：在 Debug 版控制台观察 `syncProgress` 输出，确保进度与错误可见。

## 交付物
- `dist/DeskCleaner/`（Release 目录，包含 `DeskCleaner.exe`）
- `dist/DeskCleanerDebug/`（Debug 目录，包含 `DeskCleanerDebug.exe`）
- 已固定版本的 `requirements.txt`（当前为 `PySide6==6.10.1`, `pillow==12.0.0`, `pywin32==311`）

## 风险与说明
- 防病毒软件可能对单文件可执行的临时解压行为更敏感；优先使用 `--onedir`。
- 精简模块后如出现缺包提示，按需放宽 `exclude-module` 列表。
- 数据目录改为 `%APPDATA%` 后，图标与快捷方式不再写入项目根；请以此为准进行检查与分发。

请确认以上方案。我将据此完成代码调整与两套 .exe 的重新打包，并进行启动与刷新验证。