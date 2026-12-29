# 制作与致谢

**双语版制作　林雕**<br>
日中对照排版、游戏内注音与词卡、渲染适配、简中校订及安装工具。

## 原作与中文

| 项目 | 来源与本版使用范围 |
|---|---|
| 日文原文、演出与界面 | [TYPE-MOON《魔法使之夜》Steam 版](https://store.steampowered.com/app/2052410/)。构建时以原版剧情表、原作注音和演出指令为准。安装时从玩家本地读取日文、繁中剧本和字库，用于还原正文、注音和拉丁字形。 |
| 简中翻译 | **澄空汉化组**。感谢原 PC 版汉化人员。简中内容、标点和字形以 WoH_CHS 2.0.0 配套资料为准，双语版在逐页对读后另作校订，涉及译意、字词、标点、错序和上标范围。校订由林雕负责。 |
| 繁中译文 | **Steam 版官方繁体中文**。考量繁簡中文的常用詞彙與表達習慣有所不同，繁體中文劇本直接沿用 Steam 版的官方繁中譯文，保留原有用語。句號維持居中，外層引號用「」，內層用『』。簡中校訂只用於簡體中文。 |
| 重制版移植 | ruje0504／孤松夜影等，参见[移植发布公告与使用说明](https://mahotsukaicn.github.io/2022/09/18/MainPost/)。 |
| Steam 移植 | KurikoMoe 的 [WoH_CHS 2.0.0](https://github.com/kurikomoe/WoH_CHS/releases/tag/v2.0.0)。本版对照[固定版本的底稿](https://github.com/kurikomoe/WoH_CHS/blob/6328b99d37c9d9e89cb4a9fbac83f60789d599a9/patches/data/woh_chs_fixed.txt)还原重映射字符，实际读取 2.0.0 的译文、字库和可选章节图。 |
| 字体对齐与四张章节标题图修正 | sprinox，依 WoH_CHS 随附说明署名。参见[上游贡献](https://github.com/kurikomoe/WoH_CHS/pull/4)。 |
| 双语排版参考 | 《魔夜 PC 版（Steam）字体优化版双语补丁》中的「日文有注音＋中文」版。用于比较原有显示方式和容易出现的问题，构建本版不需要安装或下载它。 |

## 学习资料

感谢 cerveth07 与 Mahoyo Learning Mod contributors 制作的[《魔夜读本》v1.2（Mahoyo Reader）](https://github.com/cerveth07/mahoyo-reader/releases/tag/v1.2)。

- 开发时读取该版本完整包的 `story.dat` 与 `mahoyo-ja-zh-optional.zip`，用到其逐词注音、词形、分级、部分释义及可选日中词典。日文正文从游戏取出后按编号核对。本版对长词、活用、专名和特殊借读另作处理。
- [读本的译文校订清单](https://github.com/cerveth07/mahoyo-reader/blob/v1.2/data-prep/reviewed-text-pairs.json)列有一对错序和另 16 处校订。本版参考了这份清单，保留澄空的整体表达，其中一部分处理不同。
- 读本原有 N1、N2 学习资料来自 egg rolls《JLPT N1–N5 一万词》。分级和补收资料包括 Jonathan Waller 的 JLPT Resources、[Yomitan JLPT Vocabulary](https://github.com/stephenmk/yomitan-jlpt-vocab/tree/b062d4e38c4bdd0950ae1d4ec55f04b176182e03) 和 Jamie Sinclair 的 [Open Anki JLPT](https://github.com/jamsinclair/open-anki-jlpt-decks/tree/1ad66734417aca9dbcca6b2d5ee440cb13ab3ba0)。详见[读本的分级说明](https://github.com/cerveth07/mahoyo-reader/blob/v1.2/licenses/JLPT-supplement.md)。分级供学习参考。
- 日中义项涉及 [Tomoshi（Y1Z）](https://github.com/tomoshi-app/tomoshi-dict-data/releases/tag/v2026-11-16) 与 [EDRDG / JMdict](https://www.edrdg.org/edrdg/licence.html)，[JMdict 数据版本](https://github.com/scriptin/jmdict-simplified/releases/tag/3.6.2%2B20261109214828)。本版按剧情词形筛选、合并、缩短部分释义并补充语境说明。相应的衍生词典和分级数据沿用 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。上游说明提到部分中文义项使用过大模型辅助，遇到歧义请结合原文确认。
- 读本中部分学习词卡还涉及小学馆《中日・日中統合辞書》。本项目构建时不提取完整的 `shogakukan.zip`，不启动读本，不读取玩家的生词本、收藏或笔记。具体数据归属见[v1.2 完整包](https://github.com/cerveth07/mahoyo-reader/releases/tag/v1.2)内的 `license-research.md`。

## 片假名、原词与特殊读法

- 本版另参考 **JMdict** 的日文及英文资料。Copyright © James William Breen and The Electronic Dictionary Research and Development Group (EDRDG). [项目说明](https://www.edrdg.org/wiki/JMdict-EDICT_Dictionary_Project.html) · [版权与使用条件](https://www.edrdg.org/edrdg/licence.html)。数据来自 [scriptin / jmdict-simplified 3.6.2，2026-12-21](https://github.com/scriptin/jmdict-simplified/releases/tag/3.6.2%2B20261221203755)，与上文读本引用的词典版本分开记录。
- 按游戏内的实际写法筛选，按语境区分义项，补充中文释义、来源语言、拼写与日语用法。本版对学习词表的整理和改写按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 提供。原作的固有名词及其他既有内容仍归各自权利人所有。详见[词卡与原词](docs/dictionary.md)及[许可文本](docs/licenses/CC-BY-SA-4.0.txt)。
- 原作专名以本机同版日英文本核对，英译标签不表示词源。个别词义、词源和物种名称另核对了 Kotobank 收录的辞书与 EPPO Global Database。感谢上述编纂者、贡献者与维护者。所列来源不代表对本项目的背书。

## 界面、字体和构建工具

- 词卡框、提示条与安装按钮分别取材于游戏的 `dialog_win.cbg`、`mode_help.cbg` 和 `sel_win.cbg`，由本版重新排版。本仓库配图来自独立游戏副本和实际安装界面。游戏内界面与说明配图均未使用生成式图像。
- 日文和拉丁字母使用游戏日文字库。简中沿用澄空字库，校订中新用到的汉字和词卡中的汉字缺字按上游字号与字重用 [思源宋体简体 Bold](https://github.com/adobe-fonts/source-han-serif) 补齐。繁中正文使用同系列的思源宋体繁体 Bold，字重、字号与描边按照简中版配置。© Adobe，遵循 [SIL Open Font License 1.1](docs/licenses/SourceHanSerifSC-OFL.txt)。安装器等界面的其余缺字采用 [Noto Serif SC](https://github.com/google/fonts/tree/main/ofl/notoserifsc) 补字，遵循 [SIL Open Font License 1.1](https://github.com/google/fonts/blob/main/ofl/notoserifsc/OFL.txt)。
- 部分詞卡的中文釋義和標籤由 [OpenCC 1.4.2](https://github.com/BYVoid/OpenCC) 轉為繁體，可能保留簡中用語。日文、外語原詞及遊戲劇本均不經過此轉換。感謝 BYVoid 與 OpenCC 貢獻者，隨附 [Apache License 2.0](docs/licenses/OpenCC-LICENSE.txt)。
- 资源读取使用 loicfrance 的 [mahoyo_tools](https://github.com/loicfrance/mahoyo_tools/tree/2d3f47c8cc3c31ad1f5d4c62b1726ce460331ae2) 中的部分解码模块。构建还使用 [Python](https://www.python.org/)、[Pillow](https://python-pillow.org/)、[NumPy](https://numpy.org/)、[Janome](https://github.com/mocobeta/janome)、[Zig](https://ziglang.org/) 和 Windows .NET Framework。下载来源与校验值列在[依赖清单](src/downloads.tsv)。

## 使用与分享

本项目由玩家独立制作，免费提供。请使用自己拥有的正版游戏。原作、译文、字体、界面和学习资料的权利与许可分别保留。本项目与原作方、发行方、汉化组和参考项目均无隶属或联合发布关系。

转载时请注明[本项目主页](https://github.com/RinDio173/Yozora)和[汉化移植原发布页](https://mahotsukaicn.github.io/2022/09/18/MainPost/)。请勿收费、捆绑游戏本体、分发游戏资源包、解包文件、下载缓存或其他项目的整套资料。移植公告禁止将该汉化用于平台直播、录播，并对字体商用作出限制，请遵守原说明。

发布页提供适用于指定游戏版本的离线安装器。安装器内可在「制作与致谢」→「资料与许可」查看来源和随附许可。程序许可只适用于各项目明确注明的部分。请分别参阅 [Tomoshi](docs/licenses/Tomoshi-NOTICE.md)、[EDRDG](docs/licenses/EDRDG.txt)、[JLPT 补充资料](docs/licenses/JLPT-supplement.md)、[Open Anki JLPT](docs/licenses/Open-Anki-JLPT.txt) 和 [Noto Serif SC](docs/licenses/NotoSerifSC-OFL.txt) 的说明。

[返回主页](README.md)
