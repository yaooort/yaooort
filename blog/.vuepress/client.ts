import { defineClientConfig } from '@vuepress/client'
import { onMounted } from 'vue'

// A different layout may still be loading when the router resolves the route.
function waitForAnchor(id: string) {
  if (document.getElementById(id)) return
  return new Promise<void>((resolve) => {
    const finish = () => {
      observer.disconnect()
      clearTimeout(timer)
      resolve()
    }
    const observer = new MutationObserver(() => {
      if (document.getElementById(id)) finish()
    })
    const timer = window.setTimeout(finish, 3000)
    observer.observe(document.body, { childList: true, subtree: true })
  })
}

export default defineClientConfig({
  enhance({ router }) {
    const defaultScroll = router.options.scrollBehavior
    router.options.scrollBehavior = async (to, from, saved) => {
      if (!to.hash || saved) return defaultScroll?.(to, from, saved)
      const id = to.hash.slice(1)
      await waitForAnchor(id)
      await new Promise(requestAnimationFrame)
      if (router.currentRoute.value.fullPath === to.fullPath) {
        // Use the same scroll-padding as the native links in the article outline.
        document.getElementById(id)?.scrollIntoView({ block: 'start' })
      }
      return false
    }
  },
  setup() {
    // The app persists across article navigations. Load AdSense once, after the main page.
    onMounted(() => {
      if (location.hostname !== 'www.yaooort.com') return
      const start = () => {
        const ad = document.createElement('script')
        ad.async = true
        ad.dataset.adClient = 'ca-pub-8875743245757885'
        ad.src = 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js'
        document.head.appendChild(ad)
      }
      const schedule = () =>
        window.requestIdleCallback
          ? window.requestIdleCallback(start, { timeout: 3000 })
          : window.setTimeout(start, 1000)
      if (document.readyState === 'complete') schedule()
      else window.addEventListener('load', schedule, { once: true })
    })
  }
})
