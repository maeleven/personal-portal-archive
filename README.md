# personal-portal-archive

个人门户源码与**微信公众号文章归档**仓库。这里统一收录了 **530 篇文章**，全部图文本地化、按来源与主题分类，并提供统一总目录与标题检索。

## 快速入口

| 入口 | 说明 |
|---|---|
| [微信公众号文章总目录](wechat-archive/index.html) | 530 篇文章统一索引，支持分类筛选与关键词搜索 |
| [个人门户源码](portal/) | Next.js 14 + React 18 + TypeScript + Tailwind CSS |
| [半导体 MES/CIM 资料库](wechat-library/index.html) | 46 篇历史文章，图文本地化 |
| [AINLP 历史文章库](wechat-library/ainlp/index.html) | 256 篇文章，24 个主题，2968 张本地图片 |
| [精讲 SPC 文章库](wechat-library/jingjiang-spc/index.html) | 200 篇文章，正文图片本地化，已去除广告 |
| [单篇精选归档](wechat-article/) | 28 篇独立文章完整图文归档 |

## 目录结构

```
wechat-archive/          统一总目录（catalog.json + index.html）
portal/                  个人门户完整源码
wechat-article/          28 篇单篇精选文章归档
wechat-library/
  index.html             MES/CIM 资料库（46 篇）
  ainlp/                 AINLP 历史文章库（256 篇）
  jingjiang-spc/         精讲 SPC 文章库（200 篇）
  fmea/                  AIAG 第五版 FMEA 手册 PDF → HTML（239 页，扩展资料）
```

## 微信公众号文章归档（共 530 篇）

| 分类 | 数量 | 本地图片 | 说明 |
|---|---:|---:|---|
| 半导体 MES/CIM | 46 | 109 | 公众号「滚滚的全栈运动场」历史文章 |
| AINLP | 256 | 2968 | NLP / AI 工程实践，按 24 个主题分类 |
| 精讲 SPC | 200 | 599 | SPC / 质量工程专题，已去除二维码与引导关注 |
| 单篇精选 | 28 | 按篇本地化 | Filee、AI Agent Handbook、billion-context 等 |
| **合计** | **530** | **3600+** | 统一总目录见 `wechat-archive/index.html` |

此外 `wechat-library/fmea/` 收录 AIAG 第五版 FMEA 中文版 239 页 PDF 的 HTML 数字化版本（非公众号文章，作为扩展资料）。

## 个人门户

聚合「二次开发作品」与「GitHub 关注项目」的个人站，核心闭环：任意页面反馈 → AI 优化 → 生成真实 WorkBuddy 任务 → 回显状态与结果。门户的「文章归档」页面直接指向本仓库的统一总目录。

- 本地运行：`cd portal && pnpm install && pnpm dev`
- 生产构建：`cd portal && pnpm build && pnpm start`

## 回退说明

本仓库保留完整 Git 历史。整理前的状态已打标签：

```
backup-before-wechat-reorg-20261130
```

如需回退到整理前：

```bash
git clone https://github.com/maeleven/personal-portal-archive.git
cd personal-portal-archive
git revert --no-commit HEAD            # 撤销最近一次整理提交
# 或彻底回到标签状态：
git checkout backup-before-wechat-reorg-20261130
```

也可通过 GitHub API 用标签 SHA 重建分支。标签不会被整理提交覆盖。

## 声明

所有归档内容仅供学习交流，版权归原作者所有。

## deepseek-ascend 文章归档

- **标题**：DeepSeek 开源昇腾生产代码，国产算力跑出 138 Tokens/s
- **发布日期**：2026-12-01
- **分类**：DeepSeek · 国产算力
- **原文**：[微信公众号 AINLP](https://mp.weixin.qq.com/s?__biz=MjM5ODkzMzMwMQ==&mid=2650457945&idx=1&sn=4c0fa767128f4d1246081e468673d993&chksm=bf9bfcc197a87c1fcbf81ac93f6d9f8a1372f22646a4c94699813caa7abbc629f251853d10ab#rd)
- **归档路径**：`wechat-article/deepseek-ascend/index.html`（含本地化图片与完整代码块）

## claude-firmware 文章归档

- **标题**：Claude 挖出18年老漏洞，操作系统还没启动就能被攻破
- **发布日期**：2026-12-01
- **分类**：AI 安全 · 漏洞发现
- **原文**：[微信公众号 AINLP](https://mp.weixin.qq.com/s?__biz=MjM5ODkzMzMwMQ==&mid=2650457927&idx=1&sn=6f7505007d871b7823238713377f95e1&chksm=bf8363c590636865ceaf3a2be54f20003660506f335e38c23bc60a3e506788b578b8ae799f57#rd)
- **归档路径**：`wechat-article/claude-firmware/index.html`（含本地化图片与完整代码块）

## chatgpt-four-years 文章归档

- **标题**：ChatGPT：原来才过去四年！！
- **发布日期**：2026-11-30
- **分类**：大模型 · 行业观察
- **原文**：[微信公众号 AINLP](https://mp.weixin.qq.com/s?__biz=MjM5ODkzMzMwMQ==&mid=2650457876&idx=1&sn=6927687bab2b15afc5ed8f4c7a535227&chksm=bf958ac32437b5e9b433b1292f9febb5d63afe05848fe404de4cabb49ab54663e850fdc04241#rd)
- **归档路径**：`wechat-article/chatgpt-four-years/index.html`（含本地化图片与完整代码块）

## ainlp-buffett-96years 文章归档

- **标题**：巴菲特的96年，股神谢幕。
- **发布日期**：2026-12-02
- **分类**：人物 · 随笔
- **原文**：[微信公众号 AINLP](https://mp.weixin.qq.com/s?__biz=MjM5ODkzMzMwMQ==&mid=2650457975&idx=1&sn=c8518ec6421b47434e0491d835a6ea1d&chksm=bf0df028be1084c4c6b9d6346667c34c92bbd9dd77627de5d6e1ede44a96fdfd8e8293403b73)
- **归档路径**：`wechat-article/ainlp-buffett-96years/index.html`（含 34 张本地化图片，正文完整保留）

## minimax-m4 文章归档

- [深度拆解MiniMax M4：用国产算力突围](wechat-article/minimax-m4/index.html)  
  发布日期：2026-12-04 · 来源：AINLP（nlpjob）

## step5-first 文章归档

- [第一次用 Step 5，真的可以！！](wechat-article/step5-first/index.html)  
  发布日期：2026-12-03 · 来源：AINLP（nlpjob）

## looped-qwen-deepseek 文章归档

- [Qwen3.8 和 DeepSeek-V4.1 被改成循环模型，更强还省 Token](wechat-article/looped-qwen-deepseek/index.html)  
  发布日期：2026-12-03 · 来源：AINLP（nlpjob）

## langchain-trace-finetune 文章归档

- [LangChain：用文档 Agent 的运行轨迹微调GLM 5.3 Flash](wechat-article/langchain-trace-finetune/index.html)  
  发布日期：2026-12-04 · 来源：AINLP（nlpjob）
