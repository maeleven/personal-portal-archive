import Link from "next/link";
import FeedbackWidget from "@/components/FeedbackWidget";
import wechat from "../../../data/wechat.json";

export const metadata = {
  title: "微信公众号文章归档 · 一只虫",
  description: "统一收录全部已归档微信公众号文章，支持分类浏览与搜索。",
};

export default function WechatPage() {
  return (
    <div className="space-y-10">
      <div>
        <h1 className="page-title">微信公众号文章归档</h1>
        <p className="page-subtitle">
          这是开源仓库中最完整的文章归档项目：共 <span className="text-accent">{wechat.total}</span> 篇公众号文章，
          全部图文本地化，按来源与主题分类，支持关键词搜索。点击卡片进入对应资料库。
        </p>
      </div>

      <section className="panel p-6 sm:p-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="text-lg font-semibold text-white">统一总目录</h2>
            <p className="mt-2 text-sm text-slate-400">
              全部文章的索引清单与搜索入口，可一次检索 {wechat.total} 篇标题。
            </p>
          </div>
          <a
            href={wechat.index}
            target="_blank"
            rel="noreferrer"
            className="btn-primary"
          >
            打开总目录 ↗
          </a>
        </div>
      </section>

      <div className="grid gap-5 sm:grid-cols-2">
        {wechat.collections.map((c) => (
          <article key={c.id} className="panel flex flex-col p-6">
            <div className="flex items-start justify-between gap-4">
              <h2 className="text-lg font-semibold text-white">{c.name}</h2>
              <span className="chip">{c.count} 篇</span>
            </div>
            <p className="mt-2 text-[11px] text-accent">{c.source}</p>
            <p className="mt-4 flex-1 text-sm leading-6 text-slate-400">{c.desc}</p>
            <a
              href={c.url}
              target="_blank"
              rel="noreferrer"
              className="mt-5 border-t border-white/10 pt-4 text-xs text-accent hover:underline"
            >
              进入资料库 ↗
            </a>
          </article>
        ))}
      </div>

      <section className="panel p-6">
        <h2 className="text-lg font-semibold text-white">关于归档</h2>
        <p className="mt-3 text-sm leading-7 text-slate-400">
          所有文章均为学习交流用途的完整图文归档，版权归原作者所有。仓库中保留完整 Git 历史，
          并设有 <code className="rounded bg-black/30 px-1.5 py-0.5 text-xs text-accent">backup-before-wechat-reorg-20261130</code>{" "}
          回退标签，任何整理变更都可以一键回退。
        </p>
        <div className="mt-5 flex flex-wrap gap-4 text-xs">
          <a href={wechat.repo} target="_blank" rel="noreferrer" className="text-accent hover:underline">
            查看开源仓库 ↗
          </a>
          <Link href="/works" className="text-slate-400 hover:text-white">
            返回二开作品 →
          </Link>
        </div>
      </section>

      <FeedbackWidget sourcePage="/wechat" />
    </div>
  );
}
