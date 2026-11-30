import { defineConfig } from 'vite'
import tailwindcss from '@tailwindcss/vite'
import { tanstackStart } from '@tanstack/react-start/plugin/vite'


export default defineConfig({
  plugins: [
    tailwindcss(),
    tanstackStart(),
  ],
  environments: {
    client: {
      build: {
        rollupOptions: {
          output: {
            manualChunks(id) {
              if (!id.includes('node_modules')) {
                if (id.includes('/src/lib/seo') || id.includes('\\src\\lib\\seo')) return 'seo-data';
                return undefined;
              }
              if (id.includes('react-dom') || /[/\\]node_modules[/\\]react[/\\]/.test(id)) return 'vendor-react';
              if (id.includes('@tanstack')) return 'vendor-tanstack';
              if (id.includes('@tinymce')) return 'vendor-tinymce';
              if (id.includes('recharts') || id.includes('d3-')) return 'vendor-charts';
              if (id.includes('@dnd-kit')) return 'vendor-dnd';
              if (id.includes('@radix-ui')) return 'vendor-radix';
              if (id.includes('lucide-react')) return 'vendor-icons';
              if (id.includes('zod')) return 'vendor-zod';
              return undefined;
            },
          },
        },
      },
    },
  },
})
