# 02 运行游戏与目录结构

## 1. 游戏目录长什么样

典型 KiriKiri2 游戏：

```text
GameDir/
├── data.xp3          # 主归档（脚本、图片、音频大多在里面）
├── maiden.exe        # Windows 启动器（Android 上不需要）
├── エンジン設定.exe    # Windows 配置工具（Android 上不需要）
├── plugin/           # Windows DLL 插件
│   ├── agg.dll
│   ├── addFont.dll
│   └── ...
├── savedata/         # 存档目录（可能原本为空）
└── 补丁/              # 汉化或修正补丁
```

Android 上只需要：

- `data.xp3`（必需）
- 与它同级的 `plugin/`、`savedata/`、补丁文件（可选）
- **不需要** `.exe`，也不需要 Windows 的 DLL 能被加载——Kirikiroid2 内置了常用插件的 Android 实现

## 2. 推荐放置方式

```text
/sdcard/Games/MyGame/
├── data.xp3
├── plugin/
├── savedata/
└── patch/
```

建议：

- 路径尽量用英文、数字、下划线；
- 不要放在 `Android/data` 或 `Android/obb` 下（Android 11+ 文件管理器/运行器访问受限）；
- 不要放在需要 root 才能读的目录；
- 目录层级不要太深。

## 3. 加载步骤

1. 打开 Kirikiroid2；
2. 默认进入 `/sdcard`（或上次所在目录）；
3. 进入游戏目录；
4. 点击 `data.xp3`；
5. 若弹出“选择启动脚本”，选 `startup.tjs` 或直接确认；
6. 游戏开始后，触摸屏映射为鼠标：
   - 单指点击 = 左键
   - 双指点击 = 右键（部分版本）
   - 双指滑动 / 三指 = 呼出 Kirikiroid2 菜单（版本不同略有差异）

## 4. 存档

- 默认写入游戏目录下的 `savedata/`；
- 如果游戏把存档写在 `data.xp3` 同级目录，确保该目录**可写**；
- 换机迁移时，连同 `savedata/` 一起复制；
- Kirikiroid2 自己的菜单位置（存档/读档/设置）由它维护，和游戏内存档是两套东西。

## 5. 汉化补丁

常见汉化补丁有两种：

1. **替换 `data.xp3`**：直接用汉化后的 `data.xp3` 覆盖原文件；
2. **外挂补丁**：补丁目录里放 `*.xp3` 或 `*.tjs`，按补丁说明放到游戏根目录。

注意：

- 补丁如果是 Windows 的 `.exe` 安装器，Android 上无法运行，需要在电脑上打完补丁再整体拷贝；
- 补丁依赖的字体（`addFont.dll`）在 Kirikiroid2 上通常由内置字体模块处理；若出现方块字，见 [04-faq.md](04-faq.md)；
- 打完补丁后如果启动黑屏，先把补丁移走验证原版能否启动，以区分“补丁问题”还是“运行器问题”。

## 6. 不能运行的情况

以下情况 Kirikiroid2 基本无解，需要换方案：

- 游戏是 **KiriKiri Z（krkrz）** 编译的；
- 游戏依赖 Kirikiroid2 未实现的冷门插件（如某些 DRM、在线验证、特殊视频解码）；
- 游戏使用 `win32ole.dll` 做 Windows 专属功能；
- 游戏需要 DirectX/Windows API 的 3D 渲染。