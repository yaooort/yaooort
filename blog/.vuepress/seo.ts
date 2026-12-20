import { writeFile } from 'node:fs/promises'
import { existsSync } from 'node:fs'
import { join } from 'node:path'
import type { App, Page } from 'vuepress'

export const origin = 'https://www.yaooort.com'
export const siteDescription =
  'Oort 的个人技术博客，记录 Linux 运维、Docker 部署、数据库、Go 后端和 Flutter 跨平台开发中的问题和解决方法。'
const shareImage = '/img/oort/share.jpg'
const xml = (value: string) =>
  String(value).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
const assetURL = (path: string) => new URL(path, origin).href
const absolute = (page: Page) => origin + (page.path === '/page/1/' ? '/' : page.path)

function sections(headers: Page['headers']): [string, string][] {
  return headers.flatMap((h) => [[h.title, h.slug] as [string, string], ...sections(h.children || [])])
}

export function configurePage(page: Page) {
  // Vercel 按编码后的加号寻址，磁盘上的文件名保留原字符。
  page.path = page.path.replace(/\+/g, '%2B')
  page.data.path = page.path
  const { path, frontmatter: fm } = page
  const article = fm.layout === 'Post'
  const tag = path.startsWith('/tags/') && path !== '/tags/'
  const current = Number(path.match(/^\/page\/(\d+)\/$/)?.[1] || 1)
  let title = page.title
  let description = String(fm.description || fm.subtitle || page.title || siteDescription)
  if (article) {
    page.routeMeta.minutes = page.data.readingTime?.minutes
    page.routeMeta.sections = sections(page.headers)
    const thumbnail = String(fm.headerImage || '').replace('/img/covers/', '/img/covers/thumb/')
    if (thumbnail.startsWith('/img/covers/thumb/') && existsSync(join(__dirname, 'public', thumbnail))) {
      page.routeMeta.thumbnail = thumbnail
    }
  } else if (path === '/' || path.startsWith('/page/')) {
    title = current === 1 ? '技术笔记与开发实践' : '文章列表 · 第 ' + current + ' 页'
    description = (current > 1 ? '第 ' + current + ' 页。' : '') + siteDescription
  } else if (path === '/tags/') {
    title = '文章标签'
    description = '按技术标签查找 Oort 的开发笔记，浏览运维、Flutter、数据库、网络和区块链实践。'
  } else if (tag) {
    const name = page.title.split(' | ')[0]
    title = name + '相关文章'
    description = '浏览 Oort 的' + name + '笔记，按发布时间查找相关文章、配置示例和实践记录。'
  } else if (path === '/links/') {
    title = '开发资源与项目'
    description = '开源项目、学习笔记和实用开发工具的链接合集。'
  } else if (path === '/404.html') {
    title = '页面未找到'
    description = '这个地址没有对应的文章，可以从归档或搜索查找其他内容。'
  }

  page.data.title = path === '/about/' ? '关于作者' : title
  fm.description = description
  const url = absolute(page)
  const image = assetURL(String((article && fm.headerImage) || shareImage))
  const head = (fm.head = [...(fm.head || [])])
  const property = (key: string, content: string) => head.push(['meta', { property: key, content }])
  if (path === '/404.html' || fm.hide) {
    head.push(['meta', { name: 'robots', content: 'noindex, follow' }])
    return
  }
  head.push(['link', { rel: 'canonical', href: url }])
  property('og:type', article ? 'article' : 'website')
  property('og:locale', 'zh_CN')
  property('og:site_name', 'Oort 的技术笔记')
  property('og:url', url)
  property('og:title', title)
  property('og:description', description)
  property('og:image', image)
  property('og:image:alt', article ? title : '星空下的山间天文台')
  head.push(['meta', { name: 'twitter:card', content: 'summary_large_image' }])
  const schema = { '@context': 'https://schema.org', url, description, inLanguage: 'zh-CN' }
  const author = { '@type': 'Person', name: 'Oort', url: origin + '/about/' }
  if (article) {
    const datePublished = new Date(fm.date as string).toISOString()
    property('article:published_time', datePublished)
    Object.assign(schema, {
      '@type': 'BlogPosting',
      headline: title,
      mainEntityOfPage: url,
      author,
      datePublished,
      image,
      keywords: fm.tags
    })
  } else {
    Object.assign(schema, {
      '@type': path === '/' ? 'Blog' : path === '/about/' ? 'AboutPage' : 'CollectionPage',
      name: path === '/' ? 'Oort 的技术笔记' : title,
      author
    })
  }
  head.push(['script', { type: 'application/ld+json' }, JSON.stringify(schema).replace(/</g, '\\u003c')])
}

export async function writeFeeds(app: App) {
  const pages = app.pages.filter(
    (p) => p.path !== '/404.html' && p.path !== '/page/1/' && !p.frontmatter.hide
  )
  const urls = [...new Set([...pages.map(absolute), origin + '/web/'])].sort()
  const sitemap =
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
    urls.map((url) => '  <url><loc>' + xml(url) + '</loc></url>').join('\n') +
    '\n</urlset>\n'

  // 保留旧订阅的 GUID，避免现有读者再次收到已读文章。
  const items = pages
    .filter((p) => p.frontmatter.layout === 'Post')
    .sort((a, b) => b.date.localeCompare(a.date))
    .slice(0, 30)
    .map(
      (p) => `<item>
      <title>${xml(p.title)}</title><link>${xml(absolute(p))}</link>
      <guid isPermaLink="true">https://yaooort.com${xml(p.path)}</guid>
      <description>${xml(String(p.frontmatter.description))}</description>
      <pubDate>${new Date(p.date).toUTCString()}</pubDate><dc:creator>Oort</dc:creator>
    </item>`
    )
    .join('\n')
  const rss = `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:dc="http://purl.org/dc/elements/1.1/">
  <channel>
    <title>Oort 的技术笔记</title><link>${origin}/</link><language>zh-CN</language>
    <description>${xml(siteDescription)}</description>
    <atom:link href="${origin}/rss.xml" rel="self" type="application/rss+xml"/>
    ${items}
  </channel>
</rss>\n`
  await Promise.all([
    writeFile(app.dir.dest('sitemap.xml'), sitemap),
    writeFile(
      app.dir.dest('robots.txt'),
      'User-agent: *\nAllow: /\n\nSitemap: ' + origin + '/sitemap.xml\n'
    ),
    writeFile(app.dir.dest('rss.xml'), rss)
  ])
}
