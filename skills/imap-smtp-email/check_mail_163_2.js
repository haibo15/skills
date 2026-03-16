const Imap = require('imap');
const { simpleParser } = require('mailparser');
const fs = require('fs');

const envFile = '.env.163.2';
const envContent = fs.readFileSync(envFile, 'utf8');
const config = {};

envContent.split('\n').forEach(line => {
  const match = line.match(/^([^=]+)=(.*)$/);
  if (match) {
    config[match[1].trim()] = match[2].trim();
  }
});

const imap = new Imap({
  user: config.IMAP_USER,
  password: config.IMAP_PASS,
  host: config.IMAP_HOST,
  port: parseInt(config.IMAP_PORT),
  tls: config.IMAP_TLS === 'true'
});

function openInbox(cb) {
  imap.openBox('INBOX', true, cb);
}

imap.once('ready', function() {
  openInbox(function(err, box) {
    if (err) { console.log(err); imap.end(); return; }
    
    imap.search(['UNSEEN'], function(err, results) {
      if (err) { console.log(err); imap.end(); return; }
      
      if (results.length === 0) {
        console.log('📧 163邮箱-2：0 封未读');
      } else {
        console.log(`📧 163邮箱-2：${results.length} 封未读`);
      }
      
      if (results.length === 0) {
        imap.end();
        return;
      }
      
      const latestUnread = results.slice(-5);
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
