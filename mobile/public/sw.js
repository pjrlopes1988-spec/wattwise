/* Wattwise: mostra a notificação de manhã (D-110). Cada mensagem mostra sempre uma notificação (userVisibleOnly). */
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()));

self.addEventListener('push', (e) => {
  let d = { titulo: 'Wattwise', corpo: '', url: '/' };
  try { d = { ...d, ...e.data.json() }; } catch (_) { if (e.data) d.corpo = e.data.text(); }
  e.waitUntil(self.registration.showNotification(d.titulo, {
    body: d.corpo, icon: '/icon-192.png', badge: '/icon-192.png', lang: 'pt-PT', tag: 'wattwise-manha', data: { url: d.url },
  }));
});

self.addEventListener('notificationclick', (e) => {
  e.notification.close();
  const url = (e.notification.data && e.notification.data.url) || '/';
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((janelas) => {
    for (const j of janelas) { if ('focus' in j) return j.focus(); }
    return self.clients.openWindow(url);
  }));
});
