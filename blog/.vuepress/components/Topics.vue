<template>
  <div class="topics">
    <RouterLink v-if="includeAll" to="/tags/"
      >全部 <span>{{ posts.length }}</span></RouterLink
    >
    <RouterLink v-for="tag in tags" :key="tag.path" :to="tag.path"
      ><b>#</b>{{ tag.name }} <span>{{ tag.pages.length }}</span></RouterLink
    >
  </div>
</template>
<script setup lang="ts">
import { useTags, useBlog } from 'vuepress-theme-gungnir/lib/client/composables'
defineProps<{ includeAll?: boolean }>()
const { tags } = useTags()
const { posts } = useBlog()
</script>
