import imaplib
import email
from email.header import decode_header
import sys

# Connect
mail = imaplib.IMAP4_SSL('imap.exmail.qq.com', 993)
mail.login('yuhb@bsfit.com.cn', 'rbttxtqzN5gt5pBd')

# Select INBOX
mail.select('INBOX')

# Search today's unread
_, msgs = mail.search(None, 'UNSEEN', 'SINCE', '22-Mar-2026')
today_ids = msgs[0].split() if msgs[0] else []

# Search all unread
_, msgs = mail.search(None, 'UNSEEN')
all_ids = msgs[0].split() if msgs[0] else []

print('=== 今日未读 ===')
print(f'未读数量: {len(today_ids)}')
if today_ids:
    print(f'邮件ID: {b" ".join(today_ids).decode()}')

print('=== 全部未读 ===')
print(f'未读数量: {len(all_ids)}')
if all_ids:
    print(f'邮件ID: {b" ".join(all_ids).decode()}')

mail.logout()
