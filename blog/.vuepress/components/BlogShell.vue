<template>
  <div class="site-frame" @keydown.esc="closeMenu">
    <a href="#main-content" class="skip-main">跳到正文</a>
    <header class="mast">
      <div class="wrap mast-inner">
        <RouterLink class="wordmark" to="/" aria-label="Oort 首页"
          ><img src="/img/oort/planet.svg" alt="" width="41" height="41" />Oort</RouterLink
        >
        <nav id="main-nav" aria-label="主导航" :class="{ 'menu-visible': menuOpen }">
          <RouterLink
            v-for="link in links"
            :key="link.to"
            :to="link.to"
            :class="{ selected: selected(link.to) }"
            @click="menuOpen = false"
            >{{ link.label }}</RouterLink
          >
          <a href="/web/" target="_blank" rel="noopener" @click="menuOpen = false"
            >开发者工具<Icon name="upRight"
          /></a>
          <RouterLink to="/about/" :class="{ selected: selected('/about/') }" @click="menuOpen = false"
            >关于</RouterLink
          >
        </nav>
        <div class="actions">
          <button class="find-button" aria-label="搜索文章" aria-haspopup="dialog" @click="openSearch">
            <Icon name="search" /><span>搜索文章</span><kbd>{{ shortcut }}</kbd>
          </button>
          <button
            class="icon-btn"
            :aria-label="isDarkMode ? '切换到浅色' : '切换到深色'"
            @click="currentMode = isDarkMode ? 'light' : 'dark'"
          >
            <Icon :name="isDarkMode ? 'sun' : 'moon'" />
          </button>
          <button
            ref="menuButton"
            class="icon-btn mobile-only"
            aria-label="主导航菜单"
            :aria-expanded="menuOpen"
            aria-controls="main-nav"
            @click="menuOpen = !menuOpen"
          >
            <Icon :name="menuOpen ? 'close' : 'menu'" />
          </button>
        </div>
      </div>
    </header>
    <div v-if="menuOpen" class="menu-scrim" @click="closeMenu"></div>
    <main class="wrap" id="main-content" tabindex="-1"><slot /></main>
    <footer class="bottom">
      <div class="wrap">
        <div>
          © 2009–{{ year }} <a href="https://github.com/yaooort">Oort</a> ·
          <a href="https://vuepress.vuejs.org/">VuePress</a> &amp;
          <a href="https://github.com/Renovamen/vuepress-theme-gungnir">Gungnir</a>
        </div>
        <div class="legal">
          <a href="https://beian.miit.gov.cn">沪ICP备11018329号-5</a
          ><a href="https://www.beian.gov.cn/portal/registerSystemInfo?recordcode=31010402002252"
            >沪公网安备31010402002252号</a
          >
        </div>
        <a class="rss-link" href="/rss.xml"><Icon name="rss" />RSS 订阅</a>
      </div>
    </footer>
    <SearchBox ref="search" />
  </div>
</template>

<script setup lang="ts">
import { onMounted, onBeforeUnmount, ref, watch } from 'vue'
import { usePageData } from '@vuepress/client'
import { useDarkMode } from 'vuepress-theme-gungnir/lib/client/composables'
import Icon from './Icon.vue'
import SearchBox from './SearchBox.vue'

const { isDarkMode, currentMode } = useDarkMode()
const page = usePageData()
const year = new Date().getFullYear()
const menuOpen = ref(false)
const search = ref()
const menuButton = ref<HTMLButtonElement>()
const shortcut = ref('⌘ K')
const links = [
  { to: '/', label: '首页' },
  { to: '/archive/', label: '归档' },
  { to: '/tags/', label: '标签' }
]
const selected = (to: string) =>
  to === '/'
    ? page.value.path === '/' || page.value.path.startsWith('/page/')
    : page.value.path.startsWith(to)
function closeMenu() {
  if (menuOpen.value) menuButton.value?.focus()
  menuOpen.value = false
}
function openSearch() {
  closeMenu()
  search.value?.open()
}
function shortcuts(event: KeyboardEvent) {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
    event.preventDefault()
    openSearch()
  }
  if (event.key === 'Escape') closeMenu()
}
watch(() => page.value.path, closeMenu)
onMounted(() => {
  if (!/Mac|iPhone|iPad/.test(navigator.platform)) shortcut.value = 'Ctrl K'
  window.addEventListener('keydown', shortcuts)
})
onBeforeUnmount(() => window.removeEventListener('keydown', shortcuts))
</script>
