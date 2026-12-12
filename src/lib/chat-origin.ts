const loopback = new Set(['localhost', '127.0.0.1', '[::1]', '0.0.0.0']);

export function isAllowedChatOrigin(request: Request, development = process.env.NODE_ENV === 'development') {
  const origin = request.headers.get('origin');
  if (!origin) return true;
  try {
    const source = new URL(origin);
    const target = new URL(request.url);
    if (!['http:', 'https:'].includes(source.protocol) || source.origin !== origin) return false;
    if (source.origin === target.origin) return true;
    // Next dev may construct Request.url with its bind address while the browser
    // uses localhost. Permit local aliases only in development, on the same port.
    return development && loopback.has(source.hostname) && loopback.has(target.hostname)
      && source.port === target.port && source.protocol === target.protocol;
  } catch {
    return false;
  }
}
