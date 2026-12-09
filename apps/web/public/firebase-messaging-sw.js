/* RescueGrid by InitialCommitSiri — FCM service worker. Config arrives in the registration URL query. */
/* global importScripts, firebase */
importScripts("https://www.gstatic.com/firebasejs/13.4.0/firebase-app-compat.js");
importScripts("https://www.gstatic.com/firebasejs/13.4.0/firebase-messaging-compat.js");

try {
  const params = new URL(self.location.href).searchParams;
  const config = JSON.parse(params.get("config") || "{}");
  if (config.apiKey) {
    firebase.initializeApp(config);
    const messaging = firebase.messaging();
    messaging.onBackgroundMessage((payload) => {
      const n = payload.notification || {};
      const teamId = (payload.data && payload.data.team_id) || "";
      self.registration.showNotification(n.title || "RescueGrid", {
        body: n.body || "Your assignment changed.",
        data: { url: teamId ? `/team/?id=${teamId}` : "/" },
      });
    });
  }
} catch (e) {
  // ignore: page-level Firestore listener still delivers updates
}

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const url = (event.notification.data && event.notification.data.url) || "/";
  event.waitUntil(clients.openWindow(url));
});
