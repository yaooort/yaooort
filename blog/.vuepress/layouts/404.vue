<template>
  <BlogShell>
    <div class="narrow lost">
      <img src="/img/oort/planet.svg" width="78" height="78" alt="" />
      <h1>404 · 没找到这篇文章</h1>
      <p>检查一下网址，或者在文章归档里找找。</p>
      <RouterLink to="/">返回首页</RouterLink> · <RouterLink to="/archive/">文章归档</RouterLink>
    </div>
  </BlogShell>
</template>
<script setup lang="ts">
import BlogShell from '../components/BlogShell.vue'
</script>
