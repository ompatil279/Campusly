// No authenticated pages, API data or attachments are stored in Cache Storage.
self.addEventListener("fetch", (event) => {
  const request = event.request;
  const url = new URL(request.url);
  if (
    request.mode !== "navigate" ||
    request.method !== "GET" ||
    url.origin !== self.location.origin ||
    url.pathname !== "/"
  )
    return;
  event.respondWith(
    fetch(request).catch(
      () =>
        new Response(
          `<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Campusly offline</title>
    <style>body{font:1.15rem/1.6 system-ui;background:#f5f7fb;color:#101828;margin:14vh auto;padding:2rem;max-width:28rem}a{color:#05c}h1{line-height:1.1}</style>
    <strong>Campusly</strong><h1>You’re offline</h1>
    <p>Reconnect to see current listings and messages. Check your orders before resending an offer.</p>
    <a href="/">Try again</a></html>`,
          {
            headers: {
              "Content-Type": "text/html; charset=utf-8",
              "Cache-Control": "no-store",
            },
          },
        ),
    ),
  );
});
