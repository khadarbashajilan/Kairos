// Cloudflare Pages Function: forwards /api to the backend, so the browser stays on one origin.
// Set BACKEND_URL and PROXY_SECRET in the Pages project settings.
export async function onRequest({ request, env }) {
  if (!env.BACKEND_URL || !env.PROXY_SECRET) {
    return Response.json({ detail: "The API is not configured." }, { status: 503 });
  }
  const { pathname, search } = new URL(request.url);
  const upstream = new Request(new URL(pathname + search, env.BACKEND_URL), request);
  // The backend refuses requests without the secret, so it can believe the visitor address.
  upstream.headers.set("X-Proxy-Secret", env.PROXY_SECRET);
  upstream.headers.set("X-Visitor-IP", request.headers.get("CF-Connecting-IP") ?? "unknown");
  return fetch(upstream, { redirect: "manual" });
}
