<template>
  <div class="feed" :class="{ tiles: grid }">
    <article v-for="({ info, path }, index) in items" :key="path">
      <RouterLink :to="path" class="story">
        <div class="cover" aria-hidden="true">
          <img
            :src="info.thumbnail || info.headerImage || '/img/oort/observatory-960.webp'"
            :srcset="info.thumbnail ? info.thumbnail + ' 480w, ' + info.headerImage + ' 1200w' : undefined"
            :sizes="grid ? '(max-width: 640px) 92vw, 380px' : '(max-width: 640px) 30vw, 230px'"
            alt=""
            width="480"
            height="300"
            :loading="index < 3 ? 'eager' : 'lazy'"
            decoding="async"
          />
        </div>
        <div class="story-text">
          <component :is="heading || 'h3'" class="story-title">{{ info.title }}</component>
          <p>{{ info.subtitle }}</p>
          <div class="metadata">
            <time :datetime="info.date.slice(0, 10)"><Icon name="date" />{{ info.date.slice(0, 10) }}</time>
            <span v-if="info.minutes"><Icon name="clock" />{{ info.minutes }} 分钟</span>
            <span v-if="info.tags[0]" class="category"><Icon name="tag" />{{ info.tags[0] }}</span>
          </div>
        </div>
      </RouterLink>
    </article>
  </div>
</template>
<script setup lang="ts">
import Icon from './Icon.vue'
type Article = {
  path: string
  info: {
    title: string
    subtitle?: string
    headerImage?: string
    thumbnail?: string
    tags: string[]
    date: string
    minutes?: number
  }
}
defineProps<{ items: Article[]; grid?: boolean; heading?: 'h2' | 'h3' }>()
</script>
