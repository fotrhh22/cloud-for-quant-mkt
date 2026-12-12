import { defineCloudflareConfig } from '@opennextjs/cloudflare';

// All application pages read Neon at request time. No R2 cache or paid
// Cloudflare Images binding is required for the current application.
export default defineCloudflareConfig();
