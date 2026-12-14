import { defineCloudflareConfig } from '@opennextjs/cloudflare';

// University, Research and Copilot shells are static; public data APIs use the
// Workers Cache API. No R2/KV or Cloudflare Images binding is required.
export default defineCloudflareConfig();
