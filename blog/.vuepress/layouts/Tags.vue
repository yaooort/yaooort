<template>
  <BlogShell>
    <div class="narrow">
      <h1>{{ tag ? '#' + tag.name : '文章标签' }}</h1>
      <Topics include-all />
      <h2 class="subhead">
        {{ tag ? tag.name : '全部' }}文章 <span>{{ items.length }}</span>
      </h2>
      <ArticleList :items="items" />
    </div>
  </BlogShell>
</template>
<script setup lang="ts">
import { computed } from 'vue'
import { usePageData } from '@vuepress/client'
import { useBlog, useTags } from 'vuepress-theme-gungnir/lib/client/composables'
import BlogShell from '../components/BlogShell.vue'
import Topics from '../components/Topics.vue'
import ArticleList from '../components/ArticleList.vue'
const page = usePageData()
const { posts } = useBlog()
const { tags } = useTags()
const tag = computed(() => tags.value.find((t) => t.path === page.value.path))
const items = computed(() => tag.value?.pages || posts.value)
</script>
