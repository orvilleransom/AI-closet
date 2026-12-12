import {defineConfig,devices} from '@playwright/test';

const external = process.env.AI_CLOSET_URL;
export default defineConfig({
  testDir: './tests', testMatch: '**/*.spec.js', workers: 1, timeout: 90000,
  use: {
    baseURL: external || 'http://127.0.0.1:4173',
    launchOptions: {executablePath:process.env.AI_CLOSET_CHROMIUM,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']},
  },
  webServer: external ? undefined : {
    command: 'npm run dev -- --host 127.0.0.1 --port 4173 --strictPort',
    url: 'http://127.0.0.1:4173',
  },
  projects:[
    {name:'desktop',use:{viewport:{width:1280,height:800}}},
    {name:'phone',use:{...devices['Pixel 7'],deviceScaleFactor:1,viewport:{width:390,height:844}}},
  ],
});
