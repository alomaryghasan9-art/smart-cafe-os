// Service worker for guest order notifications. Served at /sw.js.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));

self.addEventListener("push", (event) => {
  let d = {};
  try { d = event.data ? event.data.json() : {}; } catch { d = { title: "Smart Café", body: event.data && event.data.text() }; }
  event.waitUntil(self.registration.showNotification(d.title || "Smart Café", {
    body: d.body || "",
    tag: d.tag || "order",
    renotify: true,
    requireInteraction: true,
    vibrate: [300, 120, 300, 120, 500],
    lang: "ar", dir: "rtl",
    data: { url: d.url || "/" },
  }));
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const url = new URL(event.notification.data?.url || "/", self.location.origin).href;
  event.waitUntil((async () => {
    const wins = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
    const same = wins.find((w) => w.url.startsWith(url.split("?")[0]));
    if (same) { await same.focus(); return; }
    await self.clients.openWindow(url);
  })());
});
