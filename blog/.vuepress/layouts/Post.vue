<template>
  <BlogShell>
    <article :key="page.path" class="reader">
      <header class="article-top">
        <nav class="crumbs" aria-label="面包屑">
          <RouterLink to="/">首页</RouterLink><span>/</span>
          <RouterLink to="/archive/">文章归档</RouterLink>
          <template v-if="tags.length"
            ><span>/</span><RouterLink :to="tags[0].path">{{ tags[0].name }}</RouterLink></template
          >
        </nav>
        <h1>{{ page.title }}</h1>
        <p>{{ fm.subtitle }}</p>
        <div class="metadata">
          <RouterLink to="/about/"
            ><img src="/img/oort/avatar.webp" width="26" height="26" alt="" />Oort</RouterLink
          >
          <time :datetime="date"><Icon name="date" />{{ date }}</time>
          <span v-if="page.readingTime"><Icon name="clock" />{{ page.readingTime.minutes }} 分钟</span>
        </div>
      </header>
      <PostBody :key="page.key" />
      <div class="post-end">
        <div class="topics">
          <RouterLink v-for="tag in tags" :key="tag.path" :to="tag.path"># {{ tag.name }}</RouterLink>
          <button class="copy-url" @click="share">
            <Icon name="link" /><span aria-live="polite">{{ linkLabel }}</span>
          </button>
        </div>
        <nav aria-label="相邻文章" class="neighbors">
          <RouterLink v-if="post?.info.next" :to="post.info.next.link"
            ><small>← 较新一篇</small>{{ post.info.next.title }}</RouterLink
          >
          <RouterLink v-if="post?.info.prev" :to="post.info.prev.link"
            ><small>较早一篇 →</small>{{ post.info.prev.title }}</RouterLink
          >
        </nav>
        <section v-if="fm.giscus !== false" class="comments">
          <h2>评论</h2>
          <ClientOnly
            ><GungnirGiscus
              :key="page.path"
              :theme="isDarkMode ? theme.giscusDarkTheme : theme.giscusLightTheme"
          /></ClientOnly>
        </section>
      </div>
    </article>
  </BlogShell>
</template>
<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { usePageData, usePageFrontmatter } from '@vuepress/client'
import {
  useBlog,
  useTags,
  useThemeLocaleData,
  useDarkMode
} from 'vuepress-theme-gungnir/lib/client/composables'
import BlogShell from '../components/BlogShell.vue'
import PostBody from '../components/PostBody.vue'
import Icon from '../components/Icon.vue'
const page = usePageData()
const fm = usePageFrontmatter()
const { post } = useBlog()
const { tags: allTags } = useTags()
const tags = computed(() => allTags.value.filter((tag) => fm.value.tags?.includes(tag.name)))
const date = computed(() => String(fm.value.date).slice(0, 10))
const { isDarkMode } = useDarkMode()
const theme = useThemeLocaleData()
const linkLabel = ref('复制链接')
watch(
  () => page.value.path,
  () => (linkLabel.value = '复制链接')
)
async function share() {
  try {
    await navigator.clipboard.writeText(location.origin + location.pathname)
    linkLabel.value = '链接已复制'
  } catch {
    linkLabel.value = '请复制地址栏链接'
  }
}
</script>
