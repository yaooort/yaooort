<template>
  <BlogShell>
    <div class="narrow">
      <h1>开发资源与项目</h1>
      <section v-for="group in $frontmatter.links" :key="group.title">
        <h2 class="subhead">{{ group.title }}</h2>
        <div class="resource-list">
          <a v-for="link in group.items" :key="link.url" :href="link.url" target="_blank" rel="noopener">
            <img :src="link.img" alt="" width="40" height="40" loading="lazy" />
            <div>
              {{ link.sitename }}<small>{{ link.desc }}</small>
            </div>
            <Icon name="upRight" />
          </a>
        </div>
      </section>
    </div>
  </BlogShell>
</template>
<script setup lang="ts">
import Icon from '../components/Icon.vue'
import BlogShell from '../components/BlogShell.vue'
</script>
