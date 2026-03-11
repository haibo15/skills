#!/usr/bin/env node
require('dotenv').config({ path: '.env' });

const Imap = require('imap');
const { simpleParser } = require('mailparser');

const DEFAULT_MAILBOX = process.env.IMAP_MAILBOX || 'INBOX';

const imap = new Imap({
  user: process.env.IMAP_USER,
  password: process.env.IMAP_PASS,
  host: process.env.IMAP_HOST,
  port: parseInt(process.env.IMAP_PORT),
  tls: process.env.IMAP_TLS === 'true',
  tlsOptions: { rejectUnauthorized: process.env.IMAP_REJECT_UNAUTHORIZED !== 'false' }
});

function showUnread(cb) {
  imap.openBox(DEFAULT_MAILBOX, false, function(err, box) {
    if (err) {
      console.log('Error opening box:', err.message);
      return cb(err);
    }
    
    console.log('Total messages:', box.messages.total);
    console.log('Unread messages:', box.unread);
    
    // Get recent 5 messages
    if (box.messages.total > 0) {
      var f = imap.seq.fetch(box.messages.total + ':' + (box.messages.total - 4), {
        bodies: 'HEADER.FIELDS (FROM SUBJECT DATE)',
        struct: true
      });
      
      f.on('message', function(msg, seqno) {
        console.log('\n--- Message #' + seqno + ' ---');
        msg.on('body', function(stream, info) {
          var buffer = '';
          stream.on('data', function(chunk) {
            buffer += chunk.toString('utf8');
          });
          stream.once('end', function() {
            console.log(buffer);
          });
        });
      });
      
      f.once('error', function(err) {
        console.log('Fetch error:', err);
        cb(err);
      });
      
      f.once('end', function() {
        console.log('\nDone!');
        imap.end();
        cb(null);
      });
    } else {
      imap.end();
      cb(null);
    }
  });
}

imap.once('ready', function() {
  showUnread(function(err) {
    if (err) {
      console.log('Error:', err);
      process.exit(1);
    }
    process.exit(0);
  });
});

imap.once('error', function(err) {
  console.log('Connection error:', err.message);
  process.exit(1);
});

imap.connect();
