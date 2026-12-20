import { resolve } from 'node:path'
import { viteBundler } from '@vuepress/bundler-vite'
import { defineUserConfig } from 'vuepress'
import { gungnirTheme } from 'vuepress-theme-gungnir'
import { configurePage, origin, siteDescription, writeFeeds } from './seo'

export default defineUserConfig({
  lang: 'zh-CN',
  title: 'Oort',
  description: siteDescription,
  head: [
    ['link', { rel: 'icon', type: 'image/svg+xml', href: '/img/oort/planet.svg' }],
    ['link', { rel: 'apple-touch-icon', href: '/img/oort/apple.png' }],
    [
      'link',
      { rel: 'alternate', type: 'application/rss+xml', title: 'Oort 的技术笔记', href: origin + '/rss.xml' }
    ],
    ['meta', { name: 'theme-color', content: '#0c2349' }],
    ['meta', { name: 'author', content: 'Oort' }],
    ['meta', { name: 'google-adsense-account', content: 'ca-pub-8875743245757885' }]
  ],
  bundler: viteBundler(),
  shouldPrefetch: false,
  extendsPage: configurePage,
  onGenerated: writeFeeds,
  theme: {
    name: 'oort',
    layouts: resolve(__dirname, 'layouts'),
    extends: gungnirTheme({
      repo: 'yaooort/yaooort',
      docsDir: 'blog',
      docsBranch: 'main',
      editLink: false,
      lastUpdated: false,
      blogNumPerPage: 10,
      personalInfo: { name: 'Oort', avatar: '/img/oort/avatar.webp' },
      themePlugins: {
        git: false,
        activeHeaderLinks: false,
        search: false,
        nprogress: false,
        codeEnhance: false,
        giscus: {
          repo: 'yaooort/yaooort',
          repoId: 'R_kgDOIthQuA',
          category: 'Announcements',
          categoryId: 'DIC_kwDOIthQuM4CbWX-',
          mapping: 'url',
          crossorigin: 'anonymous',
          darkTheme: origin + '/styles/giscus-dark.css',
          lazyLoad: true
        },
        mdPlus: { all: true },
        ga: 'G-8MWRXR83EZ',
        ba: '0063b84a6a9d21a9a3ae130a736d2193',
        readingTime: { wordsPerMinuteCN: 300, wordsPerMinuteEN: 160, excludeCodeBlock: false }
      }
    })
  },
  markdown: {
    anchor: { permalink: false },
    headers: { level: [2, 3, 4, 5] },
    code: { lineNumbers: false }
  }
})
