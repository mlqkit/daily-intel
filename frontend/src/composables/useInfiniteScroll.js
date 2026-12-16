import { nextTick, onBeforeUnmount, onMounted, watch } from 'vue'

/**
 * 列表触底自动加载：哨兵元素进入视口下方 margin 像素内时调用 onLoad。
 * canLoad 为 false（加载中、已到底、出错）时不触发。
 */
export function useInfiniteScroll(sentinel, canLoad, onLoad, margin = 320) {
  let observer = null

  function trigger() {
    if (canLoad()) onLoad()
  }

  onMounted(() => {
    observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) trigger()
      },
      { rootMargin: `0px 0px ${margin}px 0px` },
    )
    if (sentinel.value) observer.observe(sentinel.value)
  })

  watch(sentinel, (el, prev) => {
    if (!observer) return
    if (prev) observer.unobserve(prev)
    if (el) observer.observe(el)
  })

  // 内容不满一屏时 IntersectionObserver 不会再次触发，加载完再确认一次哨兵位置
  watch(canLoad, async (ready) => {
    if (!ready) return
    await nextTick()
    const el = sentinel.value
    if (el && el.getBoundingClientRect().top <= window.innerHeight + margin) trigger()
  })

  onBeforeUnmount(() => observer?.disconnect())
}
