import puppeteer from '../frontend/node_modules/puppeteer/lib/puppeteer/puppeteer.js';
import path from 'path';
import fs from 'fs';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const OUT_DIR = path.resolve(__dirname, '../frontend/public/manual_assets/screenshots');
fs.mkdirSync(OUT_DIR, { recursive: true });

async function run() {
  console.log('Launching browser with Chrome...');
  const browser = await puppeteer.launch({
    executablePath: 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    headless: 'new',
    args: ['--no-sandbox', '--disable-setuid-sandbox', '--window-size=1440,900']
  });

  const page = await browser.newPage();
  await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 2 });

  // 1. Login Page
  console.log('Capturing Login page...');
  await page.goto('http://localhost:5173/login', { waitUntil: 'networkidle2' });
  await new Promise(r => setTimeout(r, 1000));
  await page.screenshot({ path: path.join(OUT_DIR, '01_login.png'), fullPage: false });

  // Click Lupa Kata Sandi? to open modal
  try {
    const forgotLink = await page.evaluateHandle(() => {
      const links = Array.from(document.querySelectorAll('a, button'));
      return links.find(el => el.textContent.includes('Lupa'));
    });
    if (forgotLink && forgotLink.click) {
      await forgotLink.click();
      await new Promise(r => setTimeout(r, 600));
      await page.screenshot({ path: path.join(OUT_DIR, '01_login_modal.png'), fullPage: false });
      
      // Close modal
      const closeBtn = await page.evaluateHandle(() => {
        const btns = Array.from(document.querySelectorAll('button'));
        return btns.find(b => b.textContent.includes('Mengerti') || b.textContent.includes('Tutup'));
      });
      if (closeBtn && closeBtn.click) await closeBtn.click();
      await new Promise(r => setTimeout(r, 500));
    }
  } catch (e) {
    console.log('Forgot password modal error:', e.message);
  }

  // Perform Login
  console.log('Logging in...');
  await page.type('#email', 'admin@gkb-dashboard.local');
  await page.type('#password', 'GkbDashboard@2026!');
  
  const submitBtn = await page.evaluateHandle(() => {
    const btns = Array.from(document.querySelectorAll('button[type="submit"], button'));
    return btns.find(b => b.textContent.includes('Masuk') || b.textContent.includes('Sign In'));
  });
  if (submitBtn && submitBtn.click) {
    await submitBtn.click();
  }
  await new Promise(r => setTimeout(r, 2000));

  // Helper for container scroll
  const scrollContainer = async (y) => {
    await page.evaluate((top) => {
      const el = document.getElementById('main-scroll-container') || window;
      if (el.scrollTo) el.scrollTo({ top, behavior: 'instant' });
      else el.scrollTop = top;
    }, y);
    await new Promise(r => setTimeout(r, 600));
  };

  // 2. Overview Page
  console.log('Capturing Overview...');
  await page.goto('http://localhost:5173/overview', { waitUntil: 'networkidle2' });
  await new Promise(r => setTimeout(r, 1500));
  await scrollContainer(0);
  await page.screenshot({ path: path.join(OUT_DIR, '02_overview_top.png'), fullPage: false });

  // Expand Wilayah detail and scroll down
  try {
    const detailBtn = await page.evaluateHandle(() => {
      const btns = Array.from(document.querySelectorAll('button'));
      return btns.find(b => b.textContent.includes('Lihat Detail') || b.textContent.includes('Detail'));
    });
    if (detailBtn && detailBtn.click) {
      await detailBtn.click();
      await new Promise(r => setTimeout(r, 500));
    }
  } catch (e) {
    console.log('Wilayah expand note:', e.message);
  }
  await scrollContainer(450);
  await page.screenshot({ path: path.join(OUT_DIR, '03_overview_wilayah.png'), fullPage: false });

  // 3. Priority Jemaat Page
  console.log('Capturing Priority Jemaat...');
  await page.goto('http://localhost:5173/priority', { waitUntil: 'networkidle2' });
  await new Promise(r => setTimeout(r, 2000));
  await scrollContainer(0);
  await page.screenshot({ path: path.join(OUT_DIR, '04_priority_jemaat_banner.png'), fullPage: false });

  // Click row 1 (3855) to expand quick view
  try {
    const firstRow = await page.evaluateHandle(() => {
      const rows = Array.from(document.querySelectorAll('tbody tr'));
      return rows[0];
    });
    if (firstRow && firstRow.click) {
      await firstRow.click();
      await new Promise(r => setTimeout(r, 600));
      await page.screenshot({ path: path.join(OUT_DIR, '04_priority_expanded_row.png'), fullPage: false });
    }
  } catch (e) {
    console.log('Priority row click note:', e.message);
  }

  // 4. Detail Jemaat Page
  console.log('Capturing Member Detail...');
  await page.goto('http://localhost:5173/member?id=111', { waitUntil: 'networkidle2' });
  await new Promise(r => setTimeout(r, 2000));
  await scrollContainer(0);
  await page.screenshot({ path: path.join(OUT_DIR, '05_member_detail_metrics.png'), fullPage: false });

  // Try opening Hari Raya modal
  try {
    const hariRayaBtn = await page.evaluateHandle(() => {
      const btns = Array.from(document.querySelectorAll('button'));
      return btns.find(b => b.textContent.includes('Hari Raya') || b.textContent.includes('Rincian'));
    });
    if (hariRayaBtn && hariRayaBtn.click) {
      await hariRayaBtn.click();
      await new Promise(r => setTimeout(r, 600));
      await page.screenshot({ path: path.join(OUT_DIR, '05_member_hari_raya_modal.png'), fullPage: false });
      // close modal
      const closeBtn = await page.evaluateHandle(() => {
        const btns = Array.from(document.querySelectorAll('button'));
        return btns.find(b => b.textContent.includes('Tutup') || b.textContent.includes('Got it') || b.textContent.includes('Mengerti'));
      });
      if (closeBtn && closeBtn.click) await closeBtn.click();
      await new Promise(r => setTimeout(r, 500));
    }
  } catch (e) {
    console.log('Hari raya modal note:', e.message);
  }

  // Scroll down to SHAP Waterfall Plot
  await scrollContainer(500);
  await page.screenshot({ path: path.join(OUT_DIR, '06_member_detail_shap.png'), fullPage: false });

  // 5. Model Information Page - Tab 1: Ringkasan
  console.log('Capturing Model Information (Ringkasan)...');
  await page.goto('http://localhost:5173/models?tab=ringkasan', { waitUntil: 'networkidle2' });
  await new Promise(r => setTimeout(r, 1500));
  await scrollContainer(0);
  await page.screenshot({ path: path.join(OUT_DIR, '07_model_ringkasan.png'), fullPage: false });

  // Model Information Page - Tab 2: Faktor (SHAP)
  console.log('Capturing Model Information (Faktor SHAP)...');
  await page.goto('http://localhost:5173/models?tab=faktor', { waitUntil: 'networkidle2' });
  await new Promise(r => setTimeout(r, 1500));
  await scrollContainer(0);
  await page.screenshot({ path: path.join(OUT_DIR, '08_model_faktor_shap.png'), fullPage: false });

  // Model Information Page - Tab 3: Perbandingan Model
  console.log('Capturing Model Information (Perbandingan)...');
  await page.goto('http://localhost:5173/models?tab=perbandingan', { waitUntil: 'networkidle2' });
  await new Promise(r => setTimeout(r, 1500));
  await scrollContainer(0);
  await page.screenshot({ path: path.join(OUT_DIR, '09_model_perbandingan_metrics.png'), fullPage: false });

  // Scroll down to Confusion Matrix & ROC in Tab 3
  await scrollContainer(480);
  await page.screenshot({ path: path.join(OUT_DIR, '09b_model_confusion_roc.png'), fullPage: false });

  // Model Information Page - Tab 4: Metodologi & Istilah
  console.log('Capturing Model Information (Metodologi)...');
  await page.goto('http://localhost:5173/models?tab=metodologi', { waitUntil: 'networkidle2' });
  await new Promise(r => setTimeout(r, 1500));
  await scrollContainer(0);
  await page.screenshot({ path: path.join(OUT_DIR, '10_model_metodologi_fitur.png'), fullPage: false });

  // 6. About Page
  console.log('Capturing About page...');
  await page.goto('http://localhost:5173/about', { waitUntil: 'networkidle2' });
  await new Promise(r => setTimeout(r, 1500));
  await scrollContainer(0);
  await page.screenshot({ path: path.join(OUT_DIR, '11_about_page_top.png'), fullPage: false });

  await scrollContainer(450);
  await page.screenshot({ path: path.join(OUT_DIR, '12_about_page_bottom.png'), fullPage: false });

  await browser.close();
  console.log('All screenshots captured successfully with clean scrolling in:', OUT_DIR);
}

run().catch(err => {
  console.error('Error running screenshot capture:', err);
  process.exit(1);
});
