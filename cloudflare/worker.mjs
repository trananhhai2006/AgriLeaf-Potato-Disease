import { DurableObject } from "cloudflare:workers";

const PORT = 8080;
const IDLE_MS = 120_000;

export class AgriLeaf extends DurableObject {
  // A single startup probe is shared by concurrent visitors. Never retry an upload.
  async ready() {
    const container = this.ctx.container;
    if (!container.running) {
      container.start({
        image: container.images.base,
        instance: "standard-1",
        enableInternet: false,
      });
    }
    await container.setInactivityTimeout(IDLE_MS);
    const port = container.getTcpPort(PORT);
    for (let attempt = 0; attempt < 100; attempt++) {
      try {
        const response = await port.fetch("http://localhost/health", {
          signal: AbortSignal.timeout(1000),
        });
        await response.body?.cancel();
        if (response.ok) return port;
      } catch {
        // Gunicorn may still be importing the image-processing modules.
      }
      await scheduler.wait(250);
    }
    throw new Error("AgriLeaf did not become ready");
  }

  async fetch(request) {
    this.starting ??= this.ready().finally(() => { this.starting = undefined; });
    const port = await this.starting;
    // Flask only trusts loopback hosts. Preserve the upload stream and its boundary.
    const url = new URL(request.url);
    url.protocol = "http:";
    url.host = "localhost";
    const forwarded = new Request(url, request);
    forwarded.headers.delete("host");
    return port.fetch(forwarded);
  }
}

export default {
  async fetch(request, env) {
    try {
      return await env.LAB.getByName("demo").fetch(request);
    } catch {
      return Response.json(
        { error: "Máy chủ AgriLeaf chưa sẵn sàng. Hãy thử lại sau ít giây." },
        { status: 503, headers: { "Retry-After": "10", "Cache-Control": "no-store" } },
      );
    }
  },
};
