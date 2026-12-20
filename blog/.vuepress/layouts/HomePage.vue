<template>
  <BlogShell>
    <section v-if="index === 1" class="observatory">
      <img
        src="/img/oort/observatory-1440.webp"
        alt=""
        width="1440"
        height="480"
        fetchpriority="high"
        srcset="
          /img/oort/observatory-960.webp   960w,
          /img/oort/observatory-1440.webp 1440w,
          /img/oort/observatory-2160.webp 2160w
        "
        sizes="(max-width: 640px) 480px, (max-width: 1240px) 94vw, 1160px"
      />
      <div class="intro">
        <h1>Oort 的技术笔记</h1>
        <p>记录后端开发、系统运维<span>与跨平台应用的实践。</span></p>
        <Social />
      </div>
    </section>
    <div class="columns" id="articles">
      <section class="stories">
        <div class="section-bar">
          <h2 v-if="index === 1">最新文章</h2>
          <h1 v-else>文章列表 · 第 {{ index }} 页</h1>
          <div class="switcher" role="group" aria-label="文章排列方式">
            <button :aria-pressed="!grid" aria-label="列表视图" title="列表视图" @click="changeView(false)">
              <Icon name="list" />
            </button>
            <button :aria-pressed="grid" aria-label="网格视图" title="网格视图" @click="changeView(true)">
              <Icon name="grid" />
            </button>
          </div>
        </div>
        <ArticleList :items="slicedPosts" :grid="grid" :heading="index === 1 ? 'h3' : 'h2'" />
        <nav aria-label="文章分页" class="pagination" v-if="maxPageIndex > 1">
          <RouterLink v-if="index > 1" :to="pagePath(index - 1)" aria-label="上一页" rel="prev"
            ><Icon name="back"
          /></RouterLink>
          <RouterLink
            v-for="n in maxPageIndex"
            :key="n"
            :to="pagePath(n)"
            :class="{ present: n === index }"
            :aria-current="n === index ? 'page' : undefined"
            :aria-label="'第 ' + n + ' 页'"
            >{{ n }}</RouterLink
          >
          <RouterLink v-if="index < maxPageIndex" :to="pagePath(index + 1)" aria-label="下一页" rel="next"
            ><Icon name="arrow"
          /></RouterLink>
        </nav>
      </section>
      <aside class="rail">
        <section class="rail-box">
          <div class="rail-title">
            <h2><Icon name="tag" />文章标签</h2>
            <RouterLink to="/tags/">全部<Icon name="arrow" /></RouterLink>
          </div>
          <Topics />
        </section>
        <section class="rail-box">
          <div class="rail-title">
            <h2><Icon name="archive" />按年归档</h2>
            <RouterLink to="/archive/">全部<Icon name="arrow" /></RouterLink>
          </div>
          <RouterLink
            v-for="[year, items] in years"
            :key="year"
            class="year-link"
            :to="'/archive/#year-' + year"
          >
            {{ year }} 年 <span>{{ items.length }} 篇</span>
          </RouterLink>
        </section>
      </aside>
    </div>
  </BlogShell>
</template>
<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { usePageData } from '@vuepress/client'
import { useBlog, useThemeLocaleData } from 'vuepress-theme-gungnir/lib/client/composables'
import { useYears } from '../components/years'
import ArticleList from '../components/ArticleList.vue'
import BlogShell from '../components/BlogShell.vue'
import Icon from '../components/Icon.vue'
import Social from '../components/Social.vue'
import Topics from '../components/Topics.vue'

const page = usePageData()
const index = computed(() => Number(page.value.path.split('/')[2]) || 1)
const { posts, slicedPosts } = useBlog(index)
const theme = useThemeLocaleData()
const maxPageIndex = computed(() => Math.ceil(posts.value.length / theme.value.blogNumPerPage))
const years = useYears()
const grid = ref(false)
const pagePath = (n: number) => (n === 1 ? '/#articles' : '/page/' + n + '/')
function changeView(useGrid: boolean) {
  grid.value = useGrid
  try {
    localStorage.setItem('oort-view', useGrid ? 'grid' : 'list')
  } catch {}
}
onMounted(() => {
  try {
    grid.value = localStorage.getItem('oort-view') === 'grid'
  } catch {}
})
</script>
