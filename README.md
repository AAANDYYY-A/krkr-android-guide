# KiriKiri 游戏 Android 运行指南（Kirikiroid2）

在 Android 手机上运行 **KiriKiri2 / KAG** 游戏的实测记录与工具集。

> 本仓库**不包含任何游戏本体、图片、音频或剧本**。请自行准备你拥有合法使用权的游戏文件。
> 仓库内容：安装与运行步骤、常见问题、XP3 归档读取工具。

## 实测环境

| 项目 | 值 |
|---|---|
| 手机系统 | Android 16（SDK 36），arm64-v8a |
| 运行器 | Kirikiroid2 1.3.9（`org.tvp.kirikiri2_free_10309`） |
| 游戏引擎 | KiriKiri2 / KAG3（`data.xp3` 约 376MB，1786 个条目） |
| 归档特征 | zlib 压缩索引，插件含 `agg.dll`、`addFont.dll`、`csvParser.dll` 等 |
| 结果 | 安装、启动、加载 `data.xp3`、显示正文均正常 |

## 快速开始

1. **下载 Kirikiroid2**  
   <https://github.com/zeas2/Kirikiroid2/releases/tag/1.3.9>  
   文件：`Kirikiroid2_1.3.9.apk`（约 30.8MB，含 arm64-v8a / armeabi-v7a）

2. **安装 APK**  
   允许“安装未知应用”。老 APK 在 Android 13+ 仍可安装，实测 Android 16 正常。

3. **放置游戏**  
   建议用纯英文/数字路径，避免个别 ROM 对中文路径处理异常：

   ```text
   /sdcard/Games/MyGame/
   ├── data.xp3
   ├── plugin/          （可选，Windows DLL 不会被 Android 加载）
   ├── savedata/        （存档，自动生成亦可）
   └── 其他随附文件
   ```

4. **加载游戏**  
   打开 Kirikiroid2 → 进入游戏目录 → 点击 `data.xp3`（或 `startup.tjs` 所在归档）→ 启动。

5. **横屏 / 全屏**  
   游戏通常会自动横屏。若出现上下分屏、只占半屏，见 [docs/03-display.md](docs/03-display.md)。

## 文档

- [01 安装与权限](docs/01-install.md)
- [02 运行游戏与目录结构](docs/02-run-game.md)
- [03 横屏、全屏与分屏](docs/03-display.md)
- [04 常见问题](docs/04-faq.md)
- [05 XP3 归档格式与解包](docs/05-xp3.md)

## 工具

`tools/xp3_extract.py`：纯 Python 的 XP3 读取/解包工具，兼容“标准索引”和“zlib 压缩索引”两种归档。

```bash
python3 tools/xp3_extract.py info    game.xp3
python3 tools/xp3_extract.py list    game.xp3
python3 tools/xp3_extract.py cat     game.xp3 startup.tjs
python3 tools/xp3_extract.py extract game.xp3 out_dir --filter system/
python3 tools/xp3_extract.py grep    game.xp3 "关键字" --ext tjs,ks,txt
```

只读，不修改归档；解包结果请自行确认版权与使用范围。

## 免责声明

- Kirikiroid2 版权归其作者所有，本仓库仅提供使用说明与自有脚本。
- 请勿将商业游戏资源上传到本仓库或用于分发。
- 因使用本指南造成的存档丢失、设备异常等问题，作者不承担责任。
