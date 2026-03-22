const Imap = require('imap');
const { simpleParser } = require('mailparser');
require('dotenv').config();

const imap = new Imap({
  user: process.env.IMAP_USER || 'yuhb@bsfit.com.cn',
  password: process.env.IMAP_PASS,
  host: process.env.IMAP_HOST || 'imap.exmail.qq.com',
  port: parseInt(process.env.IMAP_PORT || '993'),
  tls: true
});

function openInbox(cb) {
  imap.openBox('INBOX', true, cb);
}

imap.once('ready', function() {
  openInbox(function(err, box) {
    if (err) { console.log(err); imap.end(); return; }
    
    // 搜索未读邮件
    imap.search(['UNSEEN'], function(err, results) {
      if (err) { console.log(err); imap.end(); return; }
      
      if (results.length === 0) {
        console.log('📧 邦盛邮箱：0 封未读');
      } else {
        console.log(`📧 邦盛邮箱：${results.length} 封未读`);
      }
      
      if (results.length === 0) {
        imap.end();
        return;
      }
      
      // 获取最新的未读邮件
      const latestUnread = results.slice(-5); // 只看最近5封
      const fetch = imap.fetch(latestUnread, { bodies: '', struct: true });
      
      let count = 0;
      fetch.on('message', function(msg, seqno) {
        msg.on('body', function(stream, info) {
          simpleParser(stream, function(err, mail) {
            count++;
            console.log(`[${count}] 来自: ${mail.from.text}`);
            console.log(`    主题: ${mail.subject}`);
            console.log(`    时间: ${mail.date}`);
            console.log('---');
            
            if (count === latestUnread.length) imap.end();
          });
        });
      });
    });
  });
});

imap.once('error', function(err) {
  console.log('IMAP Error:', err);
});

imap.connect();
