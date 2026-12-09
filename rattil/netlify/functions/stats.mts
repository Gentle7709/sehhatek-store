// يعيد الإحصائيات اليومية للوحة التحكم (محمي بمفتاح)
import type { Config } from "@netlify/functions"
import { authorized } from "../lib/auth.mts"
import { aggregateRaw, daily, riyadhDate, type Day } from "../lib/stats.mts"


function addDays(date: string, n: number) {
  const d = new Date(date + "T12:00:00Z"); d.setUTCDate(d.getUTCDate() + n)
  return d.toISOString().slice(0, 10)
}

export default async (req: Request) => {
  if (!(await authorized(req))) return Response.json({ error: "unauthorized" }, { status: 401 })
  const url = new URL(req.url)
  const today = riyadhDate()
  const to = /^\d{4}-\d{2}-\d{2}$/.test(url.searchParams.get("to") || "") ? url.searchParams.get("to")! : today
  const daysN = Math.min(120, Math.max(1, Number(url.searchParams.get("days")) || 84))
  const dates: string[] = []
  for (let i = daysN - 1; i >= 0; i--) dates.push(addDays(to, -i))

  const store = daily()
  const out: Record<string, Day | null> = {}
  await Promise.all(dates.map(async (d) => {
    if (d > today) { out[d] = null; return }
    const rolled = await store.get(d, { type: "json" }) as Day | null
    if (rolled) { out[d] = rolled; return }
    // اليوم الحالي أو يوم لم يُجمَّع بعد: تجميع مباشر من الأحداث الخام
    const { day, keys } = await aggregateRaw(d)
    out[d] = keys.length ? day : null
  }))
  return Response.json({ today, days: out }, { headers: { "cache-control": "no-store" } })
}

export const config: Config = { path: "/api/stats", method: "GET" }
