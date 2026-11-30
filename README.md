# personal-portal-archive

个人门户源码与**微信公众号文章归档**仓库。这里统一收录了 **527 篇文章**，全部图文本地化、按来源与主题分类，并提供统一总目录与标题检索。

## 快速入口

| 入口 | 说明 |
|---|---|
| [微信公众号文章总目录](wechat-archive/index.html) | 527 篇文章统一索引，支持分类筛选与关键词搜索 |
| [个人门户源码](portal/) | Next.js 14 + React 18 + TypeScript + Tailwind CSS |
| [半导体 MES/CIM 资料库](wechat-library/index.html) | 46 篇历史文章，图文本地化 |
| [AINLP 历史文章库](wechat-library/ainlp/index.html) | 256 篇文章，24 个主题，2968 张本地图片 |
| [精讲 SPC 文章库](wechat-library/jingjiang-spc/index.html) | 200 篇文章，正文图片本地化，已去除广告 |
| [单篇精选归档](wechat-article/) | 25 篇独立文章完整图文归档 |

## 目录结构

```
wechat-archive/          统一总目录（catalog.json + index.html）
portal/                  个人门户完整源码
wechat-article/          25 篇单篇精选文章归档
wechat-library/
  index.html             MES/CIM 资料库（46 篇）
  ainlp/                 AINLP 历史文章库（256 篇）
  jingjiang-spc/         精讲 SPC 文章库（200 篇）
  fmea/                  AIAG 第五版 FMEA 手册 PDF → HTML（239 页，扩展资料）
```

## 微信公众号文章归档（共 527 篇）

| 分类 | 数量 | 本地图片 | 说明 |
|---|---:|---:|---|
| 半导体 MES/CIM | 46 | 109 | 公众号「滚滚的全栈运动场」历史文章 |
| AINLP | 256 | 2968 | NLP / AI 工程实践，按 24 个主题分类 |
| 精讲 SPC | 200 | 599 | SPC / 质量工程专题，已去除二维码与引导关注 |
| 单篇精选 | 25 | 按篇本地化 | Filee、AI Agent Handbook、billion-context 等 |
| **合计** | **527** | **3600+** | 统一总目录见 `wechat-archive/index.html` |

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
