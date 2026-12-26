# manga-to-anime-skill（黑白日漫 → 剧场版 2D 动画关键帧＆后期调色 Skill）

[English README](./README.md)

一套经过完整短片实战打磨的 **跨 Agent 开源 Skill**（符合 `agentskills.io` 开放规范）及通用 Python CLI 工具集，用于将**黑白漫画原格**高保真转化为 **16∶9 剧场版手绘 2D 动画关键帧**，并配套可选的无损 `.cube` 3D LUT 调色与 AI 视频锁色管线。

开箱兼容 **Antigravity、Codex、Claude Code、Gemini CLI、Cursor**。

---

## 解决的核心痛点

把带黑白网点的漫画直接丢给生图模型做动画化，几乎都会踩进以下 5 个深坑：

1. **「AI 短剧男主脸」漂移**：细密网点干扰模型判断，丢掉漫画家原本的普通/青涩脸型，套上默认的尖下巴大眼帅哥模板。
2. **头肩比与身高比例崩坏**：把 `2.3:1` 超宽格上下留白放进 16∶9 画布，模型会给角色脑补出健美宽肩；拿缩肩/低头镜头去反推同机位正坐镜头，会把人物压矮。
3. **气泡切脸导致嘴部畸形与后脑勺缺失**：气泡遮住嘴唇、下巴或后脑勺时，草率手画补线或强行重绘，容易长出双唇怪嘴或扁平后脑勺。
4. **为了 10px 穿帮整张重抽**：画面 98% 已经完美，唯独多了一颗错位耳塞或一块脸颊暗斑，整张重抽往往把原本拍板的脸抽漂。
5. **静帧与视频色温割裂**：只靠提示词很难让几十张静帧与后续可灵 / Seedance / 万相视频保持同一套电影胶片色调。

本 Skill 将全套实战解法沉淀为 **五阶段日本动画「仕上げ（Shiage）」保真工作流** ＋ **可选非破坏性「摄影（Satsuei）」3D LUT 管线**。

---

## 核心工作流

```mermaid
flowchart LR
    A["1. 逐页百分比网格审格＆裁切<br/>make_grid_overlay.py"] --> B["2. 本地零成本去气泡<br/>IOPaint (LaMa) ＋ 红膜核验"]
    B --> C["3. 混合原墨线比例锁底板<br/>min(erika.pth, 深黑原墨) ＋ 16:9"]
    C --> D["4. 三图 Shiage 直涂生图<br/>零真名提示词 ＋ 色板与人脸解耦"]
    D --> E["5. 6项导演质检＆局部手术微修<br/>本地 LaMa 5秒修瑕 ＋ _archive 备份"]
    E -. 可选 .-> F["6. 3D .cube LUT 摄影调色<br/>color-matcher MKL ＋ 瓷肌保护 ＋ FFmpeg"]
```

---

## 仓库目录结构

```text
manga-to-anime-skill/
├── README.md
├── README.zh-CN.md
├── LICENSE
├── requirements.txt
└── skills/
    └── manga-to-anime-pipeline/
        ├── SKILL.md                           # 核心执行手册、铁律与防偷懒对照表
        ├── references/
        │   ├── shiage-prompt-contract.md      # 三图直涂提示词骨架、反油腻禁用词、气泡遮脸/后脑勺重建法
        │   ├── director-qc-and-fixes.md       # 6项导演自查表、根因避坑库、本地 IOPaint 像素手术微修协议
        │   └── color-satsuei-and-video.md     # 电影级 .cube 3D LUT、瓷肌保护、FFmpeg & I2V 视频锁色词缀
        └── scripts/
            ├── make_grid_overlay.py           # 5%/10% 页面坐标网格、归一化裁切、红膜安全预览
            ├── extract_manga_lines.py         # MangaLineExtraction_PyTorch (erika.pth) 批量剥网点封装
            ├── build_hybrid_plate.py          # 混合原墨线公式 + 16:9 fit / fill-height 防宽肩底板
            ├── color_grade_lut.py             # color-matcher MKL + 瓷肌保护 + 33³ .cube LUT 导出与柔光摄影
            └── grade_video_lut.py             # FFmpeg 四面体 lut3d + --lut-strength + Pro-Mist 柔光视频调色
```

---

## 安装方法

将本仓库的 `skills/manga-to-anime-pipeline` 链接或复制到你所用 Agent 的 skills 目录即可自动生效：

- **Antigravity（全局）**：`~/.gemini/config/skills/manga-to-anime-pipeline`
- **Codex / Gemini CLI（跨运行时通用目录）**：`~/.agents/skills/manga-to-anime-pipeline`
- **Claude Code**：`~/.claude/skills/manga-to-anime-pipeline`
- **项目级共享**：`<你的项目>/.agents/skills/manga-to-anime-pipeline`

#### Windows PowerShell 一键链接示例（推荐放在 D 盘）
```powershell
git clone https://github.com/1483910393/manga-to-anime-skill.git D:\AIProjects\manga-to-anime-skill
New-Item -ItemType Junction `
  -Path "$env:USERPROFILE\.gemini\config\skills\manga-to-anime-pipeline" `
  -Target "D:\AIProjects\manga-to-anime-skill\skills\manga-to-anime-pipeline"
```

---

## 脚本依赖（按需安装）

```bash
pip install -r requirements.txt
```

- **本地去气泡 / 手术微修**：[`Sanster/IOPaint`](https://github.com/Sanster/IOPaint)（`lama` 模型；若新版 PyTorch 出现 `torch.jit.load` 报错可锁定 `torch==2.5.1`）
- **剥网点提纯结构线**：克隆 [`ljsabc/MangaLineExtraction_PyTorch`](https://github.com/ljsabc/MangaLineExtraction_PyTorch) 并下载 `erika.pth`，运行时传 `--repo` / `--weights`（或设环境变量 `MANGA_LINE_REPO`）
- **视频 LUT 调色**：安装 [`FFmpeg`](https://ffmpeg.org/)（支持 `--ffmpeg` 参数或读取 `PATH`）

---

## 致谢与免责声明

- 本工具集串联并致谢以下开源项目：[`Sanster/IOPaint`](https://github.com/Sanster/IOPaint)、[`ljsabc/MangaLineExtraction_PyTorch`](https://github.com/ljsabc/MangaLineExtraction_PyTorch)、[`hahnec/color-matcher`](https://github.com/hahnec/color-matcher)、[`FFmpeg`](https://ffmpeg.org/)。
- 本仓库采用 **MIT License**，**不包含**任何受版权保护的漫画扫描图、动画电影截图、模型权重文件或个人 API 密钥。公开发布改编作品时请自行遵守原作及音乐版权法规。
