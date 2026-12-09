// يستقبل أحداث الزوار من الموقع ويسجلها
import type { Config, Context } from "@netlify/functions"
import { classifySource, isBot, writeEvent } from "../lib/stats.mts"

const TYPES = new Set(["pv", "plans_view", "plan_pick", "order", "click"])
const PLANS = new Set(["باقة البداية", "باقة المراجعة والتثبيت", "باقة الحفظ", "باقة الإتقان"])
const CLICKS = new Set(["حجز حصة تجريبية", "ويدجت واتساب", "فتح نافذة واتساب"])
const s = (v: unknown, n = 120) => String(v ?? "").slice(0, n)

export default async (req: Request, context: Context) => {
  if (req.method !== "POST") return new Response(null, { status: 405 })
  const ua = req.headers.get("user-agent")
  if (isBot(ua)) return new Response(null, { status: 204 })
  let b: any
  try { b = JSON.parse(await req.text()) } catch { return new Response(null, { status: 400 }) }
  if (!b || !TYPES.has(b.type)) return new Response(null, { status: 400 })

  const e: Record<string, unknown> = { type: b.type }
  if (b.type === "pv") {
    const own = new URL(req.url).hostname
    const { src, host } = classifySource(s(b.ref, 300), s(b.utm, 40), own)
    e.src = src; e.host = host
    e.camp = s(b.camp, 60)
    e.path = s(b.path, 80) || "/"
    e.dev = /mobi|android|iphone/i.test(ua || "") ? "جوال" : /ipad|tablet/i.test(ua || "") ? "جهاز لوحي" : "كمبيوتر"
    e.nv = !!b.nv; e.nu = !!b.nu
    e.cc = context.geo?.country?.code || ""
    e.city = context.geo?.city || ""
  } else if (b.type === "plan_pick" || b.type === "order") {
    if (!PLANS.has(b.plan)) return new Response(null, { status: 400 })
    e.plan = b.plan
    if (b.type === "order") {
      e.cycle = b.cycle === "سنوي" ? "سنوي" : "شهري"
      e.price = Math.max(0, Math.min(20000, Number(b.price) || 0))
    }
  } else if (b.type === "click") {
    if (!CLICKS.has(b.source)) return new Response(null, { status: 400 })
    e.source = b.source
  }
  context.waitUntil(writeEvent(e))
  return new Response(null, { status: 204 })
}

export const config: Config = { path: "/api/track", method: "POST" }
