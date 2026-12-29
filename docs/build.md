# 从源码构建

[主页](../README.md)　／　[使用说明](guide.md)　／　[验证范围](verification.md)　／　[制作与致谢](../CREDITS.md)

玩家请直接使用[离线安装器](https://github.com/RinDio173/Yozora/releases/tag/v1.1.0)。以下开发工具、构建缓存及下载步骤只在从源码构建时使用。本页供希望检查输入、复现构建或维护源代码的读者使用。

## 重建开发用生成器

在 Windows x64 上准备 Python 3.10 以上版本和带 64 位 C# 编译器的 .NET Framework 4.x。系统需要可访问 `Framework64\v4.0.30319\csc.exe`。在干净的仓库根目录运行以下命令。

```powershell
python .\make_builder.py
.\dist\Yozora-Builder-1.1.0-win-x64.exe --help
```

此步骤只使用标准库和系统编译器。`make_builder.py` 把 `src` 下的构建源文件、输入清单、`CREDITS.md` 和 `docs/licenses` 的许可文件打包成内嵌资源，再编译 `Bootstrap.cs`。请使用干净的源码目录，不要把个人素材或本地脚本放进 `src`。

## 命令行生成离线安装器

在游戏目录外运行生成器。为源码构建单独预留约 5 GB 临时空间。首次构建需要取得 [downloads.tsv](../src/downloads.tsv) 中缺失的工具、字体和对照底稿，发布的 Setup 不包含这个下载流程。把下面的示例路径换成本机路径。自动获取模式需要 Windows 自带的 `tar.exe` 能够解开 7z。两个上游发布包的 URL 及 SHA-256 固定在 `Bootstrap.cs` 的 `ReferencePacks` 中。

```powershell
$builder = '.\dist\Yozora-Builder-1.1.0-win-x64.exe'
$game = 'D:\SteamLibrary\steamapps\common\WITCH ON THE HOLY NIGHT'
& $builder --batch --game $game --fetch
```

也可指定已解压的两个上游包。此方式仍会按清单补齐缺失的构建工具。想完全断网构建时，请准备好校验缓存并加 `--offline`。

```powershell
$chs = 'D:\Sources\WoH_CHS-2.0.0-x64'
$reader = 'D:\Sources\Mahoyo-Reader-Windows-Full\魔夜读本安装器.exe'
& $builder --batch --game $game --chs $chs --reader $reader
```

- `--offline` 只使用生成器旁的 `Yozora-Cache`。缺项或校验失败会停止。`--fetch --offline` 需要缓存中已有两份上游原包。
- 简中补字使用固定版本的 Source Han Serif SC Bold，繁中正文和补字使用 TC Bold。OpenCC 仅用于构建繁中词卡标签与释义。剧本来自本机的 `script_text_zt.ctd`。
- `--font` 可以指定 Noto Serif SC 可变字体的本地路径。缺省优先读取 Windows 字体目录的 `NotoSerifSC-VF.ttf`，缺失时按清单获取备用字体。
- 文件名、下载地址、输入校验值见 [downloads.tsv](../src/downloads.tsv) 和 [inputs.json](../src/inputs.json)。资料校验涉及游戏主程序、字体、剧本、文字、章节资源，以及澄空包内的译文与字库、读本的两份内嵌资料。
- 程序返回 0 表示完成，1 表示在选择模式时退出，2 表示选取文件中止或构建出错。已有同名离线安装器时不会覆盖，请先单独保留该文件。
- 生成时不会启动澄空或读本安装器。上游学习资料仅作为数据文件解析。构建工具会在独立临时目录内运行。完成后只清理本次生成的临时目录。生成器外层保留下载缓存和生成结果。

成功后可在生成器旁找到 `Yozora-Setup-1.1.0-win-x64.exe`。它包含所有玩家所需资源，单独复制到其他装有相同版本原版游戏的 Windows x64 电脑即可使用。生成器本身不随 Release 提供。

## 各阶段的输入与输出

| 阶段 | 关键源码 | 用途 |
|---|---|---|
| 校验与提取 | `local_build.py`、`extract.py`、`unpack.py` | 核对文件版本，读取本机日文、字形、界面和原有演出标记 |
| 译文与注音 | `corrections.py`、`quotes.py`、`readings.py`、`proofread_ja.py`、`errata_zh.py`、`errata_ja.py` | 还原澄空字库映射，对齐文本编号，保留作者标注，应用校订 |
| 排版 | `layout.py`、`linebreaks.py`、`paired_breaks.py`、`tc_pairs.py`、`compact.py`、`chinese.py` | 简中、繁中分别生成对照正文、对照回看、中文正文和中文回看，每种语言各四组记录 |
| 原词与借读 | `loanwords.py`、`phrase_cards.py`、`studied.py` 与[配套词表](dictionary.md) | 结合场景编号识别片假名、分义和合并原作分段借读，保持正文排版独立 |
| 字形和词卡 | `make_files.py`、`traditional.py`、`tc_archive.py`、`serif.py`、`comp2.py`、`ui_cards.py` | 生成资源差异、字体描边、词卡图元和查词区域 |
| 检查 | `validate.py`、`check_cards.c` | 检查字形、标注、边界和两种含日文的模式与三档注音下的词卡位置 |
| 运行时 | `mod.c`、`book.h`、`reader_input.h`、`panelpos.h` 等 | 使用游戏 Direct3D 9 画面绘制，处理原版明暗、悬停与模式切换 |
| 安装包压缩 | `compile_db.py`、`offline.py`、`release_data.py` | 将排版索引、字形来源和采样参数写入压缩数据，保留少量补字 |
| 安装界面 | `setup_skin.py`、`notices.py`、`Setup.cs`、`Notices.cs`、`DocumentView.cs` | 字形、署名和离线许可阅读 |
| 还原本机数据 | `LocalResources.cs`、`OfflineCache.cs` | 从原包读取繁中剧本，按原文位置和字库索引分别生成简繁缓存 |
| 安装与还原 | `installer.py`、`Patch.cs` | 编译离线 EXE，核对原件与备份，按记录还原 |

重新编译时，编译器时间戳、程序集标识和本地补字字体都可能造成文件校验值差异。请保留**安装时的同一份安装器**。v1.1.0 内置两个公开旧版的校验值。自行重编的版本仍需使用匹配的安装器还原。

## 发布文件

玩家附件只有 `Yozora-Setup-1.1.0-win-x64.exe`。ZIP 源码包由 GitHub 根据标签生成。源码仓库包含本项目代码、校订规则、学习词表、许可、依赖清单与示例截图。不要上传整个 `dist`、解包资源、游戏文件、缓存、其他安装程序、上游整套词库、系统字体、存档或全剧情检查资料。

[返回主页](../README.md)
