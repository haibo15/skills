// xueqiu_search.js — 雪球个股讨论帖抓取（分页版）
// 用法: node xueqiu_search.js SZ300596
// 输出: JSON，包含帖子列表 + 近期帖子数量统计
const { chromium } = require('playwright-extra');
const stealth = require('puppeteer-extra-plugin-stealth')();
chromium.use(stealth);

const XQ_A_TOKEN = process.env.XQ_A_TOKEN;
const symbol = process.argv[2] || 'SZ300596';
const PAGES = 3;  // 分3次请求，每次20条；时间倒序下前几页覆盖近期讨论即可
const PAGE_SIZE = 20;

async function main() {
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({
    userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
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

  // 首页过WAF
  await page.goto('https://xueqiu.com/', { waitUntil: 'domcontentloaded', timeout: 20000 });
  await page.waitForTimeout(4000);

  // 分页抓取（page=1..PAGES）
  const allPosts = [];
  const totalList = [];

  for (let pageNum = 1; pageNum <= PAGES; pageNum++) {
    const pagePosts = await page.evaluate(async ({ sym, count, pageNum }) => {
      const apiUrl = `https://xueqiu.com/query/v1/symbol/search/status.json?count=${count}&comment=0&symbol=${sym}&hl=0&source=all&sort=time&page=${pageNum}`;
      
      const resp = await fetch(apiUrl, { credentials: 'include' });
      const data = await resp.json();
      
      if (!data.list || data.list.length === 0) {
        return { posts: [], total: 0 };
      }
      
      function cleanText(html) {
        if (!html) return '';
        return html
          .replace(/<[^>]+>/g, '')
          .replace(/\$[^$]+\$/g, '')
          .replace(/[\r\n]+/g, ' ')
          .trim();
      }
      
      const posts = data.list.map(p => ({
        text: cleanText(p.text),
        like_count: p.like_count || 0,
        reply_count: p.reply_count || 0,
        retweet_count: p.retweet_count || 0,
        author: p.user ? p.user.screen_name : '匿名',
        followers: p.user ? (p.user.followers_count || 0) : 0,
        time: new Date(p.created_at).toISOString(),
        created_at_ms: p.created_at,
        source: p.source || ''
      }));
      
      return { posts, total: data.count || 0 };
    }, { sym: symbol, count: PAGE_SIZE, pageNum });
    
    if (pagePosts.posts.length === 0) break;
    allPosts.push(...pagePosts.posts);
    if (pageNum === 1) totalList.push(pagePosts.total); // 只在第一页记录total
  }

  const posts = allPosts;
  const total = totalList[0] || posts.length;
  
  // 近期帖子数量统计
  const now = Date.now();
  const ms7d = 7 * 24 * 60 * 60 * 1000;
  const ms3d = 3 * 24 * 60 * 60 * 1000;
  const ms1d = 24 * 60 * 60 * 1000;
  
  const posts7d = posts.filter(p => (now - p.created_at_ms) <= ms7d).length;
  const posts3d = posts.filter(p => (now - p.created_at_ms) <= ms3d).length;
  const posts1d = posts.filter(p => (now - p.created_at_ms) <= ms1d).length;

  const result = {
    symbol,
    total,
    posts,
    volume: {
      posts_7d: posts7d,
      posts_3d: posts3d,
      posts_1d: posts1d
    }
  };

  console.log(JSON.stringify(result, null, 2));
  
  await browser.close();
}

main().catch(err => { console.error(JSON.stringify({ error: err.message })); process.exit(1); });
