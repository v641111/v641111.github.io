# 博客怎么发文章

每篇文章是这个文件夹里的一个 `.md` 文件。推到 GitHub 后，Actions 会自动生成网页、更新站点地图、RSS 和 llms.txt，并通过 IndexNow 通知必应等搜索引擎。大约两三分钟后上线，地址是 `https://zxcapitalgroup.com/zh/blog/<slug>.html`。

## 文件名

`年-月-日-英文短名.md`，例如 `2026-12-08-hk-ipo-weekly.md`。英文短名就是网址里的 slug，只用小写字母、数字和连字符。

## 文件开头

```
---
title: 文章标题
date: 2026-12-08
summary: 一两句话概括，会显示在列表页、搜索结果和分享卡片上
tags: 港股打新, 美股
---
```

最新三篇会自动出现在中文首页。

## 英文版

把英文稿放进 `content/blog/en/`，文件名和中文版完全一样，就会生成 `https://zxcapitalgroup.com/blog/<slug>.html`，出现在英文博客和英文首页，两种语言的页面互相切换。没有英文稿的文章只有中文版。

可选：`cover: /assets/blog/xxx.jpg`（封面，16:9；不写就按标签自动配一张，`python scripts/blog_cover.py` 可以画新的）、`updated: 2026-12-10`（修改日期）、`draft: true`（先不发布）、`slug: xxx`（覆盖文件名里的短名）。

## 正文

普通 Markdown：`## 小标题`（三个以上会自动生成右侧目录）、`**加粗**`、`[链接](https://...)`、`> 引用`、表格、列表都可以。

文末来源用脚注：正文写 `[^1]`，最后写 `[^1]: 来源名，[标题](https://...)`。要突出几个数字，照 `2027-01-01-ai-security-daily.md` 里的 `<div class="nums">` 写。

图片放到网站的 `assets/blog/` 文件夹，正文里写 `![说明](/assets/blog/图片名.png)`。

## 不会发布的文件

文件名以 `_` 开头的（比如 `_template.md`）和这个 README 不会生成页面。
