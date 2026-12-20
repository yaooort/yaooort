<template>
  <BlogShell>
    <article class="narrow author-page">
      <header>
        <img src="/img/oort/avatar.webp" width="84" height="84" alt="" />
        <div>
          <h1>关于 Oort</h1>
          <p>我本将心照明月，奈何明月照沟渠。</p>
        </div>
      </header>
      <div class="prose theme-gungnir-content"><Content /></div>
      <Social />
    </article>
  </BlogShell>
</template>
<script setup lang="ts">
import BlogShell from '../components/BlogShell.vue'
import Social from '../components/Social.vue'
</script>
