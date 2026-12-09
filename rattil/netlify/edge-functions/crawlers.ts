// يسجل زيارات زواحف محركات البحث والذكاء الاصطناعي لصفحات الموقع
import type { Config, Context } from "@netlify/edge-functions"
import { getStore } from "@netlify/blobs"

const BOTS: Array<[RegExp, string]> = [
  [/Googlebot|Google-InspectionTool|GoogleOther/i, "Googlebot"],
  [/bingbot|BingPreview/i, "Bingbot"],
  [/OAI-SearchBot/i, "OAI-SearchBot"],
  [/ChatGPT-User/i, "ChatGPT-User"],
  [/GPTBot/i, "GPTBot"],
  [/ClaudeBot|Claude-User|Claude-SearchBot|anthropic-ai/i, "ClaudeBot"],
  [/PerplexityBot|Perplexity-User/i, "PerplexityBot"],
  [/Applebot/i, "Applebot"],
  [/YandexBot/i, "YandexBot"],
  [/DuckDuckBot/i, "DuckDuckBot"],
  [/meta-externalagent|FacebookBot|facebookexternalhit/i, "Meta"],
  [/WhatsApp/i, "WhatsApp"],
  [/Twitterbot/i, "Twitterbot"],
  [/Snapchat/i, "Snapchat"],
  [/Bytespider/i, "Bytespider"],
  [/CCBot/i, "CCBot"],
]

export default async (req: Request, context: Context) => {
  const ua = req.headers.get("user-agent") || ""
  const hit = BOTS.find(([re]) => re.test(ua))
  if (hit) {
    const date = new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Riyadh", year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date())
    const key = `${date}/${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`
    context.waitUntil(
      getStore("rattil-events").setJSON(key, { type: "bot", bot: hit[1], path: new URL(req.url).pathname, t: Date.now() }).catch(() => {})
    )
  }
  return context.next()
}

export const config: Config = { path: ["/", "/robots.txt", "/sitemap.xml", "/llms.txt"] }
