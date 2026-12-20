<template>
  <dialog
    ref="dialog"
    class="finder"
    aria-label="搜索文章"
    @keydown.esc.stop.prevent="dialog?.close()"
    @click.self="dialog?.close()"
    @close="query = ''"
  >
    <div class="finder-body" @keydown.down.prevent="move(1)" @keydown.up.prevent="move(-1)">
      <div class="find-row">
        <Icon name="search" />
        <input
          ref="field"
          v-model="query"
          type="search"
          aria-label="搜索标题、标签或章节"
          placeholder="搜索标题、标签或章节"
          autofocus
          autocomplete="off"
          @keydown.enter.prevent="followFirst"
        />
        <button class="icon-btn" aria-label="关闭搜索" @click="dialog?.close()">
          <Icon name="close" />
        </button>
      </div>
      <p aria-live="polite">{{ query.trim() ? '找到 ' + results.length + ' 篇文章' : '最近发布' }}</p>
      <div class="results">
        <RouterLink v-for="result in results" :key="result.to" :to="result.to" @click="dialog?.close()">
          <Icon name="file" /><span
            >{{ result.title }}<small v-if="result.section">{{ result.section }}</small></span
          >
          <Icon name="arrow" />
        </RouterLink>
        <p v-if="!results.length">换个关键词试试，比如 Docker 或 Flutter。</p>
      </div>
    </div>
  </dialog>
</template>
<script setup lang="ts">
import { ref, computed } from 'vue'
import { useBlog } from 'vuepress-theme-gungnir/lib/client/composables'
import Icon from './Icon.vue'
const { posts } = useBlog()
const dialog = ref<HTMLDialogElement>()
const field = ref<HTMLInputElement>()
const query = ref('')
const results = computed(() => {
  const words = query.value.trim().toLowerCase().split(/\s+/)
  const entries = query.value.trim() ? posts.value : posts.value.slice(0, 5)
  return entries.flatMap(({ info, path }) => {
    const contains = (text: string) => words.every((w) => text.toLowerCase().includes(w))
    const title = info.title
    if (contains([title, info.subtitle, ...info.tags].join(' '))) return [{ title, to: path, section: '' }]
    const section = info.sections?.find(([heading]) => contains(title + ' ' + heading))
    return section ? [{ title, to: path + '#' + section[1], section: section[0] }] : []
  })
})
function move(step: number) {
  const items = Array.from(dialog.value!.querySelectorAll<HTMLElement>('input, .results a'))
  const i = items.indexOf(document.activeElement as HTMLElement)
  items[(i + items.length + step) % items.length].focus()
}
function followFirst() {
  dialog.value?.querySelector<HTMLAnchorElement>('.results a')?.click()
}
defineExpose({
  open() {
    if (!dialog.value?.open) dialog.value?.showModal()
    field.value?.focus()
  }
})
</script>
