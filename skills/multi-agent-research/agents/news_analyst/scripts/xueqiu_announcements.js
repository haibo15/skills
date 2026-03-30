// xueqiu_announcements.js — 雪球个股「公告」栏目（与资讯脚本并列，不依赖 Tushare anns_d）
// 用法: node xueqiu_announcements.js SZ002602
// 环境: XQ_A_TOKEN（与 xueqiu_news.js 相同）
const { chromium } = require('playwright-extra');
const stealth = require('puppeteer-extra-plugin-stealth')();
chromium.use(stealth);

const XQ_A_TOKEN = process.env.XQ_A_TOKEN;
const symbol = process.argv[2] || 'SZ002602';
// 每个 source 内最多翻几页；脚本会依次试 notice → announcement → bulletin，命中即返回
const MAX_PAGES = 3;
const PAGE_SIZE = 20;

function cleanText(html) {
  if (!html) return '';
  return String(html)
    .replace(/<[^>]+>/g, '')
    .replace(/\$[^$]+\$/g, '')
    .replace(/[\r\n]+/g, ' ')
    .trim();
}

function pickUrl(st) {
  if (!st) return '';
  if (st.target) return st.target;
  const id = st.id || st.status_id;
  if (id) return `https://xueqiu.com/statuses/${id}`;
  return '';
}

async function fetchAnnounceViaApi(page) {
  return page.evaluate(
    async ({ sym, maxPages, pageSize }) => {
      const build = (source) => (p) =>
        `https://xueqiu.com/query/v1/symbol/search/status.json?count=${pageSize}&comment=0&symbol=${sym}&hl=0&source=${source}&sort=time&page=${p}`;
      const sources = ['notice', 'announcement', 'bulletin'];
      let totalHint = 0;

      for (const src of sources) {
        const fromSrc = [];
        const urlFn = build(src);
        for (let pageNum = 1; pageNum <= maxPages; pageNum++) {
          try {
            const resp = await fetch(urlFn(pageNum), { credentials: 'include' });
            const data = await resp.json();
            if (data.count != null) totalHint = data.count;
            if (!data.list || data.list.length === 0) break;
            fromSrc.push(...data.list);
          } catch (_e) {
            break;
          }
        }
        if (fromSrc.length > 0) {
          return { list: fromSrc, mode: `api_${src}`, totalHint };
        }
      }

      const allUrl = build('all');
      const fromAll = [];
      for (let pageNum = 1; pageNum <= maxPages; pageNum++) {
        try {
          const resp = await fetch(allUrl(pageNum), { credentials: 'include' });
          const data = await resp.json();
          if (data.count != null) totalHint = data.count;
          if (!data.list || data.list.length === 0) break;
          for (const st of data.list) {
            const src = (st.source || '').toLowerCase();
            const text = st.text || '';
            if (
              src.includes('公告') ||
              /来自公告|股东大会|董事会|监事会|问询|业绩预告|业绩快报|年度报告|半年度|季度报告/.test(text)
            ) {
              fromAll.push(st);
            }
          }
        } catch (_e) {
          break;
        }
      }
      return {
        list: fromAll,
        mode: fromAll.length ? 'api_all_filtered' : 'api_empty',
        totalHint,
      };
    },
    { sym: symbol, maxPages: MAX_PAGES, pageSize: PAGE_SIZE }
  );
}

async function main() {
  if (!XQ_A_TOKEN) {
    console.log(JSON.stringify({ _error: 'XQ_A_TOKEN 未设置' }));
    process.exit(1);
  }

  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({
    userAgent:
      'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    viewport: { width: 1920, height: 1080 },
    locale: 'zh-CN',
    timezoneId: 'Asia/Shanghai',
  });

  await context.addCookies([
    { name: 'xq_a_token', value: XQ_A_TOKEN, domain: '.xueqiu.com', path: '/' },
    { name: 'xqat', value: XQ_A_TOKEN, domain: '.xueqiu.com', path: '/' },
    { name: 'xq_is_login', value: '1', domain: '.xueqiu.com', path: '/' },
  ]);

  const page = await context.newPage();
  await page.goto('https://xueqiu.com/', { waitUntil: 'domcontentloaded', timeout: 25000 });
  await page.waitForTimeout(4000);

  let apiPack = await fetchAnnounceViaApi(page);
  let mode = apiPack.mode || 'unknown';
  let rawList = apiPack.list || [];

  if (rawList.length === 0) {
    try {
      await page.goto(`https://xueqiu.com/S/${symbol}`, {
        waitUntil: 'domcontentloaded',
        timeout: 25000,
      });
      await page.waitForTimeout(2500);
      const tab = page.getByRole('tab', { name: '公告' }).first();
      if (await tab.isVisible().catch(() => false)) {
        await tab.click();
        await page.waitForTimeout(3000);
      }
      apiPack = await fetchAnnounceViaApi(page);
      rawList = apiPack.list || [];
      mode = rawList.length ? 'api_after_tab' : mode;
    } catch (_e) {
      /* ignore */
    }
  }

  const seen = new Set();
  const items = [];
  for (const st of rawList) {
    const text = cleanText(st.text);
    const title = text.slice(0, 200) || '(无标题)';
    const key = `${title}|${st.created_at || ''}`;
    if (seen.has(key)) continue;
    seen.add(key);
    items.push({
      title,
      text,
      url: pickUrl(st),
      source: st.source || '',
      time: st.created_at ? new Date(st.created_at).toISOString() : '',
      created_at_ms: st.created_at || 0,
      like_count: st.like_count || 0,
      reply_count: st.reply_count || 0,
      retweet_count: st.retweet_count || 0,
    });
  }

  const result = {
    symbol,
    mode,
    total_hint: apiPack.totalHint,
    item_count: items.length,
    items,
  };

  console.log(JSON.stringify(result, null, 2));
  await browser.close();
}

main().catch((err) => {
  console.log(JSON.stringify({ _error: err.message || String(err) }));
  process.exit(1);
});
