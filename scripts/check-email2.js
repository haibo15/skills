const Imap = require('imap');

const imap = new Imap({
  user: 'yuhb@bsfit.com.cn',
  password: 'rbttxtqzN5gt5pBd',
  host: 'imap.exmail.qq.com',
  port: 993,
  tls: true,
  tlsOptions: { rejectUnauthorized: false }
});

function openInbox(cb) {
  imap.openBox('INBOX', true, cb);
}

imap.once('ready', function() {
  // Search for today's unread
  const today = new Date();
  const dateStr = today.toISOString().split('T')[0];
  
  imap.search(['UNSEEN', ['SINCE', dateStr]], function(err, results) {
    if (err) {
      console.log('今日未读搜索错误:', err.message);
      console.log('=== 全部未读 ===');
    } else {
      console.log('=== 今日未读 ===');
      console.log('未读数量:', results ? results.length : 0);
      if (results && results.length > 0) {
        console.log('邮件ID列表:', results.join(', '));
      }
    }
    
    // Search all unread
    imap.search(['UNSEEN'], function(err2, results2) {
      if (err2) {
        console.log('全部未读搜索错误:', err2.message);
      } else {
        console.log('=== 全部未读 ===');
        console.log('未读数量:', results2 ? results2.length : 0);
        if (results2 && results2.length > 0) {
          console.log('邮件ID列表:', results2.join(', '));
        }
      }
      imap.end();
    });
  });
});

imap.once('error', function(err) {
  console.log('IMAP错误:', err.message);
});

imap.once('end', function() {
  console.log('连接已关闭');
});

imap.connect();
