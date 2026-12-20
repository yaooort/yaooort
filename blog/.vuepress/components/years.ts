import { computed } from 'vue'
import { useBlog } from 'vuepress-theme-gungnir/lib/client/composables'

export function useYears() {
  const { posts } = useBlog()
  return computed(() => {
    const groups = new Map<string, typeof posts.value>()
    for (const post of posts.value) {
      const year = post.info.date.slice(0, 4)
      if (!groups.has(year)) groups.set(year, [])
      groups.get(year)!.push(post)
    }
    return [...groups.entries()]
  })
}
