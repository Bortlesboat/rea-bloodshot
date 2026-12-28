// Evaluate in a fresh offline review. No packages, network or downloads.
// The --save-review output from tests/study exercises two clips in one line.
(async () => {
  const element = id => document.getElementById(id)
  const {tasks} = JSON.parse(element("payload").textContent)
  const nav = [...element("shots").children]
  const seen = new Set()
  const checks = []
  let passed = 0, pairs = 0
  function check(test, name) {
    if (!test) throw Error(name)
    passed++
  }
  async function waitFor(test, name) {
    for (let i = 0; i < 100 && !test(); i++) await new Promise(done => setTimeout(done, 15))
    check(test(), name)
  }
  const cards = () => [...element("events").querySelectorAll(".excerpt")]
  const original = nav.find(button => button.getAttribute("aria-current") === "true")
  check(nav.length === tasks.length, "Missing shot")
  try {
    for (const [i, task] of tasks.entries()) {
      nav[i].click()
      const media = cards(), clips = task.extras?.previews ?? []
      check(media.length === clips.length, "Player count " + task.id)
      check(document.documentElement.scrollWidth <= innerWidth, "Page width " + task.id)
      for (const line of element("events").querySelectorAll(".event")) {
        if (line.querySelectorAll(".cue").length >= 2) pairs++
      }
      for (const clip of clips) {
        const name = clip.file
        const card = media.find(c => c.dataset.file === name)
        check(card && !seen.has(name), "Missing or repeated excerpt " + name)
        seen.add(name)
        if (clip.kind === "script") checks.push(name)
        const player = card.querySelector("audio"), play = card.querySelector("button")
        const slider = card.querySelector("input"), head = card.querySelector(".wave em")
        player.muted = true
        await waitFor(() => !slider.disabled && player.duration > 0, "Metadata " + name)
        check(card.querySelector("time").textContent === player.duration.toFixed(2) + " s", "Duration " + name)
        check(card.querySelectorAll(".wave b").length === clip.markers.length, "Markers " + name)
        check(card.querySelectorAll(".wave i").length === clip.envelope.length, "Waveform " + name)
        slider.value = player.duration / 3
        slider.dispatchEvent(new Event("input"))
        await waitFor(() => !player.seeking && Math.abs(player.currentTime - player.duration / 3) < .003, "Seek " + name)
        play.click()
        await waitFor(() => !player.paused && play.classList.contains("playing"), "Play " + name)
        await waitFor(() => player.ended || (!head.hidden && +slider.value > player.duration / 3), "Advance " + name)
        if (!player.ended) play.click()
        await waitFor(() => player.paused && !play.classList.contains("playing"), "Pause " + name)
      }
    }
    check(seen.size > 0, "Use a review with audio previews")
    check(element("listen").hidden === !checks.length, "Clip navigation visibility")
    nav[0].click()
    for (const name of checks) {
      element("listen").click()
      check(document.activeElement.closest(".excerpt")?.dataset.file === name, "Clip navigation " + name)
    }
    return {passed, shots: tasks.length, excerpts: seen.size, checks: checks.length, pairs}
  } finally {
    document.querySelectorAll("audio").forEach(a => a.pause())
    original.click()
  }
})()
