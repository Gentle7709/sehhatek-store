// التحقق من مفتاح لوحة التحكم (المفتاح نفسه غير محفوظ في الكود، فقط بصمته SHA-256)
const KEY_SHA256 = "4ef9cd09a99a6ceaedcacbbf6acc6e11e0a05835bffccfcd7c3f8abbff510468"

export async function authorized(req: Request): Promise<boolean> {
  const given = req.headers.get("x-dashboard-key") || ""
  if (!given) return false
  const digest = Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(given))))
    .map((b) => b.toString(16).padStart(2, "0")).join("")
  return digest === (Netlify.env.get("DASHBOARD_KEY_SHA256") || KEY_SHA256)
}
