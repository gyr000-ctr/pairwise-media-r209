# ndjsonlines

## 题面（可直接粘贴）

整块喂入能解析 5 行，逐字节喂入少 2 行，最后一行永远丢。目标：任意切分下结果与整块解析逐元素相等；每字节扫描不超过 6 次；200 KB 输入时缓冲峰值不超过 4096 字节。三项须同时成立。验收：cd ndjsonlines && python -m pytest tests -q

## 运行方式

```
cd ndjsonlines && python -m pytest tests -q
```
