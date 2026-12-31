/* Mira Android Share Target service worker. Handles ONLY the share POST and never caches pages or scripts. */
const SHARE_CACHE = "mira-share";

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  if (event.request.method !== "POST" || url.searchParams.get("mira-share") !== "1") {
    return;
  }

  event.respondWith(
    (async () => {
      const formData = await event.request.formData();
      const files = formData.getAll("files");
      const cache = await caches.open(SHARE_CACHE);
      const existing = await cache.keys();
      await Promise.all(existing.map((req) => cache.delete(req)));

      const metaCache = await caches.open("mira-share-meta").catch(() => null);
      const accountRes = metaCache ? await metaCache.match("/__mira-account") : null;
      const accountId = accountRes ? (await accountRes.text()).trim() : "";

      let idx = 0;
      for (const entry of files) {
        if (entry instanceof File) {
          const headers = new Headers({
            "Content-Type": entry.type || "application/octet-stream",
            "X-Mira-Filename": encodeURIComponent(entry.name || `shared-${idx}`),
            ...(accountId ? { "X-Mira-Account": accountId } : {}),
          });
          await cache.put(new Request(`/__mira-share/${idx}`), new Response(entry, { headers }));
          idx += 1;
        }
      }
      return Response.redirect("/?mira-share=1", 303);
    })(),
  );
});
