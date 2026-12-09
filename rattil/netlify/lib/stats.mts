// منطق مشترك: تسجيل الأحداث وتجميعها يومياً
import { getStore } from "@netlify/blobs"

export const EVENTS_STORE = "rattil-events"
export const DAILY_STORE = "rattil-daily"
export const ORDERS_STORE = "rattil-orders"
export const TZ = "Asia/Riyadh"

export function events() { return getStore(EVENTS_STORE) }
export function orders() { return getStore({ name: ORDERS_STORE, consistency: "strong" }) }
export function daily() { return getStore({ name: DAILY_STORE, consistency: "strong" }) }

/** تاريخ اليوم بتوقيت الرياض بصيغة YYYY-MM-DD */
export function riyadhDate(d = new Date()): string {
  return new Intl.DateTimeFormat("en-CA", { timeZone: TZ, year: "numeric", month: "2-digit", day: "2-digit" }).format(d)
}

export function eventKey(date: string): string {
  return `${date}/${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`
}

const BOT_UA = /bot|crawl|spider|slurp|preview|fetch|headless|lighthouse|pingdom|monitor|curl|wget|python|axios|node-fetch|httpclient/i
export function isBot(ua: string | null): boolean { return !ua || BOT_UA.test(ua) }

/** تصنيف مصدر الزيارة من رابط الإحالة ومعامل utm_source */
export function classifySource(ref: string, utm: string, ownHost: string): { src: string; host: string } {
  const u = (utm || "").toLowerCase()
  let host = ""
  try { host = ref ? new URL(ref).hostname.replace(/^www\./, "").toLowerCase() : "" } catch { host = "" }
  if (host && ownHost && host === ownHost.replace(/^www\./, "")) host = ""
  const probe = u || host
  const map: Array<[RegExp, string]> = [
    [/chatgpt|openai|perplexity|gemini\.google|bard|copilot|claude|anthropic|deepseek|you\.com|grok|meta\.ai/, "ai"],
    [/google\./, "google"],
    [/^google$/, "google"],
    [/bing\.|^bing$/, "bing"],
    [/yahoo|duckduckgo|yandex|ecosia|brave|search\./, "search_other"],
    [/whatsapp|wa\.me/, "whatsapp"],
    [/snapchat|^snap$/, "snapchat"],
    [/instagram|^ig$/, "instagram"],
    [/tiktok/, "tiktok"],
    [/twitter|^t\.co$|^x\.com$|^x$/, "x"],
    [/facebook|fb\.|^fb$|messenger/, "facebook"],
    [/youtube|youtu\.be/, "youtube"],
    [/telegram|t\.me/, "telegram"],
  ]
  for (const [re, src] of map) if (re.test(probe)) return { src, host: host || u }
  if (!probe) return { src: "direct", host: "" }
  return { src: "other", host: host || u }
}

export type Day = {
  views: number; visitors: number; newVisitors: number
  sources: Record<string, number>; refHosts: Record<string, number>
  devices: Record<string, number>; countries: Record<string, number>; cities: Record<string, number>
  landing: Record<string, number>; campaigns: Record<string, number>
  plansView: number; picks: Record<string, number>
  orders: number; ordersByPlan: Record<string, number>; cycles: Record<string, number>; revenue: number
  clicks: Record<string, number>; bots: Record<string, number>; botPaths: Record<string, number>
  hours: Record<string, number>
}

export function emptyDay(): Day {
  return { views: 0, visitors: 0, newVisitors: 0, sources: {}, refHosts: {}, devices: {}, countries: {}, cities: {},
    landing: {}, campaigns: {}, plansView: 0, picks: {}, orders: 0, ordersByPlan: {}, cycles: {}, revenue: 0,
    clicks: {}, bots: {}, botPaths: {}, hours: {} }
}

function inc(o: Record<string, number>, k: unknown, n = 1) {
  const key = String(k ?? "").slice(0, 80)
  if (!key) return
  o[key] = (o[key] || 0) + n
}

export function addEvent(d: Day, e: any) {
  switch (e.type) {
    case "pv":
      d.views++
      if (e.nv) d.visitors++
      if (e.nu) d.newVisitors++
      inc(d.sources, e.src); inc(d.refHosts, e.host); inc(d.devices, e.dev)
      inc(d.countries, e.cc); inc(d.cities, e.city); inc(d.landing, e.path); inc(d.campaigns, e.camp)
      inc(d.hours, e.h)
      break
    case "plans_view": d.plansView++; break
    case "plan_pick": inc(d.picks, e.plan); break
    case "order":
      d.orders++; inc(d.ordersByPlan, e.plan); inc(d.cycles, e.cycle)
      d.revenue += Number(e.price) || 0
      break
    case "click": inc(d.clicks, e.source); break
    case "bot": inc(d.bots, e.bot); inc(d.botPaths, e.path); break
  }
}

/** تجميع أحداث يوم واحد من المخزن الخام */
export async function aggregateRaw(date: string): Promise<{ day: Day; keys: string[] }> {
  const store = events()
  const { blobs } = await store.list({ prefix: `${date}/` })
  const day = emptyDay()
  const keys = blobs.map((b) => b.key)
  for (let i = 0; i < keys.length; i += 25) {
    const chunk = await Promise.all(keys.slice(i, i + 25).map((k) => store.get(k, { type: "json" })))
    for (const e of chunk) if (e) addEvent(day, e)
  }
  return { day, keys }
}

export async function writeEvent(e: Record<string, unknown>) {
  const date = riyadhDate()
  const h = new Intl.DateTimeFormat("en-GB", { timeZone: TZ, hour: "2-digit", hour12: false }).format(new Date())
  await events().setJSON(eventKey(date), { ...e, h, t: Date.now() })
}
