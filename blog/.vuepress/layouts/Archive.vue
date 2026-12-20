<template>
  <BlogShell>
    <div class="narrow">
      <h1>文章归档</h1>
      <p class="muted">共 {{ posts.length }} 篇笔记，按发布时间排列。</p>
      <div v-for="[year, items] in years" :key="year" :id="'year-' + year" class="year-block">
        <h2>
          {{ year }} <span>{{ items.length }} 篇</span>
        </h2>
        <RouterLink v-for="{ info, path } in items" :key="path" :to="path">
          <time :datetime="info.date.slice(0, 10)">{{ info.date.slice(5, 10) }}</time>
          {{ info.title }} <Icon name="arrow" />
        </RouterLink>
      </div>
    </div>
  </BlogShell>
</template>
<script setup lang="ts">
import { useBlog } from 'vuepress-theme-gungnir/lib/client/composables'
import { useYears } from '../components/years'
import Icon from '../components/Icon.vue'
import BlogShell from '../components/BlogShell.vue'
const years = useYears()
const { posts } = useBlog()
</script>
