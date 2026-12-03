# BP Doctor 商业策划书体检官

一个给 AI Agent 用的 Skill：把商业计划书按"评委/投资人视角"拆开体检，算清财务，再把语言规范一遍。

## 它和"AI 润色"有什么不同

| | 普通 AI 润色 | BP Doctor |
|---|---|---|
| 干什么 | 把句子改通顺 | 先判断逻辑站不站得住，再改语言 |
| 依据 | 语感 | 37 条管理学判据 + 6 类财务校验 |
| 输出 | 一段改好的文字 | 红黄绿报告 + 定位到段落的证据 + 改法 |
| 会不会编数 | 会 | 不会，算不平只报红并给正确算法 |

## 效果预览

拿示例稿跑一遍，输出长这样（完整版见 `examples/demo-report.md`）：

```
58 分 ｜ C 级  ·  S1 命中 8 条（≥6 触发封顶，理论最高 75）

[E5] 单位经济｜❌｜S1
  证据：第 5 段"客单价 12 元，毛利率 65%，获客成本 200 元，预计 12 个月回本"
  为什么：回本期 = CAC ÷ (客单价 × 毛利率 × 年复购 ÷ 12) = 153.8 个月，不是 12 个月
  怎么改：CAC 压到 26 元，或客单价提到 18 元、复购提到 6 次，并把算式写进页面
  风险：唯一一个评委能当场心算出来的错误

[C7] 护城河｜❌｜S1
  证据：第 2 段"护城河在表面上是渠道——在本质上是供应链能力"
  为什么：判据要三种终局模式选一 + 测试结果，"供应链能力"是形容词不是测试
  怎么改：写"独家点位合同至 2029，对手复制需 18 个月 + 3000 万"
```

报告只认三样东西：**原文引用（一字不改）、判据原文或算式、改法**。这三样缺一样，"看出问题"就不成立。

## 目录结构

```
bp-doctor/
├── SKILL.md                      主文件：定位、铁律、四种模式、工作流
├── README.md                     本文件：安装、分发、效果预览
├── references/
│   ├── rulebook.md               37 条判据（判定/反例/改法/严重度/执行者）
│   ├── finance-checks.md         6 类财务校验 + 行业基准区间表
│   ├── language-guide.md         语言层 14 条扫描 + 中英禁用词表
│   ├── json-spec.md              结构化输出 schema
│   ├── interview.md              五种致命追问 + 10 问访谈稿
│   ├── pitch-script.md           M3 路演稿六段 + 逐字稿模板
│   └── deck-outline.md           M4 18 页 PPT 骨架
├── scripts/
│   ├── lint_text.py              语言扫描器
│   └── finance_check.py          财务一致性校验器
└── examples/
    ├── sample-bp.txt             示例稿（用来试跑语言扫描）
    ├── sample-finance.json       示例财务数据（用来试跑财务校验）
    └── demo-report.md            完整体检报告示例（对齐输出格式）
```

> 想从零**造**一份 BP 而不是查现成稿？配套技能 [p-forge](https://github.com/lemonade333kkk/bp-forge)：86 题答案稿 + 四标签数字 + 17 页路演骨架，写完可以直接丢回来让本技能体检。

## 怎么装（四种方式，任选一种）

### 方式一：装进豆包（本机）

把整个 `bp-doctor` 文件夹复制到：

```
C:\Users\<你的用户名>\Doubao\skills\bp-doctor
```

重启豆包后，在对话里说"帮我体检这份 BP"，技能就会被唤起。

### 方式二：装进 Claude Code / Claude 桌面版

```powershell
# Windows：把文件夹复制到 Claude 的 skills 目录
Copy-Item -Recurse .\bp-doctor "$env:USERPROFILE\.claude\skills\bp-doctor"
```

或直接手动放到 `~/.claude/skills/bp-doctor`。之后输入 `/bp-doctor` 或直接描述需求即可。

### 方式三：用 skills CLI 一键装（已发布到 GitHub，直接可用）

```bash
# 一行命令把仓库里的 bp-doctor 技能装到本地
npx skills add https://github.com/lemonade333kkk/bp-doctor --skill bp-doctor
```

说明：`npx` 会临时下载 skills 工具、不用预装 Node 以外的任何东西；`--skill bp-doctor` 指定只装这一个技能。装完重开对话即生效。

### 方式四：什么都不装，直接发给别人

把 `bp-doctor` 压缩成 zip 发过去，对方解压到自己工具的 skills 目录即可。**Skill 本质就是一个文件夹 + 一个 SKILL.md，没有依赖、没有安装程序。**

## 怎么让别人用得上（分发路径）

1. **最简单**：打包 zip，微信/飞书直接发，附一句"解压到 skills 目录"。
2. **最容易被搜到**：推到 GitHub 公开仓库，README 写清安装命令。
3. **进目录站**：仓库公开后，可提交到 `skills.sh`、`skills.cat`、`agskills.dev` 这类 Agent Skills 索引站，别人搜关键词就能装。
4. **做成模板分享**：把 SKILL.md 和判据表贴到小红书/公众号，让别人自己复制——传播最快，但没法一键装。

## 试跑（验证脚本能工作）

```powershell
# 语言扫描
python .\scripts\lint_text.py .\examples\sample-bp.txt

# 财务校验
python .\scripts\finance_check.py .\examples\sample-finance.json
```

两个脚本都是纯标准库，不需要 pip install。

## 更新日志

- **0.3.0**：补 M3 路演稿（`pitch-script.md`）、M4 18 页 PPT 骨架（`deck-outline.md`）、完整报告示例（`demo-report.md`）
- **0.2.1**：C5 增长-现金流加严（必须验证现金端，只填 NWC 占比不再判过）；C6 敏感性改为多假设数组；财务脚本补除零保护与"亏损换什么"占位词校验；语言层 L5 改为整句判断，不再用字符窗口近似
- **0.2.0**：37 条判据定稿、6 类财务校验、14 条语言扫描、四段式报告

## 边界

- 只做中国大陆常见的比赛/融资类 BP，不做法律意见、不做投资建议。
- 不做版式设计（美化交给 PPT 工具），只给结构。
- 判据里的行业基准区间是区间不是定论，用户行业特殊时以用户口径为准，但必须标出来。
