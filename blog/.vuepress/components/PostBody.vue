<template>
  <div class="article-layout">
    <aside v-if="page.headers.length" class="outline">
      <div class="toc-panel">
        <button
          class="toc-button"
          :aria-expanded="expanded ?? !small"
          aria-controls="post-sections"
          @click="expanded = !(expanded ?? !small)"
        >
          <Icon name="list" />文章目录
        </button>
        <nav
          id="post-sections"
          aria-label="文章目录"
          :class="{ folded: expanded === false, unfolded: expanded }"
        >
          <a
            v-for="item in page.headers"
            :key="item.slug"
            :href="'#' + item.slug"
            :aria-current="current === item.slug ? 'location' : undefined"
            @click="collapseMobile"
            >{{ item.title }}</a
          >
        </nav>
      </div>
      <a class="back-top" href="#main-content"><Icon name="up" />回到顶部</a>
    </aside>
    <div ref="body" class="prose theme-gungnir-content"><Content /></div>
  </div>
</template>
<script setup lang="ts">
import { onMounted, onBeforeUnmount, ref } from 'vue'
import { usePageData } from '@vuepress/client'
import Icon from './Icon.vue'

const page = usePageData()
const body = ref<HTMLElement>()
const small = ref(false)
const expanded = ref<boolean>()
const current = ref('')
function collapseMobile() {
  if (small.value) expanded.value = false
}

function prepareCode(block: HTMLElement) {
  const code = block.querySelector('code')
  if (!code || block.parentElement?.querySelector('.copy-code')) return
  const button = document.createElement('button')
  button.className = 'copy-code'
  button.type = 'button'
  button.setAttribute('aria-live', 'polite')
  button.textContent = '复制代码'
  button.onclick = async () => {
    try {
      await navigator.clipboard.writeText(code.textContent || '')
      button.textContent = '已复制'
    } catch {
      const range = document.createRange()
      range.selectNodeContents(code)
      window.getSelection()?.removeAllRanges()
      window.getSelection()?.addRange(range)
      button.textContent = '已选中，请手动复制'
    }
    setTimeout(() => (button.textContent = '复制代码'), 2200)
  }
  const controls = document.createElement('div')
  controls.className = 'code-controls'
  if ((code.textContent || '').split('\n').length > 15) {
    const expand = document.createElement('button')
    expand.textContent = '展开全部'
    expand.type = 'button'
    expand.setAttribute('aria-expanded', 'false')
    expand.onclick = () => {
      const open = block.classList.toggle('full-code')
      expand.textContent = open ? '收起' : '展开全部'
      expand.setAttribute('aria-expanded', String(open))
    }
    controls.append(expand)
  }
  controls.append(button)
  block.before(controls)
  block.tabIndex = 0
  block.setAttribute('aria-label', '代码块')
}
let stop: () => void
onMounted(() => {
  const screen = matchMedia('(max-width: 900px)')
  const resize = () => {
    small.value = screen.matches
    expanded.value = undefined
  }
  resize()
  screen.addEventListener('change', resize)
  body.value?.querySelectorAll<HTMLElement>('div[class*="language-"] > pre').forEach(prepareCode)
  body.value?.querySelectorAll('table').forEach((table) => {
    table.tabIndex = 0
  })
  const sections = page.value.headers.map((h) => document.getElementById(h.slug)).filter(Boolean)
  const update = () => {
    const active = sections.filter((el) => el!.getBoundingClientRect().top <= 130).pop()
    current.value = active?.id || ''
  }
  update()
  window.addEventListener('scroll', update, { passive: true })
  stop = () => {
    screen.removeEventListener('change', resize)
    window.removeEventListener('scroll', update)
  }
})
onBeforeUnmount(() => stop?.())
</script>
