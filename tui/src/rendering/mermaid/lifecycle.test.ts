import { afterEach, describe, expect, test } from "bun:test"
import { existsSync } from "node:fs"
import { createTestRenderer, MockTreeSitterClient, type TestRendererSetup } from "@opentui/core/testing"
import { NanobotTui } from "../../app/app"
import { client, mount, options, waitUntil } from "../../app/test-support"
import { resolveDiagramSvg } from "./svg"
import { renderDiagram } from "./render"
import { DiagramJobs } from "./jobs"
import { MAX_DIMENSION, SOURCE_LIMIT, type DiagramInput } from "./types"

const colors: DiagramInput["colors"] = {
  foreground: "#202020",
  muted: "#666666",
  surface: "#eeeeee",
  border: "#888888",
  accent: "#3366cc",
}

const input: DiagramInput = {
  source: "graph TD\n A[开始] --> B[fim]",
  width: 640,
  scale: 1,
  colors,
}

const svg = (body: string) => `<svg xmlns="http://www.w3.org/2000/svg">${body}</svg>`
const regularFont = "/usr/share/fonts/noto/NotoSans-Regular.ttf"
const boldFont = "/usr/share/fonts/noto/NotoSans-Bold.ttf"
const cjkFont = "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc"

test("SVG policy rejects external resources and executable elements", () => {
  for (const body of [
    '<image href="file:///secret.png"/>',
    "<script/>",
    "<foreignObject/>",
    '<path fill="url(https://example.org/image)"/>',
  ]) {
    expect(() => resolveDiagramSvg(svg(body), input, "DejaVu Sans", "DejaVu Sans")).toThrow()
  }
})

test("oversized source and dimensions fail before rasterization", async () => {
  await expect(renderDiagram({ ...input, source: "x".repeat(SOURCE_LIMIT + 1) })).rejects.toThrow("limit")
  await expect(renderDiagram({ ...input, width: MAX_DIMENSION + 1 })).rejects.toThrow("limit")
  await expect(renderDiagram({ ...input, source: "graph TD\n A -->" })).rejects.toThrow()
})

describe.skipIf(!existsSync(regularFont) || !existsSync(boldFont))("offline diagram fixtures", () => {
  const fonts = {
    regular: { path: regularFont, postscriptName: "NotoSans-Regular" },
    bold: { path: boldFont, postscriptName: "NotoSans-Bold" },
    mono: { path: regularFont, postscriptName: "NotoSans-Regular" },
  }

  test("a basic flowchart and a Unicode label rasterize offline", async () => {
    const sources = ["graph TD\n A[Start] --> B[End]", "graph TD\n A[café] --> B[fim]"]
    if (existsSync(cjkFont)) {
      sources.push("graph TD\n A[开始] --> B[fim]")
    }
    for (const source of sources) {
      const selected = source.includes("开始")
        ? {
          regular: { path: cjkFont, postscriptName: "NotoSansCJKsc-Regular" },
          bold: { path: cjkFont, postscriptName: "NotoSansCJKsc-Regular" },
          mono: { path: cjkFont, postscriptName: "NotoSansCJKsc-Regular" },
        }
        : fonts
      const image = await renderDiagram({ ...input, source, fonts: selected, scale: 1 })
      expect(Array.from(image.png.subarray(0, 8))).toEqual([137, 80, 78, 71, 13, 10, 26, 10])
      expect(image.layout.svg).not.toContain("<text")
      expect(image.width * image.height).toBeLessThanOrEqual(8_000_000)
    }
  })

  test("an updated source produces a different image and reset drops the queue", async () => {
    const jobs = new DiagramJobs()
    const signal = new AbortController().signal
    try {
      const first = await jobs.render({ ...input, fonts, source: "graph TD\n A-->B" }, signal)
      const second = await jobs.render({ ...input, fonts, source: "graph TD\n A-->C" }, signal)
      expect(second.layout.svg).not.toBe(first.layout.svg)
      const pending = jobs.render({ ...input, fonts }, signal)
      jobs.reset()
      await expect(pending).rejects.toThrow("cancelled")
      expect(jobs.idle).toBe(true)
    } finally {
      jobs.dispose()
    }
  })
})

describe("transcript mermaid lifecycle", () => {
  let setup: TestRendererSetup | undefined

  afterEach(() => {
    if (setup && !setup.renderer.isDestroyed) setup.renderer.destroy()
    setup = undefined
  })

  test("keeps the source while streaming, then opens and closes it from the keyboard", async () => {
    setup = await createTestRenderer({ width: 80, height: 24, screenMode: "alternate-screen" })
    const app = mount(setup)
    const fence = "```mermaid\ngraph TD\n A[Start] --> B[End]\n```"
    app.accept({ event: "delta", chat_id: "chat", text: "```mermaid\ngraph TD\n A" })
    await setup.flush()
    let frame = setup.captureCharFrame()
    expect(frame).not.toContain("rendering")
    app.accept({ event: "stream_end", chat_id: "chat", text: fence })
    await setup.flush()
    frame = setup.captureCharFrame()
    expect(frame).toContain("graph TD")
    expect(frame.toLowerCase()).toContain("mermaid")
    setup.mockInput.pressKey("g", { ctrl: true })
    await setup.flush()
    frame = setup.captureCharFrame()
    expect(frame).toContain("Mermaid 1/1")
    expect(frame).toContain("original Mermaid source")
    setup.mockInput.pressKey("q")
    await setup.flush()
    setup.mockInput.pressKey("pageup")
    await setup.flush()
    expect(setup.captureCharFrame()).toContain("graph TD")
    expect(setup.captureCharFrame()).not.toContain("Mermaid 1/1")
    const transcript = (app as unknown as { transcript: { diagrams: { jobs: { idle: boolean } } } }).transcript
    expect(transcript.diagrams.jobs.idle).toBe(true)
  })

  test("reset and destroy release the diagram queue", async () => {
    setup = await createTestRenderer({ width: 80, height: 24, screenMode: "alternate-screen" })
    const app = NanobotTui.mount(
      setup.renderer,
      options,
      client(),
      new MockTreeSitterClient({ autoResolveTimeout: 0 }),
    )
    app.accept({
      event: "stream_end",
      chat_id: "chat",
      text: "```mermaid\ngraph TD\n A-->B\n```",
    })
    await waitUntil(() => setup!.captureCharFrame().includes("graph TD"))
    const transcript = (app as unknown as {
      transcript: { reset: (header: { workspace: string; version: string }) => void; destroy: () => void }
    }).transcript
    transcript.reset({ workspace: "workspace", version: "dev" })
    await setup.flush()
    expect(setup.captureCharFrame()).not.toContain("A-->B")
  })
})
