# 01 安装与权限

## 1. 版本选择

目前最常用、兼容性最好的仍是 zeas2 的 **Kirikiroid2 1.3.9**（2018 年发布，最后稳定版）：

- Releases：<https://github.com/zeas2/Kirikiroid2/releases/tag/1.3.9>
- 文件名：`Kirikiroid2_1.3.9.apk`
- 包名：`org.tvp.kirikiri2_free_10309`
- 大小：约 30.8MB
- 原生库：`arm64-v8a`、`armeabi-v7a`（没有 x86）

> 它只支持 **KiriKiri2（TVP/KAG）**，不支持 KiriKiri Z（krkrz）游戏。  
> 判断方法：游戏目录里有 `data.xp3` + `plugin/*.dll`，且 exe 较老，通常是 KiriKiri2；KiriKiri Z 常见 `*.xp3` + `*.dll` 但版本信息里带 `KiriKiriZ`。

## 2. 安装

```text
下载 APK → 点击安装 → 允许“安装未知应用”
```

Android 13/14/15/16 实测仍可安装。若系统提示“应用来源未知”，在安装界面右上角进入设置，允许当前文件管理器或浏览器安装即可。

PowerShell / adb 方式：

```bash
adb install -r Kirikiroid2_1.3.9.apk
```

Android 11+ 的 `adb install` 不要直接读 `/sdcard` 路径，先复制到 `/data/local/tmp`：

```bash
adb push Kirikiroid2_1.3.9.apk /data/local/tmp/
adb shell pm install -r /data/local/tmp/Kirikiroid2_1.3.9.apk
```

## 3. 存储权限

Kirikiroid2 的目标 SDK 很老，系统会按“旧版存储”处理。正常情况下打开就能看到 `/sdcard`。

如果打开后**文件列表是空的**：

1. 系统设置 → 应用 → Kirikiroid2 → 权限 → 文件和媒体 → 允许管理所有文件；
2. 或在“应用信息”里找 **“所有文件访问权限”** 并打开；
3. 仍不行时，用 adb 授予：

   ```bash
   adb shell appops set org.tvp.kirikiri2_free_10309 MANAGE_EXTERNAL_STORAGE allow
   adb shell pm grant org.tvp.kirikiri2_free_10309 android.permission.READ_EXTERNAL_STORAGE
   adb shell pm grant org.tvp.kirikiri2_free_10309 android.permission.WRITE_EXTERNAL_STORAGE
   ```

4. 部分机型还需要在“权限 → 存储”里选择“允许管理所有文件”，而不是“仅媒体”。

## 4. 兼容性提示

- **32 位库**：APK 自带 `armeabi-v7a`，纯 64 位 ROM（少数新旗舰）可能装不上或启动失败；本机 arm64 正常。
- **Android 14+ 的旧应用限制**：Kirikiroid2 targetSdk 很低，但实测 Android 16 可安装并运行。
- **不要装“修改版/加速版”**：网上很多二次打包版本带广告或 Hook，存档路径也可能不同，建议用官方 Release。
- 首次启动若提示“存储权限被拒绝”，退出重进一次即可。
