// قائمة الطلبات الواردة بتفاصيلها الكاملة (محمية بمفتاح اللوحة)
import type { Config } from "@netlify/functions"
import { authorized } from "../lib/auth.mts"
import { orders } from "../lib/stats.mts"

export default async (req: Request) => {
  if (!(await authorized(req))) return Response.json({ error: "unauthorized" }, { status: 401 })
  const store = orders()
  if (req.method === "DELETE") {
    const id = new URL(req.url).searchParams.get("id") || ""
    if (!/^[a-z0-9]+-[a-z0-9]+$/.test(id)) return Response.json({ error: "bad id" }, { status: 400 })
    await store.delete(id)
    return Response.json({ ok: true })
  }
  const { blobs } = await store.list()
  const keys = blobs.map((b) => b.key).sort().reverse().slice(0, 1000)
  const list: unknown[] = []
  for (let i = 0; i < keys.length; i += 25) {
    const chunk = await Promise.all(keys.slice(i, i + 25).map((k) => store.get(k, { type: "json" })))
    chunk.forEach((x) => x && list.push(x))
  }
  return Response.json({ orders: list }, { headers: { "cache-control": "no-store" } })
}

export const config: Config = { path: "/api/orders", method: ["GET", "DELETE"] }
