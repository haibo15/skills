"""分析骨架文件结构"""
skeleton_path = r'D:\openclaw_workspace\skills\multi-agent-research\reports\SZ000010_美丽生态\business_profile\SZ000010_美丽生态.md'

with open(skeleton_path, 'rb') as f:
    raw = f.read()

# 尝试各种解码
for enc in ['utf-8', 'gbk', 'utf-8-sig']:
    try:
        content = raw.decode(enc)
        print(f"Encoding: {enc}")
        print(f"Length: {len(content)}")
        # 找所有 ## 标题
        import re
        sections = re.findall(r'## [^#\n]+', content)
        print(f"Sections: {sections[:15]}")
        # 找待填写
        count = content.count('（待研究填写）')
        print(f"待填写: {count}")
        break
    except Exception as e:
        print(f"{enc} failed: {e}")
