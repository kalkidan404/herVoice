import { NextRequest, NextResponse } from "next/server";

const API_INTERNAL_URL = process.env.API_INTERNAL_URL || "http://localhost:8000";

async function proxy(request: NextRequest, { params }: { params: Promise<{ path: string[] }> }) {
  const { path } = await params;
  const targetUrl = new URL(`/api/${path.join("/")}${request.nextUrl.search}`, API_INTERNAL_URL);

  const headers = new Headers();
  const contentType = request.headers.get("content-type");
  if (contentType) headers.set("content-type", contentType);
  const cookie = request.headers.get("cookie");
  if (cookie) headers.set("cookie", cookie);
  const csrf = request.headers.get("x-csrf-token");
  if (csrf) headers.set("x-csrf-token", csrf);
  const idem = request.headers.get("idempotency-key");
  if (idem) headers.set("idempotency-key", idem);

  const body =
    request.method === "GET" || request.method === "HEAD" ? undefined : await request.arrayBuffer();

  let upstream: Response;
  try {
    upstream = await fetch(targetUrl.toString(), {
      method: request.method,
      headers,
      body,
      redirect: "manual",
    });
  } catch {
    return NextResponse.json(
      {
        error: {
          code: "BACKEND_UNAVAILABLE",
          message: "The SafeVoice backend service is currently unreachable. Please ensure the API server is running on port 8000.",
          request_id: "proxy",
          details: [],
        },
      },
      { status: 503 },
    );
  }

  const respHeaders = new Headers();
  const upType = upstream.headers.get("content-type");
  if (upType) respHeaders.set("content-type", upType);
  const setCookies = typeof upstream.headers.getSetCookie === "function"
    ? upstream.headers.getSetCookie()
    : [];
  if (setCookies.length > 0) {
    for (const c of setCookies) {
      respHeaders.append("set-cookie", c);
    }
  } else {
    const singleCookie = upstream.headers.get("set-cookie");
    if (singleCookie) respHeaders.set("set-cookie", singleCookie);
  }
  const disp = upstream.headers.get("content-disposition");
  if (disp) respHeaders.set("content-disposition", disp);

  const respBody = await upstream.arrayBuffer();
  return new NextResponse(respBody, { status: upstream.status, headers: respHeaders });
}

export const GET = proxy;
export const POST = proxy;
export const PUT = proxy;
export const PATCH = proxy;
export const DELETE = proxy;
