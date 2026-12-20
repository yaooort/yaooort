<template>
  <svg
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.75"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
    class="o-icon"
  >
    <path :d="paths[name]" />
  </svg>
</template>
<script lang="ts">
const paths = {
  search: 'M19 10.8a8.2 8.2 0 1 1-16.4 0 8.2 8.2 0 1 1 16.4 0Zm-2.4 5.8 5 5',
  moon: 'M20.8 14.3A9 9 0 0 1 9.6 3.1 9 9 0 1 0 20.8 14.3Z',
  sun: 'M16.5 12a4.5 4.5 0 1 0-9 0 4.5 4.5 0 1 0 9 0ZM12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19m-14 0 1.5-1.5m11-11L19 5',
  rss: 'M4 4a16 16 0 0 1 16 16M4 10.5a9.5 9.5 0 0 1 9.5 9.5M6 18.5a1.5 1.5 0 1 0-3 0 1.5 1.5 0 1 0 3 0',
  mail: 'M4 4.5h16q2 0 2 2v11q0 2-2 2H4q-2 0-2-2v-11q0-2 2-2ZM2.4 6l9.6 7L21.6 6',
  github:
    'M9 22v-3c-4 1.3-4-2-6-2.5M15 22v-3.3a3.2 3.2 0 0 0-.9-2.5c3-.35 6.1-1.55 6.1-6.75a5.3 5.3 0 0 0-1.5-3.8 5 5 0 0 0-.15-3.6s-1.2-.35-3.8 1.4a13.8 13.8 0 0 0-6.6 0c-2.6-1.75-3.8-1.4-3.8-1.4a5 5 0 0 0-.15 3.6 5.3 5.3 0 0 0-1.5 3.8c0 5.2 3.15 6.4 6.15 6.75A3.2 3.2 0 0 0 9 18.7',
  upRight: 'M6 18 18 6M7 6h11v11',
  arrow: 'M4 12h16m-6-6 6 6-6 6',
  back: 'M20 12H4m6-6-6 6 6 6',
  menu: 'M3 6h18M3 12h18M3 18h18',
  close: 'm5 5 14 14M5 19 19 5',
  clock: 'M21.5 12a9.5 9.5 0 1 1-19 0 9.5 9.5 0 1 1 19 0ZM12 6.5v6l3.5 2',
  date: 'M5 5h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V7q0-2 2-2ZM7 3v4m10-4v4M3 10h18',
  grid: 'M3 3h7v7H3zm11 0h7v7h-7zM3 14h7v7H3zm11 0h7v7h-7z',
  list: 'M8.5 5.5H21m-12.5 6.5H21M8.5 18.5H21M3 5.5h.7M3 12h.7M3 18.5h.7',
  tag: 'M3 4q0-1 1-1h8l9 9a2 2 0 0 1 0 2.8L14.8 21a2 2 0 0 1-2.8 0l-9-9zM9 7.7a1.3 1.3 0 1 1-2.6 0 1.3 1.3 0 1 1 2.6 0Z',
  archive: 'M2.5 4h19v4h-19zM4 8v11q0 1 1 1h14q1 0 1-1V8m-10 4h4',
  up: 'M12 20V4m-7 7 7-7 7 7',
  file: 'M5 2.5H14L20 8.5V21.5H5ZM14 3v6h5M9 13h7m-7 4h5',
  link: 'M10 13.8a4.5 4.5 0 0 0 6.5.2l4-4a4.6 4.6 0 0 0-6.5-6.5l-2.1 2.1M14 10.2a4.5 4.5 0 0 0-6.5-.2l-4 4a4.6 4.6 0 0 0 6.5 6.5l2.1-2.1'
}
</script>
<script setup lang="ts">
defineProps<{ name: keyof typeof paths }>()
</script>
