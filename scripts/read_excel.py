import pandas as pd

# 读取Excel文件
file_path = r"C:\Users\bangsun\.openclaw\media\inbound\新建_Microsoft_Excel_Worksheet---9f7ec0cd-ffeb-4419-a14c-5e5185e477de.xlsx"
df = pd.read_excel(file_path)

# 打印原始数据
print("原始数据:")
print(df)
print("\n列名:", df.columns.tolist())
print("\n数据:")
for idx, row in df.iterrows():
    print(f"{row.iloc[0]} | {row.iloc[1]} | {row.iloc[2]}")
