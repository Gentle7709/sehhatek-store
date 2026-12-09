// دالة مجدولة: تجمع أحداث الأيام المنتهية في ملخص يومي ثم تحذف الأحداث الخام
// تعمل يومياً الساعة 00:10 بتوقيت الرياض = 21:10 بالتوقيت العالمي
import type { Config } from "@netlify/functions"
import { aggregateRaw, daily, events, riyadhDate } from "../lib/stats.mts"

export default async () => {
  const today = riyadhDate()
  const { directories } = await events().list({ directories: true })
  const done: string[] = []
  for (const date of directories.sort()) {
    if (date >= today) continue
    const { day, keys } = await aggregateRaw(date)
    const prev = await daily().get(date, { type: "json" })
    if (!prev) await daily().setJSON(date, day)
    else continue // ملخص موجود مسبقاً: لا نحذف شيئاً حتى لا نفقد بيانات
    for (let i = 0; i < keys.length; i += 50) await Promise.all(keys.slice(i, i + 50).map((k) => events().delete(k)))
    done.push(date)
  }
  console.log("تم تجميع الأيام:", done.join(", ") || "لا شيء")
}

export const config: Config = { schedule: "10 21 * * *" }
