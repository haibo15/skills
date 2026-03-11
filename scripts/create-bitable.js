// 脚本：创建飞书多维表格并导入数据
// 用法：node create-bitable.js

import * as Lark from "@larksuiteoapi/node-sdk";
import { readFileSync } from "fs";
import { join, dirname } from "path";
import { fileURLToPath } from "url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

// 读取配置
const configPath = join(__dirname, "..", "..", "..", "..", "..", "Users", "bangsun", ".openclaw", "openclaw.json");
const config = JSON.parse(readFileSync(configPath, "utf-8"));

const appId = config.channels.feishu.appId;
const appSecret = config.channels.feishu.appSecret;

console.log("App ID:", appId);

// 创建飞书客户端
const client = new Lark.Client({
    appId,
    appSecret,
    domain: Lark.Domain.Feishu,
});

// 1. 创建多维表格 App
async function createApp() {
    console.log("\n=== 1. 创建多维表格 App ===");
    const res = await client.bitable.app.create({
        data: {
            name: "海波股票持仓"
        }
    }, { as: "user" });
    
    if (res.data && res.data.app) {
        console.log("创建成功！App Token:", res.data.app.app_token);
        return res.data.app.app_token;
    } else {
        console.log("创建失败:", res);
        throw new Error("创建多维表格失败");
    }
}

// 2. 创建数据表
async function createTable(appToken) {
    console.log("\n=== 2. 创建数据表 ===");
    const res = await client.bitable.appTable.create({
        path: { app_token: appToken },
        data: {
            name: "股票持仓",
            fields: [
                { field_name: "股票代码", type: 1 },  // 文本类型
                { field_name: "股票名称", type: 1 },
                { field_name: "股数", type: 1 },
                { field_name: "成本价", type: 1 },
                { field_name: "更新日期", type: 1 }
            ]
        }
    }, { as: "user" });
    
    if (res.data && res.data.table) {
        console.log("创建成功！Table ID:", res.data.table.table_id);
        return res.data.table.table_id;
    } else {
        console.log("创建失败:", res);
        throw new Error("创建数据表失败");
    }
}

// 3. 批量导入数据
async function importData(appToken, tableId) {
    console.log("\n=== 3. 批量导入数据 ===");
    
    const records = [
        { "股票代码": "600011.SH", "股票名称": "华能国际", "股数": "3900", "成本价": "7.008", "更新日期": "03-09" },
        { "股票代码": "002602.SZ", "股票名称": "世纪华通", "股数": "36800", "成本价": "20.206", "更新日期": "03-09" },
        { "股票代码": "002039.SZ", "股票名称": "黔源电力", "股数": "1200", "成本价": "17.102", "更新日期": "03-09" },
        { "股票代码": "301108.SZ", "股票名称": "洁雅股份", "股数": "4100", "成本价": "35.527", "更新日期": "03-09" },
        { "股票代码": "603099.SH", "股票名称": "长白山", "股数": "200", "成本价": "37.841", "更新日期": "03-09" },
        { "股票代码": "300277.SZ", "股票名称": "海联讯", "股数": "700", "成本价": "23.084", "更新日期": "03-09" },
        { "股票代码": "300596.SZ", "股票名称": "利安隆", "股数": "300", "成本价": "51.845", "更新日期": "03-09" },
        { "股票代码": "600096.SH", "股票名称": "云天化", "股数": "500", "成本价": "42.273", "更新日期": "03-09" },
        { "股票代码": "513050.SH", "股票名称": "中概互联", "股数": "60000", "成本价": "1.326", "更新日期": "03-09" },
        { "股票代码": "159842.SZ", "股票名称": "券商ETF", "股数": "40000", "成本价": "1.110", "更新日期": "03-09" },
        { "股票代码": "09868.HK", "股票名称": "小鹏汽车-W", "股数": "200", "成本价": "63.831", "更新日期": "03-09" }
    ];
    
    const recordsFormat = records.map(r => ({ fields: r }));
    
    const res = await client.bitable.appTableRecord.batchCreate({
        path: { app_token: appToken, table_id: tableId },
        data: {
            records: recordsFormat
        }
    }, { as: "user" });
    
    if (res.data) {
        console.log("导入成功！共导入", res.data.records?.length || records.length, "条记录");
        return true;
    } else {
        console.log("导入失败:", res);
        throw new Error("导入数据失败");
    }
}

// 4. 获取表格链接
function getTableUrl(appToken) {
    return `https://feishu.cn/bitable/${appToken}`;
}

// 主函数
async function main() {
    try {
        // 1. 创建 App
        const appToken = await createApp();
        
        // 2. 创建数据表
        const tableId = await createTable(appToken);
        
        // 3. 导入数据
        await importData(appToken, tableId);
        
        // 4. 输出链接
        console.log("\n=== 完成 ===");
        console.log("多维表格链接:", getTableUrl(appToken));
        
    } catch (error) {
        console.error("执行失败:", error);
        process.exit(1);
    }
}

main();
